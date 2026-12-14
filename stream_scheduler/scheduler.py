"""Loop em segundo plano que coloca as transmissões no ar no horário agendado.

Fluxo de um agendamento:
  pending  -> (horário atingido) -> starting
  starting -> espera o encoder enviar sinal para a chave vinculada (stream "active"),
              faz a transição ready -> [testing ->] live
  live     -> se auto_stop, encerra (complete) no horário de término
  done / failed / cancelled = estados finais

Importante: o YouTube só aceita a transição para "live" quando o encoder
(OBS, vMix, hardware...) já está enviando vídeo para a chave da transmissão.

Rotinas (routines.py): a cada minuto (ou logo após uma rotina mudar) o loop confere se alguma
ocorrência entrou na janela de antecedência da rotina; se sim, cria a transmissão no YouTube,
vincula a chave e cria o agendamento normal acima. Cada ocorrência é reservada no banco antes
da chamada à API, então nunca vira duas transmissões.
"""

import logging
import threading
import time
from datetime import timedelta

from googleapiclient.errors import HttpError

from .i18n import tr
from .routines import occurrences, render_description, render_title
from .storage import Store
from .timeutil import parse_iso, to_iso, utcnow
from .youtube_client import NotAuthenticated, YouTubeClient, api_error

log = logging.getLogger(__name__)

LIVE_RECHECK_SECONDS = 300  # de quanto em quanto tempo conferir se uma live já terminou
PURGE_EVERY_SECONDS = 24 * 3600  # limpeza diária dos dados antigos (storage.RETENTION_DAYS)
ROUTINE_CHECK_SECONDS = 60  # de quanto em quanto tempo conferir as rotinas (só banco local, sem API)
ROUTINE_MAX_PER_PASS = 5  # no máximo 5 transmissões criadas por ciclo (protege a cota diária)
ROUTINE_RETRY_SECONDS = 600  # após uma falha: 10 min, 20 min, 40 min... até 6 h
ROUTINE_RETRY_MAX = 6 * 3600
QUOTA_BACKOFF_SECONDS = 3600  # cota da API esgotada: rotinas param por 1 h
ROUTINE_SETTLE_SECONDS = 10  # rotina recém-salva: espera as miniaturas chegarem antes de criar
THUMB_RETRY_DELAYS = (180, 900)  # miniatura recusada logo após criar: tenta de novo em 3 e 15 min
QUOTA_REASONS = {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded", "userRateLimitExceeded"}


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
        self._last_routine_check: float | None = None
        self._routines_due = True
        self._routine_retry: dict[int, tuple[float, int]] = {}  # rotina -> (tentar após, nº de falhas)
        self._quota_backoff_until = 0.0
        # transmissão -> (rotina, reserva, dia da semana, tentativa, quando tentar)
        self._thumb_retry: dict[str, tuple[int, int, int, int, float]] = {}
        # Reservar uma ocorrência e mudar o horário das já criadas (web.py) nunca acontecem juntos.
        self.routine_lock = threading.Lock()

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

    def routine_changed(self, routine_id: int | None = None) -> None:
        """Rotina criada/alterada/ativada: zera a espera após falhas e confere já."""
        if routine_id is not None:
            self._routine_retry.pop(routine_id, None)
        self._routines_due = True
        self._wake.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            self._purge_if_due()
            self._routines_if_due()
            self._thumb_retries_if_due()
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

    # ------------------------------------------------------------- rotinas
    def _routines_if_due(self) -> None:
        now = time.monotonic()
        if not self._routines_due and self._last_routine_check is not None \
                and now - self._last_routine_check < ROUTINE_CHECK_SECONDS:
            return
        self._routines_due = False
        self._last_routine_check = now
        try:
            self.materialize_routines()
        except Exception:
            log.exception("Erro processando rotinas")

    def _retry_blocked(self, routine_id: int) -> bool:
        until = self._routine_retry.get(routine_id, (0.0, 0))[0]
        return time.monotonic() < until

    def materialize_routines(self) -> int:
        """Cria as transmissões das ocorrências que entraram na janela de antecedência.
        Retorna quantas foram criadas."""
        if time.monotonic() < self._quota_backoff_until:
            return 0
        routines = self.store.list_routines(enabled_only=True)
        if not routines:
            return 0
        now = utcnow()
        todo = []
        for r in routines:
            if self._retry_blocked(r["id"]):
                continue
            if self._settling(r):
                self._routines_due = True  # confere de novo no próximo ciclo
                continue
            occ = occurrences(r, now, now + timedelta(hours=r["ahead_hours"]))
            if not occ:
                continue
            done = self.store.handled_occurrences(r["id"], to_iso(now))
            todo.extend((start, end, r) for start, end in occ if to_iso(start) not in done)
        if not todo or not self.yt.is_authenticated():
            return 0
        todo.sort(key=lambda x: x[0])
        created = 0
        for start, end, r in todo[:ROUTINE_MAX_PER_PASS]:
            if self._retry_blocked(r["id"]):
                continue  # falhou agora há pouco neste mesmo ciclo
            if self._create_occurrence(r["id"], start, end):
                created += 1
            if time.monotonic() < self._quota_backoff_until:
                return created
        if len(todo) > ROUTINE_MAX_PER_PASS:
            self._routines_due = True  # o resto fica para o próximo ciclo
        return created

    @staticmethod
    def _settling(routine: dict) -> bool:
        return (utcnow() - parse_iso(routine["updated_at"])).total_seconds() < ROUTINE_SETTLE_SECONDS

    def _create_occurrence(self, routine_id: int, start, end) -> bool:
        with self.routine_lock:
            routine = self.store.get_routine(routine_id)  # relê: pode ter sido pausada/editada agora
            if not routine or not routine["enabled"] or self._settling(routine):
                return False
            if occurrences(routine, start - timedelta(seconds=1), start) != [(start, end)]:
                return False  # horário/dias mudaram desde a lista desta passada
            reserved = self.store.reserve_run(routine_id, to_iso(start))
        if not reserved:
            return False
        run_id, number = reserved
        title = render_title(routine["title_template"], start, end, number) or routine["name"]
        description = render_description(routine["description_template"], start, end, number)
        try:
            b = self.yt.create_broadcast(
                title=title, description=description, scheduled_start=start, scheduled_end=end,
                privacy=routine["privacy"], made_for_kids=routine["made_for_kids"], latency=routine["latency"],
                enable_dvr=routine["enable_dvr"], auto_start=False, auto_stop=False,
            )
        except NotAuthenticated:
            self.store.release_run(run_id, routine_id, number)
            return False
        except HttpError as e:
            reason, msg = api_error(e)
            message = tr("Não foi possível criar a transmissão: {error}", error=msg)
            if 400 <= e.resp.status < 500:
                # Recusa definitiva do YouTube: nada foi criado, pode tentar de novo depois.
                self.store.release_run(run_id, routine_id, number)
            else:
                # Erro do servidor: a transmissão pode ter sido criada; não arrisca duplicar.
                self.store.finish_run(run_id, "failed", message + " " + tr("(confira no YouTube)"))
            self._routine_failed(routine, reason, message)
            return False
        except Exception as e:  # noqa: BLE001  (rede caiu no meio: mesma cautela do erro 5xx)
            log.exception("Falha criando transmissão da rotina %s", routine_id)
            message = tr("Não foi possível criar a transmissão: {error}", error=type(e).__name__)
            self.store.finish_run(run_id, "failed", message + " " + tr("(confira no YouTube)"))
            self._routine_failed(routine, "", message)
            return False

        bid = b["id"]
        self.store.finish_run(run_id, "creating", broadcast_id=bid)
        warning = None
        try:
            self.yt.bind(bid, routine["stream_id"])
        except HttpError as e:
            warning = tr("Transmissão criada, mas falhou ao vincular a chave: {error}", error=api_error(e)[1])
        except Exception as e:  # noqa: BLE001
            warning = tr("Transmissão criada, mas falhou ao vincular a chave: {error}", error=type(e).__name__)
        thumb_warning = self._upload_routine_thumb(routine_id, bid, start.astimezone().weekday(), run_id)
        for extra in (thumb_warning, self._add_to_playlists(routine["playlist_ids"], bid)):
            if extra:
                warning = f"{warning} · {extra}" if warning else extra
        job = self.store.add_job(bid, title, start, end, routine["auto_stop"] and bool(end), routine["wait_minutes"])
        self.store.finish_run(run_id, "created", warning, job_id=job["id"])
        self.store.update_routine(routine_id, last_error=warning)
        self.store.log(job["id"], "info", f"[{title}] " + tr('Transmissão criada pela rotina "{name}"', name=routine["name"]))
        if warning:
            self.store.log(job["id"], "warning", f"[{title}] {warning}")
        self._routine_retry.pop(routine_id, None)
        return True

    def _upload_routine_thumb(self, routine_id: int, broadcast_id: str, weekday: int, run_id: int,
                              attempt: int = 0) -> str | None:
        """Envia a miniatura da ocorrência (a do dia da semana tem prioridade sobre a geral).
        Falhar aqui não impede a transmissão: retorna o aviso, ou None. Logo depois de criar a
        transmissão o YouTube às vezes ainda recusa a miniatura; por isso há novas tentativas."""
        thumb = self.store.routine_thumb_for(routine_id, weekday)
        if not thumb:
            return None
        try:
            self.yt.set_thumbnail(broadcast_id, *thumb)
            return None
        except HttpError as e:
            msg = api_error(e)[1]
        except Exception as e:  # noqa: BLE001
            msg = type(e).__name__
        if attempt < len(THUMB_RETRY_DELAYS):
            due = time.monotonic() + THUMB_RETRY_DELAYS[attempt]
            self._thumb_retry[broadcast_id] = (routine_id, run_id, weekday, attempt + 1, due)
            return tr("Miniatura não enviada; o app tenta de novo em alguns minutos. YouTube: {error}", error=msg)
        return tr("Miniatura não enviada. YouTube: {error}", error=msg)

    def _add_to_playlists(self, playlist_ids: list[str], broadcast_id: str) -> str | None:
        """Coloca a transmissão nas playlists da rotina. Retorna o aviso de falha, ou None."""
        errors = []
        for pid in playlist_ids:
            try:
                self.yt.add_to_playlist(pid, broadcast_id)
            except HttpError as e:
                errors.append(api_error(e)[1])
            except Exception as e:  # noqa: BLE001
                errors.append(type(e).__name__)
        return tr("Não foi possível pôr na playlist: {error}", error="; ".join(errors)) if errors else None

    def _thumb_retries_if_due(self) -> None:
        now = time.monotonic()
        for bid, (routine_id, run_id, weekday, attempt, due) in list(self._thumb_retry.items()):
            if now < due:
                continue
            del self._thumb_retry[bid]
            try:
                if not self.yt.is_authenticated():
                    continue
                warning = self._upload_routine_thumb(routine_id, bid, weekday, run_id, attempt)
            except Exception:  # noqa: BLE001
                log.exception("Erro reenviando miniatura de %s", bid)
                continue
            self.store.finish_run(run_id, "created", warning)
            routine = self.store.get_routine(routine_id)
            if routine is not None:
                self.store.update_routine(routine_id, last_error=warning)
                if warning is None:
                    self.store.log(None, "info", f"[{routine['name']}] " + tr("Miniatura enviada para {id}", id=bid))
                elif bid not in self._thumb_retry:  # última tentativa
                    self.store.log(None, "warning", f"[{routine['name']}] {warning}")

    def _routine_failed(self, routine: dict, reason: str, message: str) -> None:
        if reason in QUOTA_REASONS:
            self._quota_backoff_until = time.monotonic() + QUOTA_BACKOFF_SECONDS
        fails = self._routine_retry.get(routine["id"], (0.0, 0))[1] + 1
        delay = min(ROUTINE_RETRY_SECONDS * 2 ** (fails - 1), ROUTINE_RETRY_MAX)
        self._routine_retry[routine["id"]] = (time.monotonic() + delay, fails)
        if routine.get("last_error") != message:
            self.store.update_routine(routine["id"], last_error=message)
            self.store.log(None, "error", f"[{routine['name']}] {message}")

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
                self._note(job, job["state"], tr("Erro inesperado: {error}", error=type(e).__name__), "error")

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
