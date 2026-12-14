"""Loop em segundo plano que coloca as transmissões no ar no horário agendado.

Fluxo de um agendamento:
  pending  -> (horário atingido) -> starting
  starting -> espera o encoder enviar sinal para a chave vinculada (stream "active"),
              faz a transição ready -> [testing ->] live
  live     -> se auto_stop, encerra (complete) no horário de término
  done / failed / cancelled = estados finais

Importante: o YouTube só aceita a transição para "live" quando o encoder
(OBS, vMix, hardware...) já está enviando vídeo para a chave da transmissão.
"""

import logging
import threading
import time
from datetime import timedelta

from googleapiclient.errors import HttpError

from .i18n import tr
from .storage import Store
from .timeutil import parse_iso, utcnow
from .youtube_client import NotAuthenticated, YouTubeClient, api_error

log = logging.getLogger(__name__)

LIVE_RECHECK_SECONDS = 300  # de quanto em quanto tempo conferir se uma live já terminou
PURGE_EVERY_SECONDS = 24 * 3600  # limpeza diária dos dados antigos (storage.RETENTION_DAYS)


class Scheduler:
    def __init__(self, yt: YouTubeClient, store: Store, interval: int = 15):
        self.yt = yt
        self.store = store
        self.interval = interval
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_live_check: dict[int, float] = {}
        self._last_purge: float | None = None

    # ------------------------------------------------------------ lifecycle
    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def wake(self) -> None:
        """Força uma verificação imediata."""
        self._wake.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            self._purge_if_due()
            try:
                self.tick()
            except Exception:
                log.exception("Erro no ciclo do agendador")
            self._wake.wait(self.interval)
            self._wake.clear()

    def _purge_if_due(self) -> None:
        now = time.monotonic()
        if self._last_purge is not None and now - self._last_purge < PURGE_EVERY_SECONDS:
            return
        self._last_purge = now
        try:
            jobs, events = self.store.purge_older_than()
            if jobs or events:
                log.info("Limpeza de dados antigos: %d agendamento(s) e %d evento(s) apagados", jobs, events)
        except Exception:
            log.exception("Falha ao apagar dados antigos")

    # ----------------------------------------------------------------- tick
    def tick(self) -> None:
        jobs = self.store.active_jobs()
        if not jobs:
            return
        now = utcnow()
        # Jobs pendentes cujo horário não chegou não precisam da API.
        if all(j["state"] == "pending" and parse_iso(j["start_at"]) > now for j in jobs):
            return
        if not self.yt.is_authenticated():
            return
        for job in jobs:
            try:
                self._process(job, now)
            except NotAuthenticated:
                return
            except HttpError as e:
                _, msg = api_error(e)
                self._note(job, job["state"], tr("Erro da API do YouTube: {error}", error=msg), "error")
                if job["state"] == "starting" and now > self._deadline(job):
                    self._fail(job, tr("Não foi possível iniciar: {error}", error=msg))
            except Exception as e:  # noqa: BLE001
                log.exception("Erro processando job %s", job["id"])
                self._note(job, job["state"], tr("Erro inesperado: {error}", error=e), "error")

    def _process(self, job: dict, now) -> None:
        if job["state"] == "pending":
            if now < parse_iso(job["start_at"]):
                return
            if not self._note(job, "starting", tr("Horário atingido; iniciando transmissão")):
                return  # cancelado ou alterado enquanto o ciclo rodava
            job = self.store.get_job(job["id"])
        if job["state"] == "starting":
            self._advance_start(job, now)
        elif job["state"] == "live":
            self._handle_live(job, now)

    # --------------------------------------------------------------- start
    def _advance_start(self, job: dict, now) -> None:
        b = self.yt.get_broadcast(job["broadcast_id"])
        if b is None:
            return self._fail(job, tr("Transmissão não encontrada no YouTube (foi excluída?)"))

        life = b["status"]["lifeCycleStatus"]
        if life == "live":
            return self._went_live(job)
        if life in ("complete", "revoked"):
            return self._fail(job, tr('A transmissão já está no estado "{state}"', state=life))
        if now > self._deadline(job):
            return self._fail(
                job, tr("Tempo de espera de {minutes} min esgotado. Último status: {status}",
                       minutes=job["wait_minutes"], status=job["message"])
            )
        if life in ("testStarting", "liveStarting"):
            return self._note(job, "starting", tr("YouTube processando a transição ({state})...", state=life))

        stream_id = b["contentDetails"].get("boundStreamId")
        if not stream_id:
            return self._note(job, "starting", tr("Nenhuma chave de transmissão vinculada; aguardando vínculo"), "warning")

        stream_status = self.yt.get_stream_status(stream_id)
        if stream_status != "active":
            return self._note(
                job, "starting", tr("Aguardando sinal do encoder na chave (status: {status})", status=stream_status), "warning"
            )

        monitor = b["contentDetails"].get("monitorStream", {}).get("enableMonitorStream", False)
        target = "live" if (life == "testing" or not monitor) else "testing"
        self._transition_start(job, target)

    def _transition_start(self, job: dict, target: str) -> None:
        if not self._still_current(job):
            return  # cancelado pelo usuário durante as consultas à API: não coloca no ar
        try:
            self.yt.transition(job["broadcast_id"], target)
            self._note(job, "starting", tr('Transição para "{target}" solicitada', target=target))
        except HttpError as e:
            reason, msg = api_error(e)
            if reason == "redundantTransition":
                return
            if target == "live" and reason == "invalidTransition":
                # Transmissões com "monitor stream" precisam passar por testing antes.
                self.yt.transition(job["broadcast_id"], "testing")
                self._note(job, "starting", tr('Transição para "testing" solicitada (pré-requisito do live)'))
            elif reason == "errorStreamInactive":
                self._note(job, "starting", tr("Encoder ainda sem sinal; aguardando"), "warning")
            else:
                raise

    def _went_live(self, job: dict) -> None:
        msg = tr("No ar (encerramento automático agendado)") if job["auto_stop"] and job["end_at"] else tr("No ar")
        self._note(job, "live", msg)

    # ---------------------------------------------------------------- live
    def _handle_live(self, job: dict, now) -> None:
        if job["auto_stop"] and job["end_at"] and now >= parse_iso(job["end_at"]):
            b = self.yt.get_broadcast(job["broadcast_id"])
            if b is None or b["status"]["lifeCycleStatus"] in ("complete", "revoked"):
                return self._note(job, "done", tr("Transmissão já estava encerrada"))
            if not self._still_current(job):
                return  # encerramento automático cancelado pelo usuário
            try:
                self.yt.transition(job["broadcast_id"], "complete")
            except HttpError as e:
                if api_error(e)[0] != "redundantTransition":
                    raise
            return self._note(job, "done", tr("Transmissão encerrada automaticamente"))

        # Confere de vez em quando se a live foi encerrada fora do app.
        last = self._last_live_check.get(job["id"], 0.0)
        if time.monotonic() - last < LIVE_RECHECK_SECONDS:
            return
        self._last_live_check[job["id"]] = time.monotonic()
        b = self.yt.get_broadcast(job["broadcast_id"])
        if b is None or b["status"]["lifeCycleStatus"] in ("complete", "revoked"):
            self._last_live_check.pop(job["id"], None)
            self._note(job, "done", tr("Transmissão encerrada"))

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _deadline(job: dict):
        return parse_iso(job["start_at"]) + timedelta(minutes=job["wait_minutes"])

    def _still_current(self, job: dict) -> bool:
        """Relê o job: True se ninguém mudou o estado dele desde o início do ciclo."""
        current = self.store.get_job(job["id"])
        return bool(current) and current["state"] == job["state"]

    def _note(self, job: dict, state: str, message: str, level: str = "info") -> bool:
        """Atualiza estado/mensagem e registra no log só quando algo muda.

        Só grava se o estado no banco ainda for o que este ciclo leu: um cancelamento
        feito pelo usuário enquanto o ciclo rodava nunca é sobrescrito. Retorna False
        nesse caso."""
        if state == job["state"] and message == job["message"]:
            return True
        if not self.store.update_job(job["id"], expected_state=job["state"], state=state, message=message):
            log.info("Job %s mudou durante o ciclo (provavelmente cancelado); ignorando", job["id"])
            return False
        self.store.log(job["id"], level, f"[{job['title']}] {message}")
        job["state"], job["message"] = state, message
        if state in ("done", "failed", "cancelled"):
            self._last_live_check.pop(job["id"], None)
        return True

    def _fail(self, job: dict, message: str) -> None:
        self._note(job, "failed", message, "error")
