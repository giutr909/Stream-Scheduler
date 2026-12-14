"""Hora oficial: sincroniza com servidores NTP e corrige o relógio local.

Todo o agendamento usa utcnow(), que aplica o desvio (offset) medido contra
servidores de hora oficiais (NTP.br — hora legal brasileira — com fallbacks).
Se o NTP (UDP 123) estiver bloqueado, usa o cabeçalho Date de servidores HTTPS.
"""

import logging
import secrets
import socket
import struct
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

log = logging.getLogger(__name__)

NTP_SERVERS = ["a.st1.ntp.br", "b.st1.ntp.br", "c.st1.ntp.br", "time.google.com", "time.cloudflare.com", "pool.ntp.org"]
HTTP_SERVERS = ["https://www.google.com", "https://www.cloudflare.com", "https://www.googleapis.com"]
NTP_EPOCH = 2208988800  # segundos entre 1900-01-01 e 1970-01-01
RESYNC_SECONDS = 1800
MAX_OFFSET_WARNING = 2.0  # avisa se o relógio do PC estiver mais de 2 s fora
NTP_SAMPLES = 3  # quantas fontes NTP consultar por sincronização
HTTPS_TOLERANCE = 3.0  # o cabeçalho Date tem resolução de 1 s: NTP "concorda" se ficar a até 3 s dele
NTP_AGREEMENT = 1.0  # sem HTTPS, as fontes NTP precisam concordar entre si dentro de 1 s
MAX_NTP_ONLY_OFFSET = 300  # sem a âncora HTTPS, desvio acima de 5 min é tratado como suspeito


class OfficialClock:
    def __init__(self):
        self.offset = 0.0  # segundos a somar ao relógio local
        self.source: str | None = None
        self.synced_at: float | None = None  # time.time() local da última sincronização
        self.last_error: str | None = None
        self._https_anchored = False  # nunca rebaixa um desvio já autenticado por HTTPS para NTP puro
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def now(self) -> float:
        return time.time() + self.offset

    # ------------------------------------------------------------------ sync
    @staticmethod
    def _ntp_offset(server: str, timeout: float = 3.0) -> float:
        # Carimbo de transmissão aleatório: o servidor o devolve como "origem", o que prende
        # a resposta a esta pergunta (resposta solta enviada por outro host é descartada).
        nonce = secrets.token_bytes(8)
        packet = b"\x1b" + 39 * b"\0" + nonce  # LI=0, VN=3, Mode=3 (cliente)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(timeout)
            s.connect((server, 123))  # só aceita datagramas vindos do endereço consultado
            t0 = time.time()
            s.send(packet)
            data = s.recv(512)
            t3 = time.time()
        if len(data) < 48:
            raise ValueError("resposta NTP curta")
        if data[24:32] != nonce:
            raise ValueError("resposta NTP não corresponde à consulta")
        if data[0] & 0x07 != 4:
            raise ValueError("resposta NTP com modo inválido")
        stratum = data[1]
        if stratum == 0 or stratum > 15:
            raise ValueError(f"stratum inválido ({stratum})")

        def ts(off):
            sec, frac = struct.unpack("!II", data[off:off + 8])
            return sec - NTP_EPOCH + frac / 2**32

        t1, t2 = ts(32), ts(40)  # recebido / transmitido pelo servidor
        return ((t1 - t0) + (t2 - t3)) / 2

    @staticmethod
    def _http_offset(url: str, timeout: float = 5.0) -> float:
        if not url.startswith("https://"):
            raise ValueError("somente HTTPS")
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "stream-scheduler"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                date = resp.headers["Date"]
        except urllib.error.HTTPError as e:
            # Ex.: www.googleapis.com responde 404 sobre TLS verificado, mas traz o cabeçalho Date autêntico.
            date = e.headers.get("Date") if e.headers else None
            if not date:
                raise
        t1 = time.time()
        server = parsedate_to_datetime(date).timestamp() + 0.5  # Date tem resolução de 1 s
        return server - (t0 + t1) / 2

    def sync(self) -> bool:
        """Mede o desvio do relógio local.

        O NTP é preciso, mas não é autenticado: alguém na mesma rede pode forjar as
        respostas. O HTTPS (certificado verificado) é menos preciso (1 s), mas confiável.
        Por isso o HTTPS é a âncora: a mediana do NTP só é usada se concordar com ele;
        se discordar, vale a hora do HTTPS. Sem HTTPS, as fontes NTP precisam concordar
        entre si e o desvio não pode passar de 1 h.
        """
        ntp: list[tuple[float, str]] = []
        errors = []
        for server in NTP_SERVERS:
            if len(ntp) >= NTP_SAMPLES:
                break
            try:
                ntp.append((self._ntp_offset(server), f"NTP {server}"))
            except Exception as e:  # noqa: BLE001
                errors.append(f"{server}: {e}")
        https: tuple[float, str] | None = None
        for url in HTTP_SERVERS:
            try:
                https = (self._http_offset(url), f"HTTPS {url}")
                break
            except Exception as e:  # noqa: BLE001
                errors.append(f"{url}: {e}")

        ntp.sort(key=lambda s: s[0])
        median = ntp[(len(ntp) - 1) // 2] if ntp else None  # mediana inferior

        if https:
            self._https_anchored = True
            if median and abs(median[0] - https[0]) <= HTTPS_TOLERANCE:
                return self._apply(*median)
            if median:
                log.warning("Hora do NTP (%s, %+.1f s) discorda da fonte HTTPS (%+.1f s); usando HTTPS",
                            median[1], median[0], https[0])
            return self._apply(*https)

        if self._https_anchored:
            log.warning("Fontes HTTPS indisponíveis na ressincronização; mantendo último desvio autenticado (%.3fs)",
                        self.offset)
            return self._fail("fonte HTTPS indisponível; mantendo último desvio autenticado")
        if not ntp:
            return self._fail("; ".join(errors) or "nenhuma fonte respondeu")
        if len(ntp) < 2 or ntp[-1][0] - ntp[0][0] > NTP_AGREEMENT:
            return self._fail("fontes NTP insuficientes ou discordantes, sem fonte HTTPS para confirmar")
        if abs(median[0]) > MAX_NTP_ONLY_OFFSET:
            log.error("NTP indica desvio de %.0f s sem confirmação HTTPS; ignorado por segurança", median[0])
            return self._fail("desvio suspeito sem confirmação HTTPS")
        return self._apply(*median)

    def _fail(self, error: str) -> bool:
        with self._lock:
            self.last_error = error
        log.warning("Hora oficial não atualizada, mantendo offset %.3fs: %s", self.offset, error)
        return False

    def _apply(self, offset: float, source: str) -> bool:
        with self._lock:
            self.offset, self.source, self.synced_at, self.last_error = offset, source, time.time(), None
        level = logging.WARNING if abs(offset) > MAX_OFFSET_WARNING else logging.INFO
        log.log(level, "Hora oficial via %s: relógio local com desvio de %+.3f s", source, offset)
        return True

    # ------------------------------------------------------------ background
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.sync()
        self._thread = threading.Thread(target=self._loop, name="clock-sync", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.wait(RESYNC_SECONDS if self.synced_at else 60):
            self.sync()

    def status(self) -> dict:
        return {
            "now": to_iso(utcnow()),
            "offset_seconds": round(self.offset, 3),
            "source": self.source,
            "synced": self.synced_at is not None,
            "synced_at": to_iso(datetime.fromtimestamp(self.synced_at + self.offset, timezone.utc))
            if self.synced_at else None,
            "error": self.last_error,
        }


clock = OfficialClock()


def utcnow() -> datetime:
    """Hora atual em UTC, corrigida pela hora oficial."""
    return datetime.fromtimestamp(clock.now(), timezone.utc).replace(microsecond=0)


def to_utc(dt: datetime) -> datetime:
    """Converte para UTC; datetimes sem fuso são tratados como hora local."""
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt.astimezone(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    """Formato RFC 3339 aceito pela API do YouTube (ex.: 2026-12-13T20:00:00Z)."""
    return to_utc(dt).isoformat().replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    return to_utc(datetime.fromisoformat(value.replace("Z", "+00:00")))
