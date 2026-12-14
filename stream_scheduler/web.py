"""API HTTP local + interface.

Só escuta em 127.0.0.1. Toda rota /api/ exige o token secreto da execução
(ver security.py); o token é entregue apenas à janela do app.
"""

import asyncio
import json
import logging
import os
import shlex
import sys
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path as FsPath
from typing import Annotated, Callable, Literal

from fastapi import FastAPI, File, HTTPException, Path, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from googleapiclient.errors import HttpError
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import config
from .errors import UserError
from . import i18n
from .i18n import tr
from .imaging import prepare_thumbnail
from .routines import (MAX_AHEAD_HOURS, MAX_ROUTINES, duration_minutes, next_occurrences, occurrence_on,
                       render_description, render_title)
from .scheduler import Scheduler
from .security import SecurityMiddleware, consume_bootstrap_code, write_private_text
from .storage import Store
from .timeutil import clock, parse_iso, to_iso, to_utc, utcnow
from .youtube_client import NotAuthenticated, YouTubeClient, api_error, sanitize_client_config

log = logging.getLogger(__name__)

yt = YouTubeClient(config.CLIENT_SECRET_PATH, config.TOKEN_PATH, config.LEGACY_TOKEN_PATH)
store = Store(config.DB_PATH)
scheduler = Scheduler(yt, store, interval=config.TICK_SECONDS)

# Callback registrado pelo app desktop para trazer a janela à frente.
show_window_callback: Callable[[], None] | None = None

# IDs do YouTube: letras, números, _ e - (bloqueia qualquer outra coisa na URL).
YtId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{1,64}$")]

MAX_THUMB_UPLOAD = 25 * 1024 * 1024
MAX_SECRET_UPLOAD = 64 * 1024


def _log_clock() -> None:
    st = clock.status()
    if st["synced"]:
        level = "warning" if abs(st["offset_seconds"]) > 2 else "info"
        store.log(None, level, tr("Hora oficial obtida via {source}: relógio do PC com desvio de {offset} s "
                                  "(corrigido automaticamente)", source=st["source"],
                                  offset=f"{st['offset_seconds']:+.3f}"))
    else:
        store.log(None, "error", tr("Não foi possível obter a hora oficial pela internet; "
                                    "usando o relógio do PC até a próxima tentativa"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await asyncio.to_thread(clock.start)  # sincroniza antes de agendar qualquer coisa
    _log_clock()
    scheduler.start()
    store.log(None, "info", tr("Agendador iniciado"))
    yield
    scheduler.stop()
    clock.stop()


# Sem documentação interativa (/docs, /openapi.json): não há por que expor o mapa da API.
app = FastAPI(title=config.APP_NAME, lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SecurityMiddleware)
app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")


@app.exception_handler(NotAuthenticated)
async def _not_auth(_req: Request, exc: NotAuthenticated):
    # 409 (e não 401): 401 fica reservado para token da API inválido.
    return JSONResponse(status_code=409, content={"detail": str(exc), "reason": "youtube_not_connected"})


@app.exception_handler(HttpError)
async def _http_error(_req: Request, exc: HttpError):
    reason, msg = api_error(exc)
    return JSONResponse(status_code=502, content={"detail": f"YouTube: {msg}", "reason": reason})


@app.exception_handler(UserError)
async def _user_error(_req: Request, exc: UserError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def _unexpected(_req: Request, exc: Exception):
    log.exception("Erro inesperado na API", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Erro interno. Detalhes no arquivo de log."})


# ------------------------------------------------------------------ models
Privacy = Literal["private", "unlisted", "public"]
Latency = Literal["normal", "low", "ultraLow"]


class StrictModel(BaseModel):
    # Campos não previstos são recusados (bloqueia adulteração de campos).
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


StreamRef = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
PlaylistIds = Annotated[list[StreamRef], Field(default_factory=list, max_length=20)]


class BroadcastIn(StrictModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field("", max_length=5000)
    scheduled_start: datetime
    scheduled_end: datetime | None = None
    privacy: Privacy = "private"
    stream_id: StreamRef | None = None
    create_stream: bool = False
    latency: Latency = "normal"
    made_for_kids: bool = False
    enable_dvr: bool = True
    yt_auto_start: bool = False
    yt_auto_stop: bool = False
    schedule_start: bool = True
    schedule_stop: bool = False
    wait_minutes: int = Field(15, ge=1, le=240)
    playlist_ids: PlaylistIds

    @model_validator(mode="after")
    def _check(self):
        if self.scheduled_end and to_utc(self.scheduled_end) <= to_utc(self.scheduled_start):
            raise ValueError(tr("O término deve ser depois do início"))
        if self.schedule_stop and not self.scheduled_end:
            raise ValueError(tr("Encerramento automático exige horário de término"))
        return self


class BroadcastUpdate(StrictModel):
    title: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = Field(None, max_length=5000)
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    clear_end: bool = False
    privacy: Privacy | None = None
    made_for_kids: bool | None = None
    latency: Latency | None = None
    enable_dvr: bool | None = None
    yt_auto_start: bool | None = None
    yt_auto_stop: bool | None = None
    # Chave: None = não mexer; "" = desvincular; id = vincular; create_stream = criar nova
    stream_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{0,64}$")] | None = None
    create_stream: bool = False
    # Agendador: None = não mexer
    schedule_start: bool | None = None
    schedule_stop: bool = False
    wait_minutes: int = Field(15, ge=1, le=240)
    # Playlists: a tela manda só a diferença em relação ao que o YouTube informou.
    playlists_add: PlaylistIds
    playlists_remove: PlaylistIds


class StreamIn(StrictModel):
    title: str = Field(min_length=1, max_length=128)
    ingestion_type: Literal["rtmp", "hls", "dash"] = "rtmp"


class JobIn(StrictModel):
    broadcast_id: StreamRef
    start_at: datetime | None = None  # padrão: horário agendado da transmissão
    end_at: datetime | None = None  # padrão: término agendado da transmissão
    auto_stop: bool = False
    wait_minutes: int = Field(15, ge=1, le=240)


HHMM = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
Weekday = Annotated[int, Field(ge=0, le=6)]  # segunda = 0 ... domingo = 6


class RoutineIn(StrictModel):
    name: str = Field(min_length=1, max_length=100)
    enabled: bool = True
    weekdays: list[Weekday] = Field(min_length=1, max_length=7)
    start_time: HHMM
    end_time: HHMM | None = None
    title_template: str = Field(min_length=1, max_length=200)
    description_template: str = Field("", max_length=5000)
    privacy: Privacy = "private"
    latency: Latency = "normal"
    made_for_kids: bool = False
    enable_dvr: bool = True
    stream_id: StreamRef
    auto_stop: bool = False
    wait_minutes: int = Field(15, ge=1, le=240)
    ahead_hours: int = Field(24, ge=1, le=MAX_AHEAD_HOURS)
    next_number: int = Field(1, ge=0, le=1_000_000)
    playlist_ids: PlaylistIds

    @model_validator(mode="after")
    def _check(self):
        self.weekdays = sorted(set(self.weekdays))
        if self.end_time is not None and duration_minutes(self.start_time, self.end_time) is None:
            raise ValueError(tr("O término deve ser diferente do início"))
        if self.auto_stop and not self.end_time:
            raise ValueError(tr("Encerramento automático exige horário de término"))
        return self


class RoutineUpdate(RoutineIn):
    # Levar as mudanças para as transmissões que a rotina já criou no YouTube (sem excluir nada).
    apply_existing: bool = False
    thumbs_changed: bool = False  # a tela trocou miniaturas: reenviar às transmissões já criadas


class RoutinePreviewIn(StrictModel):
    weekdays: list[Weekday] = Field(default_factory=list, max_length=7)
    start_time: HHMM
    end_time: HHMM | None = None
    title_template: str = Field("", max_length=200)
    next_number: int = Field(1, ge=0, le=1_000_000)
    count: int = Field(5, ge=1, le=10)


class EnabledIn(StrictModel):
    enabled: bool


class AutostartIn(StrictModel):
    enabled: bool


class LanguageIn(StrictModel):
    language: Literal["pt-BR", "en", "es"]


class BootstrapExchangeIn(StrictModel):
    code: str = Field(min_length=16, max_length=128)


# --------------------------------------------------------------- helpers
def _replace_jobs(broadcast_id: str, reason: str) -> None:
    for job in store.active_jobs_for(broadcast_id):
        store.update_job(job["id"], state="cancelled", message=reason)


def _schedule(broadcast_id, title, start, end, auto_stop, wait_minutes) -> dict:
    _replace_jobs(broadcast_id, tr("Substituído por novo agendamento"))
    job = store.add_job(broadcast_id, title, start, end, auto_stop, wait_minutes)
    store.log(job["id"], "info", f"[{title}] " + tr("Início automático agendado"))
    scheduler.wake()
    return job


def _bind_stream(broadcast_id: str, title: str, stream_id: str | None, create: bool) -> str | None:
    if create:
        s = yt.create_stream(tr("{title} - chave", title=title))
        stream_id = s["id"]
        store.log(None, "info", tr("Chave de transmissão criada: {name}", name=s["snippet"]["title"]))
    yt.bind(broadcast_id, stream_id or None)
    return stream_id


def _update_playlists(video_id: str, add: list[str], remove: list[str]) -> list[str]:
    """Põe/tira o vídeo das playlists. Retorna os avisos de falha (não interrompe o resto)."""
    errors = []
    for pid, fn in [*((p, yt.add_to_playlist) for p in add), *((p, yt.remove_from_playlist) for p in remove)]:
        try:
            fn(pid, video_id)
        except HttpError as e:
            errors.append(api_error(e)[1])
    return [tr("Não foi possível atualizar a playlist: {error}", error="; ".join(errors))] if errors else []


KEY_PLACEHOLDER = "{chave}"


def _strip_stream_key(stream: dict) -> dict:
    """Remove a chave secreta da resposta; ela só é entregue sob pedido explícito.

    Além do campo streamName, a chave é trocada por {chave} em qualquer outro campo de
    ingestionInfo (endereços HLS/DASH podem trazê-la embutida, ex.: ...?cid=CHAVE).
    """
    ing = stream.get("cdn", {}).get("ingestionInfo")
    if not ing:
        return stream
    key = ing.get("streamName")
    clean = {}
    for k, v in ing.items():
        if k == "streamName":
            continue
        if key and isinstance(v, str) and key in v:
            v = v.replace(key, KEY_PLACEHOLDER)
        clean[k] = v
    return {**stream, "cdn": {**stream["cdn"], "ingestionInfo": clean}}


async def _read_limited(file: UploadFile, limit: int, what: str) -> bytes:
    data = await file.read(limit + 1)
    if len(data) > limit:
        size = f"{limit // 1024 // 1024 or limit // 1024} {'MB' if limit >= 1024 * 1024 else 'KB'}"
        raise UserError(tr("{what} grande demais (máx. {size})", what=what, size=size))
    return data


# ---------------------------------------------------------------- app/UI
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(config.STATIC_DIR / "index.html")


@app.post("/api/session/exchange")
def exchange_bootstrap_code(data: BootstrapExchangeIn):
    """Troca o código descartável do modo `serve` pelo token da API (uso único)."""
    token = consume_bootstrap_code(data.code)
    if not token:
        raise HTTPException(401, "Código de sessão inválido ou expirado")
    return {"token": token}


@app.get("/api/app")
def app_info():
    return {"name": config.APP_NAME, "version": config.APP_VERSION, "data_dir": str(config.DATA_DIR),
            "language": i18n.get_language(), "languages": i18n.LANGUAGES}


@app.put("/api/app/language")
def set_language(data: LanguageIn):
    return {"language": i18n.set_language(data.language)}


@app.post("/api/app/show")
def app_show():
    """Usado por uma segunda instância do app para trazer a janela existente à frente."""
    if show_window_callback:
        show_window_callback()
    return {"ok": True}


_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "StreamScheduler"


def _autostart_command() -> str:
    if config.FROZEN:
        return f'"{sys.executable}" --minimized'
    pythonw = FsPath(sys.executable).with_name("pythonw.exe")
    exe = pythonw if pythonw.exists() else FsPath(sys.executable)
    return f'"{exe}" "{config.PROJECT_ROOT / "run.py"}" --minimized'


def _linux_autostart_path() -> FsPath:
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME") or str(FsPath.home() / ".config")
    return FsPath(xdg_cfg) / "autostart" / "stream-scheduler.desktop"


def _linux_autostart_exec() -> str:
    if config.PACKAGED and not config.FROZEN:
        return "/usr/bin/stream-scheduler --minimized"
    if config.FROZEN:
        return f"{shlex.quote(sys.executable)} --minimized"
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(config.PROJECT_ROOT / 'run.py'))} --minimized"


@app.get("/api/app/autostart")
def get_autostart():
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
                winreg.QueryValueEx(k, _RUN_VALUE)
                return {"supported": True, "enabled": True, "os_name": "Windows"}
        except OSError:
            return {"supported": True, "enabled": False, "os_name": "Windows"}
    if sys.platform.startswith("linux"):
        desktop_file = _linux_autostart_path()
        enabled = False
        if desktop_file.exists():
            content = desktop_file.read_text(encoding="utf-8", errors="ignore")
            enabled = "Hidden=true" not in content and "X-GNOME-Autostart-enabled=false" not in content
        return {"supported": True, "enabled": enabled, "os_name": "Linux"}
    return {"supported": False, "enabled": False, "os_name": "sistema"}


@app.put("/api/app/autostart")
def set_autostart(data: AutostartIn):
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if data.enabled:
                winreg.SetValueEx(k, _RUN_VALUE, 0, winreg.REG_SZ, _autostart_command())
            else:
                try:
                    winreg.DeleteValue(k, _RUN_VALUE)
                except FileNotFoundError:
                    pass
        store.log(None, "info", tr("Iniciar com o Windows: ativado") if data.enabled else tr("Iniciar com o Windows: desativado"))
        return {"supported": True, "enabled": data.enabled, "os_name": "Windows"}
    if sys.platform.startswith("linux"):
        desktop_file = _linux_autostart_path()
        if data.enabled:
            desktop_file.parent.mkdir(parents=True, exist_ok=True)
            desktop_file.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                f"Name={config.APP_NAME}\n"
                "Comment=Agendador de transmissões ao vivo do YouTube\n"
                f"Exec={_linux_autostart_exec()}\n"
                "Icon=stream-scheduler\n"
                "Terminal=false\n"
                "Categories=AudioVideo;Video;\n"
                "X-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        else:
            try:
                desktop_file.unlink()
            except FileNotFoundError:
                pass
        store.log(None, "info", tr("Iniciar com o Linux: ativado") if data.enabled else tr("Iniciar com o Linux: desativado"))
        return {"supported": True, "enabled": data.enabled, "os_name": "Linux"}
    raise UserError(tr("Disponível apenas no Windows e no Linux"))


# --------------------------------------------------------------------- auth
_login_thread: threading.Thread | None = None


def _do_login():
    try:
        yt.login()
        ch = yt.channel()
        store.log(None, "info", tr("Conta conectada: {name}", name=ch["title"] if ch else tr("(sem canal)")))
        scheduler.wake()
    except UserError as e:
        store.log(None, "error", tr("Falha ao conectar conta: {error}", error=e))
    except Exception as e:  # noqa: BLE001
        log.exception("Falha no login OAuth")
        store.log(None, "error", tr("Falha ao conectar conta: {error}", error=type(e).__name__))


@app.get("/api/auth/status")
def auth_status():
    authed = yt.is_authenticated()
    channel = None
    if authed:
        try:
            channel = yt.channel()
        except Exception:  # noqa: BLE001
            channel = None
    return {
        "has_client_secret": yt.has_client_secret(),
        "client_secret_path": str(config.CLIENT_SECRET_PATH),
        "authenticated": authed,
        "login_in_progress": bool(_login_thread and _login_thread.is_alive()),
        "channel": channel,
    }


@app.post("/api/auth/client-secret")
async def upload_client_secret(file: UploadFile = File(...)):
    raw = await _read_limited(file, MAX_SECRET_UPLOAD, tr("Arquivo"))
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except Exception as e:  # noqa: BLE001
        raise UserError(tr("Arquivo não é um JSON válido")) from e
    # Regrava só o necessário (descarta campos inesperados) e força os endpoints oficiais do Google.
    clean = sanitize_client_config(data)
    write_private_text(config.CLIENT_SECRET_PATH, json.dumps(clean))
    store.log(None, "info", tr("Arquivo de credenciais OAuth importado"))
    return {"ok": True}


@app.post("/api/auth/login")
def auth_login():
    global _login_thread
    if not yt.has_client_secret():
        raise UserError(tr("Importe primeiro o arquivo de credenciais do Google Cloud"))
    if not (_login_thread and _login_thread.is_alive()):
        _login_thread = threading.Thread(target=_do_login, name="oauth-login", daemon=True)
        _login_thread.start()
    return {"started": True}


@app.post("/api/auth/logout")
def auth_logout():
    yt.logout()
    # Ao revogar o acesso, os dados do YouTube guardados localmente (títulos, histórico) são apagados.
    store.clear_all()
    store.log(None, "info", tr("Conta desconectada; agendamentos, rotinas e log locais apagados"))
    return {"ok": True}


# --------------------------------------------------------------- broadcasts
@app.get("/api/broadcasts")
def list_broadcasts(status: Literal["all", "upcoming", "active", "completed"] = "upcoming"):
    return yt.list_broadcasts(status)


@app.post("/api/broadcasts", status_code=201)
def create_broadcast(data: BroadcastIn):
    if to_utc(data.scheduled_start) < utcnow() - timedelta(minutes=1):
        raise UserError(tr("O horário de início deve estar no futuro"))

    b = yt.create_broadcast(
        title=data.title,
        description=data.description,
        scheduled_start=data.scheduled_start,
        scheduled_end=data.scheduled_end,
        privacy=data.privacy,
        made_for_kids=data.made_for_kids,
        latency=data.latency,
        enable_dvr=data.enable_dvr,
        auto_start=data.yt_auto_start,
        auto_stop=data.yt_auto_stop,
    )
    store.log(None, "info", tr("Transmissão criada: {title} ({id})", title=data.title, id=b["id"]))
    warnings = []

    if data.create_stream or data.stream_id:
        try:
            _bind_stream(b["id"], data.title, data.stream_id, data.create_stream)
        except HttpError as e:
            warnings.append(tr("Transmissão criada, mas falhou ao criar/vincular a chave: {error}", error=api_error(e)[1]))
    warnings += _update_playlists(b["id"], data.playlist_ids, [])

    job = None
    if data.schedule_start:
        job = _schedule(b["id"], data.title, data.scheduled_start, data.scheduled_end,
                        data.schedule_stop, data.wait_minutes)

    return {"broadcast": yt.get_broadcast(b["id"]) or b, "job": job, "warnings": warnings}


@app.patch("/api/broadcasts/{broadcast_id}")
def update_broadcast(broadcast_id: YtId, data: BroadcastUpdate):
    if data.scheduled_start and data.scheduled_end and to_utc(data.scheduled_end) <= to_utc(data.scheduled_start):
        raise UserError(tr("O término deve ser depois do início"))

    b = yt.update_broadcast(
        broadcast_id,
        title=data.title,
        description=data.description,
        scheduled_start=data.scheduled_start,
        scheduled_end=data.scheduled_end,
        clear_end=data.clear_end,
        privacy=data.privacy,
        made_for_kids=data.made_for_kids,
        latency=data.latency,
        enable_dvr=data.enable_dvr,
        auto_start=data.yt_auto_start,
        auto_stop=data.yt_auto_stop,
    )
    title = b["snippet"]["title"]
    store.log(None, "info", tr("Transmissão atualizada: {title}", title=title))
    warnings = []

    if data.create_stream or data.stream_id is not None:
        try:
            _bind_stream(broadcast_id, title, data.stream_id, data.create_stream)
        except HttpError as e:
            warnings.append(tr("Dados salvos, mas falhou ao trocar a chave: {error}", error=api_error(e)[1]))
    warnings += _update_playlists(broadcast_id, data.playlists_add,
                                  [p for p in data.playlists_remove if p not in data.playlists_add])

    start = parse_iso(b["snippet"]["scheduledStartTime"])
    end = parse_iso(b["snippet"]["scheduledEndTime"]) if b["snippet"].get("scheduledEndTime") else None
    if data.schedule_start is True:
        if data.schedule_stop and not end:
            warnings.append(tr("Encerramento automático ignorado: defina o horário de término"))
        _schedule(broadcast_id, title, start, end, data.schedule_stop and bool(end), data.wait_minutes)
    elif data.schedule_start is False:
        _replace_jobs(broadcast_id, tr("Início automático desativado"))
    else:
        # Mantém agendamentos pendentes alinhados ao novo horário.
        for job in store.active_jobs_for(broadcast_id):
            if job["state"] == "pending":
                store.update_job(job["id"], title=title, start_at=to_iso(start),
                                 end_at=to_iso(end) if end else None)

    return {"broadcast": yt.get_broadcast(broadcast_id) or b, "warnings": warnings}


@app.get("/api/broadcasts/{broadcast_id}/playlists")
def broadcast_playlists(broadcast_id: YtId):
    """Em quais playlists do canal a transmissão está (1 unidade de cota por playlist)."""
    return [p["id"] for p in yt.list_playlists() if yt.playlist_items_of(p["id"], broadcast_id)]


@app.post("/api/broadcasts/{broadcast_id}/thumbnail")
async def upload_thumbnail(broadcast_id: YtId, file: UploadFile = File(...)):
    raw = await _read_limited(file, MAX_THUMB_UPLOAD, tr("Imagem"))
    data, mimetype = await asyncio.to_thread(prepare_thumbnail, raw)
    try:
        res = await asyncio.to_thread(yt.set_thumbnail, broadcast_id, data, mimetype)
    except HttpError as e:
        _, msg = api_error(e)
        if e.resp.status == 403:
            msg = tr("O YouTube recusou a miniatura. Confira se o canal conectado tem miniaturas "
                     "personalizadas liberadas (youtube.com/verify). YouTube: {error}", error=msg)
        raise HTTPException(502, msg) from e
    store.log(None, "info", tr("Miniatura enviada para {id}", id=broadcast_id))
    return {"ok": True, "items": res.get("items", [])}


@app.delete("/api/broadcasts/{broadcast_id}", status_code=204)
def delete_broadcast(broadcast_id: YtId):
    yt.delete_broadcast(broadcast_id)
    _replace_jobs(broadcast_id, tr("Transmissão excluída"))
    store.log(None, "info", tr("Transmissão excluída: {id}", id=broadcast_id))


@app.post("/api/broadcasts/{broadcast_id}/end")
def end_broadcast(broadcast_id: YtId):
    """Encerra a transmissão (live -> complete). O início é feito pelo agendador (start-now)."""
    b = yt.transition(broadcast_id, "complete")
    store.log(None, "info", tr("Transmissão encerrada manualmente: {id}", id=broadcast_id))
    for job in store.active_jobs_for(broadcast_id):
        store.update_job(job["id"], state="done", message=tr("Encerrada manualmente"))
    return {"id": b.get("id"), "status": b.get("status")}


@app.post("/api/broadcasts/{broadcast_id}/start-now")
def start_now(broadcast_id: YtId, wait_minutes: Annotated[int, Query(ge=1, le=240)] = 10):
    """Cria um agendamento imediato: o agendador espera o sinal do encoder e coloca no ar."""
    b = yt.get_broadcast(broadcast_id)
    if b is None:
        raise HTTPException(404, tr("Transmissão não encontrada"))
    _replace_jobs(broadcast_id, tr("Substituído por 'Iniciar agora'"))
    job = store.add_job(broadcast_id, b["snippet"]["title"], utcnow(), None, False, wait_minutes)
    store.log(job["id"], "info", f"[{job['title']}] " + tr("Início imediato solicitado"))
    scheduler.wake()
    return job


# ---------------------------------------------------------------- playlists
@app.get("/api/playlists")
def list_playlists():
    return [{"id": p["id"], "title": p["snippet"]["title"], "privacy": p.get("status", {}).get("privacyStatus")}
            for p in yt.list_playlists()]


# ------------------------------------------------------------------ streams
@app.get("/api/streams")
def list_streams():
    return [_strip_stream_key(s) for s in yt.list_streams()]


@app.get("/api/streams/{stream_id}/key")
def stream_key(stream_id: YtId):
    """Entrega a chave secreta de UMA chave, só quando o usuário pede (mostrar/copiar)."""
    key = yt.get_stream_key(stream_id)
    if key is None:
        raise HTTPException(404, tr("Chave não encontrada"))
    return {"key": key}


@app.post("/api/streams", status_code=201)
def create_stream(data: StreamIn):
    s = yt.create_stream(data.title, data.ingestion_type)
    store.log(None, "info", tr("Chave de transmissão criada: {name}", name=data.title))
    return _strip_stream_key(s)


@app.delete("/api/streams/{stream_id}", status_code=204)
def delete_stream(stream_id: YtId):
    yt.delete_stream(stream_id)
    store.log(None, "info", tr("Chave de transmissão excluída: {id}", id=stream_id))


# --------------------------------------------------------------------- jobs
@app.get("/api/jobs")
def list_jobs():
    return store.list_jobs()


@app.post("/api/jobs", status_code=201)
def create_job(data: JobIn):
    b = yt.get_broadcast(data.broadcast_id)
    if b is None:
        raise HTTPException(404, tr("Transmissão não encontrada"))
    start = data.start_at or parse_iso(b["snippet"]["scheduledStartTime"])
    end = data.end_at or (
        parse_iso(b["snippet"]["scheduledEndTime"]) if b["snippet"].get("scheduledEndTime") else None
    )
    if end and to_utc(end) <= to_utc(start):
        raise UserError(tr("O término deve ser depois do início"))
    if data.auto_stop and not end:
        raise UserError(tr("Encerramento automático exige horário de término"))
    return _schedule(data.broadcast_id, b["snippet"]["title"], start, end, data.auto_stop, data.wait_minutes)


@app.delete("/api/jobs/{job_id}")
def cancel_job(job_id: Annotated[int, Path(ge=1, le=2**31)]):
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(404, tr("Agendamento não encontrado"))
    if job["state"] in ("pending", "starting", "live"):
        store.update_job(job_id, state="cancelled", message=tr("Cancelado pelo usuário"))
        store.log(job_id, "info", f"[{job['title']}] " + tr("Agendamento cancelado"))
    return store.get_job(job_id)


# ----------------------------------------------------------------- routines
ROUTINE_PAUSED = "Rotina pausada"  # chave do i18n; marca os agendamentos cancelados pela pausa
RoutineId = Annotated[int, Path(ge=1, le=2**31)]
ThumbSlot = Annotated[str, Path(pattern=r"^(all|[0-6])$")]  # geral ou dia da semana (segunda = 0)


def _occurrences_view(r: dict, count: int) -> list[dict]:
    now = utcnow()
    return [{"start_at": to_iso(s), "end_at": to_iso(e) if e else None,
             "title": render_title(r["title_template"], s, e, r["next_number"] + i) or r.get("name", "")}
            for i, (s, e) in enumerate(next_occurrences(r, now, count))]


def _routine_view(r: dict, runs: list[dict] | None = None, thumbs: list[str] | None = None) -> dict:
    if thumbs is None:
        thumbs = store.routine_thumb_slots().get(r["id"], [])
    return {**r, "next": _occurrences_view(r, 3), "runs": runs or [], "thumbnails": thumbs}


def _get_routine(routine_id: int) -> dict:
    r = store.get_routine(routine_id)
    if r is None:
        raise HTTPException(404, tr("Rotina não encontrada"))
    return r


def _check_stream(stream_id: str) -> None:
    if yt.get_stream_status(stream_id) == "unknown":
        raise UserError(tr("Chave de transmissão não encontrada no YouTube"))


def _pause_routine_jobs(routine_id: int) -> int:
    return store.cancel_pending_jobs(store.routine_job_ids(routine_id), tr(ROUTINE_PAUSED))


@app.get("/api/routines")
def list_routines():
    runs, thumbs = store.recent_runs(), store.routine_thumb_slots()
    return [_routine_view(r, runs.get(r["id"]), thumbs.get(r["id"], [])) for r in store.list_routines()]


@app.post("/api/routines/preview")
def preview_routine(data: RoutinePreviewIn):
    """Próximas ocorrências e títulos gerados, para conferir o modelo antes de salvar."""
    fake = {"weekdays": data.weekdays, "start_time": data.start_time, "end_time": data.end_time,
            "title_template": data.title_template or "-", "next_number": data.next_number, "name": ""}
    return {"duration_minutes": duration_minutes(data.start_time, data.end_time),
            "next": _occurrences_view(fake, data.count)}


@app.post("/api/routines", status_code=201)
def create_routine(data: RoutineIn):
    if store.count_routines() >= MAX_ROUTINES:
        raise UserError(tr("Limite de {n} rotinas atingido", n=MAX_ROUTINES))
    _check_stream(data.stream_id)
    r = store.add_routine(**data.model_dump())
    store.log(None, "info", tr('Rotina criada: "{name}"', name=r["name"]))
    scheduler.routine_changed(r["id"])
    return _routine_view(r)


@app.put("/api/routines/{routine_id}")
def update_routine(routine_id: RoutineId, data: RoutineUpdate):
    old = _get_routine(routine_id)
    if data.stream_id != old["stream_id"]:
        _check_stream(data.stream_id)
    fields = data.model_dump(exclude={"apply_existing", "thumbs_changed"})
    with scheduler.routine_lock:
        store.update_routine(routine_id, **fields, last_error=None)
        new = store.get_routine(routine_id)
        plan = _plan_existing(new) if data.apply_existing else []
    if old["enabled"] and not data.enabled:
        _pause_routine_jobs(routine_id)
    store.log(None, "info", tr('Rotina atualizada: "{name}"', name=data.name))
    applied = None
    try:
        if data.apply_existing:
            applied = _apply_existing(old, new, plan, data.thumbs_changed)
    finally:
        scheduler.routine_changed(routine_id)
    return {**_routine_view(store.get_routine(routine_id)), "applied": applied}


APPLY_MARGIN = timedelta(minutes=2)  # transmissões prestes a começar não são mexidas


def _plan_existing(r: dict) -> list[dict]:
    """Transmissões futuras já criadas pela rotina e o novo horário de cada uma.
    Roda com scheduler.routine_lock: o registro da ocorrência já muda de horário aqui, então o
    agendador nunca cria uma segunda transmissão para a mesma data."""
    now = utcnow()
    plan = []
    for run in store.future_runs(r["id"], to_iso(now + APPLY_MARGIN)):
        if run["state"] != "created" or not run["broadcast_id"]:
            continue
        job = store.get_job(run["job_id"]) if run["job_id"] else None
        if job and job["state"] in ("starting", "live"):
            continue  # já está entrando no ar
        occ = parse_iso(run["occurrence_at"])
        local_day = occ.astimezone().date()
        item = {"run": run, "job": job, "start": occ, "keep_day": local_day.weekday() not in r["weekdays"]}
        if item["keep_day"]:
            plan.append(item)
            continue
        start, end = occurrence_on(r, local_day)
        if start != occ and (start <= now + APPLY_MARGIN or not store.move_run(run["id"], to_iso(start))):
            # Novo horário já passou ou colide com outra ocorrência: o início fica como estava.
            start, end = occ, (occ + (end - start) if end else None)
        item.update(start=start, end=end)
        plan.append(item)
    return plan


def _apply_existing(old: dict, r: dict, plan: list[dict], thumbs_changed: bool) -> dict:
    """Leva as configurações atuais da rotina às transmissões que ela já criou, sem excluí-las:
    título, descrição, horário, privacidade, latência, DVR, conteúdo para crianças, chave,
    miniatura, playlists e o agendamento do início/encerramento automático."""
    res = {"updated": 0, "kept": 0, "errors": []}
    add = [p for p in r["playlist_ids"] if p not in old["playlist_ids"]]
    remove = [p for p in old["playlist_ids"] if p not in r["playlist_ids"]]
    for item in plan:
        if item["keep_day"]:
            res["kept"] += 1  # dia tirado da rotina: a transmissão fica como está (exclua se quiser)
            continue
        run, job, start, end = item["run"], item["job"], item["start"], item["end"]
        bid = run["broadcast_id"]
        title = render_title(r["title_template"], start, end, run["number"]) or r["name"]
        try:
            yt.update_broadcast(
                bid, title=title, description=render_description(r["description_template"], start, end, run["number"]),
                scheduled_start=start, scheduled_end=end, clear_end=end is None, privacy=r["privacy"],
                made_for_kids=r["made_for_kids"], latency=r["latency"], enable_dvr=r["enable_dvr"],
            )
        except (HttpError, UserError) as e:
            msg = api_error(e)[1] if isinstance(e, HttpError) else str(e)
            res["errors"].append(f"{fmt_local(start)}: {msg}")
            continue
        problems = []
        if r["stream_id"] != old["stream_id"]:
            try:
                yt.bind(bid, r["stream_id"])
            except HttpError as e:
                problems.append(tr("chave: {error}", error=api_error(e)[1]))
        if thumbs_changed:
            thumb = store.routine_thumb_for(r["id"], start.astimezone().weekday())
            if thumb:
                try:
                    yt.set_thumbnail(bid, *thumb)
                except HttpError as e:
                    problems.append(tr("miniatura: {error}", error=api_error(e)[1]))
        problems += _update_playlists(bid, add, remove)
        if job and job["state"] == "pending":
            store.update_job(job["id"], expected_state="pending", title=title, start_at=to_iso(start),
                             end_at=to_iso(end) if end else None, auto_stop=r["auto_stop"] and bool(end),
                             wait_minutes=r["wait_minutes"])
        res["updated"] += 1
        if problems:
            res["errors"].append(f"{fmt_local(start)}: " + "; ".join(problems))
    if res["updated"] or res["errors"]:
        store.log(None, "warning" if res["errors"] else "info",
                  tr('Rotina "{name}": {n} transmissão(ões) já criada(s) atualizada(s)', name=r["name"], n=res["updated"])
                  + "".join(f" · {e}" for e in res["errors"]))
    return res


def fmt_local(dt: datetime) -> str:
    return dt.astimezone().strftime("%Y-%m-%d %H:%M")


@app.put("/api/routines/{routine_id}/enabled")
def set_routine_enabled(routine_id: RoutineId, data: EnabledIn):
    r = _get_routine(routine_id)
    affected = 0
    if r["enabled"] != data.enabled:
        store.update_routine(routine_id, enabled=data.enabled, last_error=None)
        if data.enabled:
            # Volta a valer o início automático das transmissões futuras já criadas.
            affected = store.reactivate_jobs(store.routine_job_ids(routine_id), i18n.all_translations(ROUTINE_PAUSED))
            store.log(None, "info", tr('Rotina ativada: "{name}"', name=r["name"]))
        else:
            affected = _pause_routine_jobs(routine_id)
            store.log(None, "info", tr('Rotina pausada: "{name}"', name=r["name"]))
        scheduler.routine_changed(routine_id)
    return {**_routine_view(store.get_routine(routine_id)), "affected_jobs": affected}


@app.put("/api/routines/{routine_id}/thumbnails/{slot}")
async def put_routine_thumb(routine_id: RoutineId, slot: ThumbSlot, file: UploadFile = File(...)):
    """Guarda a miniatura da rotina (geral ou de um dia da semana), já regravada em JPEG."""
    r = _get_routine(routine_id)
    raw = await _read_limited(file, MAX_THUMB_UPLOAD, tr("Imagem"))
    data, mimetype = await asyncio.to_thread(prepare_thumbnail, raw)
    store.set_routine_thumb(routine_id, slot, data, mimetype)
    store.touch_routine(routine_id)
    store.log(None, "info", tr('Miniatura salva na rotina "{name}"', name=r["name"]))
    return {"ok": True, "thumbnails": store.routine_thumb_slots().get(routine_id, [])}


@app.get("/api/routines/{routine_id}/thumbnails/{slot}")
def get_routine_thumb(routine_id: RoutineId, slot: ThumbSlot):
    thumb = store.get_routine_thumb(routine_id, slot)
    if thumb is None:
        raise HTTPException(404, tr("Miniatura não encontrada"))
    return Response(content=thumb[0], media_type=thumb[1])


@app.delete("/api/routines/{routine_id}/thumbnails/{slot}")
def delete_routine_thumb(routine_id: RoutineId, slot: ThumbSlot):
    _get_routine(routine_id)
    store.delete_routine_thumb(routine_id, slot)
    store.touch_routine(routine_id)
    return {"ok": True, "thumbnails": store.routine_thumb_slots().get(routine_id, [])}


@app.post("/api/routines/{routine_id}/recreate")
def recreate_routine(routine_id: RoutineId):
    """Libera as datas futuras cujas transmissões não existem mais no YouTube (excluídas no
    YouTube Studio, por exemplo) ou cuja criação falhou: a rotina cria de novo. Transmissões
    que ainda existem não são tocadas, para nunca duplicar."""
    r = _get_routine(routine_id)
    freed = 0
    for run in store.future_runs(routine_id, to_iso(utcnow())):
        if run["broadcast_id"]:
            b = yt.get_broadcast(run["broadcast_id"])
            if b is not None and b["status"]["lifeCycleStatus"] not in ("complete", "revoked"):
                continue  # ainda existe
        if run["job_id"]:
            store.cancel_pending_jobs([run["job_id"]], tr("Transmissão não encontrada no YouTube (foi excluída?)"))
        store.forget_run(run["id"])
        freed += 1
    if freed:
        store.update_routine(routine_id, last_error=None)
        store.log(None, "info", tr('Rotina "{name}": {n} data(s) liberada(s) para criar de novo', name=r["name"], n=freed))
        scheduler.routine_changed(routine_id)
    return {"freed": freed}


@app.delete("/api/routines/{routine_id}")
def delete_routine(routine_id: RoutineId):
    r = _get_routine(routine_id)
    cancelled = store.cancel_pending_jobs(store.routine_job_ids(routine_id), tr("Rotina excluída"))
    store.delete_routine(routine_id)
    store.log(None, "info", tr('Rotina excluída: "{name}"', name=r["name"]))
    return {"ok": True, "cancelled_jobs": cancelled}


# --------------------------------------------------------------- time/log
@app.get("/api/time")
def time_status():
    st = clock.status()
    st.pop("error", None)  # detalhes técnicos de rede ficam só no log
    return st


@app.post("/api/time/sync")
def time_sync():
    clock.sync()
    _log_clock()
    return time_status()


@app.get("/api/events")
def list_events(limit: Annotated[int, Query(ge=1, le=1000)] = 200):
    return store.list_events(limit)
