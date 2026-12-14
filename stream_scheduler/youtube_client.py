"""Wrapper da YouTube Data API v3 para transmissões ao vivo.

Custos de cota (padrão: 10.000 unidades/dia por projeto):
  list = 1 · insert/update/bind/transition/delete = 50
"""

import io
import json
import os
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload

from .errors import UserError
from .i18n import tr
from .security import protect, unprotect, write_private_bytes
from .timeutil import to_iso

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]

REFRESH_RETRY_SECONDS = 60  # após falha ao renovar o login, espera antes de tentar de novo pela rede
OAUTH_LOGIN_TIMEOUT = 300  # tempo máximo (s) aguardando o retorno do navegador no login OAuth

BROADCAST_PARTS = "id,snippet,status,contentDetails"
STREAM_PARTS = "id,snippet,cdn,status,contentDetails"


class NotAuthenticated(Exception):
    pass


def sanitize_client_config(data) -> dict:
    """Valida um arquivo client_secret do Google e devolve só os campos necessários.

    Os endereços de login/token são SEMPRE os oficiais do Google: um arquivo adulterado
    não consegue desviar o código de autorização nem as credenciais para outro servidor.
    Levanta UserError se o arquivo não for uma credencial de "App para computador".
    """
    if not isinstance(data, dict):
        raise UserError(tr("Não parece um arquivo de credenciais OAuth do Google (client_secret)"))
    if "web" in data and "installed" not in data:
        raise UserError(tr("Credencial do tipo 'Aplicativo da Web'. Crie uma do tipo 'App para computador'."))
    section = data.get("installed")
    if not isinstance(section, dict) or not {"client_id", "client_secret"} <= section.keys():
        raise UserError(tr("Não parece um arquivo de credenciais OAuth do Google (client_secret)"))
    client_id, secret = section["client_id"], section["client_secret"]
    project = section.get("project_id", "")
    if not all(isinstance(v, str) and len(v) <= 512 for v in (client_id, secret, project)):
        raise UserError(tr("Arquivo de credenciais com campos inválidos"))
    if not client_id.endswith(".apps.googleusercontent.com"):
        raise UserError(tr("client_id inválido: o arquivo não é uma credencial do Google"))
    return {"installed": {
        "client_id": client_id,
        "client_secret": secret,
        "project_id": project,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "redirect_uris": ["http://localhost"],
    }}


def _revoke(token: str) -> None:
    """Invalida o token no Google (melhor esforço: sem rede, o token só é apagado localmente)."""
    try:
        req = urllib.request.Request(
            "https://oauth2.googleapis.com/revoke", data=urllib.parse.urlencode({"token": token}).encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
        urllib.request.urlopen(req, timeout=10).close()
    except Exception:  # noqa: BLE001
        pass


def api_error(e: HttpError) -> tuple[str, str]:
    """Extrai (reason, message) de um HttpError da API do Google."""
    try:
        err = json.loads(e.content.decode("utf-8"))["error"]
        errors = err.get("errors") or [{}]
        return errors[0].get("reason", ""), err.get("message", str(e))
    except Exception:
        return "", str(e)


class YouTubeClient:
    def __init__(self, client_secret_path: Path, token_path: Path, legacy_token_path: Path | None = None):
        self.client_secret_path = client_secret_path
        self.token_path = token_path
        self._lock = threading.RLock()
        self._creds: Credentials | None = None
        self._service = None
        self._channel: dict | None = None
        self._refresh_failed_at: float | None = None
        try:
            if token_path.exists():
                info = json.loads(unprotect(token_path.read_bytes()).decode("utf-8"))
                self._creds = Credentials.from_authorized_user_info(info, SCOPES)
            elif legacy_token_path and legacy_token_path.exists():
                # Migra o token em texto puro de versões antigas para o formato cifrado.
                self._creds = Credentials.from_authorized_user_file(str(legacy_token_path), SCOPES)
                self._save()
                legacy_token_path.unlink()
        except Exception:
            self._creds = None

    # ---------------------------------------------------------------- auth
    def has_client_secret(self) -> bool:
        return self.client_secret_path.exists()

    def is_authenticated(self) -> bool:
        with self._lock:
            c = self._creds
            if c is None:
                return False
            if c.valid:
                return True
            if c.refresh_token:
                # Login expirado/revogado: sem esta pausa, cada ciclo do agendador (15 s) e cada
                # consulta da tela tentariam renovar o token pela rede.
                if self._refresh_failed_at and time.monotonic() - self._refresh_failed_at < REFRESH_RETRY_SECONDS:
                    return False
                try:
                    c.refresh(Request())
                    self._save()
                    self._refresh_failed_at = None
                    return True
                except Exception:
                    self._refresh_failed_at = time.monotonic()
                    return False
            return False

    def login(self) -> None:
        """Abre o navegador para o consentimento OAuth (bloqueia até concluir)."""
        try:
            raw = json.loads(self.client_secret_path.read_text(encoding="utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            raise UserError(tr("Arquivo de credenciais do Google ilegível ou inválido")) from e
        # Mesmo um arquivo colocado à mão na pasta passa pela limpeza (endpoints oficiais).
        flow = InstalledAppFlow.from_client_config(sanitize_client_config(raw), SCOPES)
        try:
            creds = flow.run_local_server(
                port=0,
                open_browser=True,
                prompt="consent",
                access_type="offline",
                timeout_seconds=OAUTH_LOGIN_TIMEOUT,
                success_message=tr("Conta conectada ao Stream Scheduler. Pode fechar esta aba."),
            )
        except TimeoutError as e:
            raise UserError(tr("Tempo esgotado aguardando o login no navegador. Tente conectar novamente.")) from e
        with self._lock:
            self._creds = creds
            self._service = None
            self._channel = None
            self._refresh_failed_at = None
            self._save()

    def logout(self, wait: bool = False) -> None:
        with self._lock:
            c = self._creds
            token = c and (c.refresh_token or c.token)
            if token:  # cópias antigas do token (backup, perfil sincronizado) deixam de valer
                t = threading.Thread(target=_revoke, args=(token,), name="oauth-revoke", daemon=True)
                t.start()
                if wait:
                    t.join(timeout=12)
            self._creds = None
            self._service = None
            self._channel = None
            if self.token_path.exists():
                self.token_path.unlink()

    def _save(self) -> None:
        """Grava o token OAuth cifrado (DPAPI no Windows) ou restrito ao dono (0600 no Linux)."""
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.token_path.with_suffix(".tmp")
        write_private_bytes(tmp, protect(self._creds.to_json().encode("utf-8")))
        os.replace(tmp, self.token_path)

    def _exec(self, make_request):
        with self._lock:
            if not self.is_authenticated():
                raise NotAuthenticated(tr("Conta do YouTube não conectada"))
            if self._service is None:
                self._service = build("youtube", "v3", credentials=self._creds, cache_discovery=False)
            return make_request(self._service).execute()

    # ------------------------------------------------------------- channel
    def channel(self) -> dict | None:
        if self._channel is None:
            resp = self._exec(lambda yt: yt.channels().list(part="id,snippet", mine=True))
            items = resp.get("items", [])
            if items:
                ch = items[0]
                self._channel = {
                    "id": ch["id"],
                    "title": ch["snippet"]["title"],
                    "thumbnail": ch["snippet"].get("thumbnails", {}).get("default", {}).get("url"),
                }
        return self._channel

    # ---------------------------------------------------------- broadcasts
    def list_broadcasts(self, status: str = "upcoming", max_pages: int = 4) -> list[dict]:
        """status: all | upcoming | active | completed"""
        items, token = [], None
        for _ in range(max_pages):
            resp = self._exec(
                lambda yt: yt.liveBroadcasts().list(
                    part=BROADCAST_PARTS,
                    broadcastStatus=status,
                    broadcastType="all",
                    maxResults=50,
                    pageToken=token,
                )
            )
            items.extend(resp.get("items", []))
            token = resp.get("nextPageToken")
            if not token:
                break
        return items

    def get_broadcast(self, broadcast_id: str) -> dict | None:
        resp = self._exec(lambda yt: yt.liveBroadcasts().list(part=BROADCAST_PARTS, id=broadcast_id))
        items = resp.get("items", [])
        return items[0] if items else None

    def create_broadcast(
        self,
        title: str,
        scheduled_start: datetime,
        scheduled_end: datetime | None = None,
        description: str = "",
        privacy: str = "private",
        made_for_kids: bool = False,
        latency: str = "normal",
        enable_dvr: bool = True,
        auto_start: bool = False,
        auto_stop: bool = False,
    ) -> dict:
        snippet = {
            "title": title,
            "description": description,
            "scheduledStartTime": to_iso(scheduled_start),
        }
        if scheduled_end:
            snippet["scheduledEndTime"] = to_iso(scheduled_end)
        body = {
            "snippet": snippet,
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": made_for_kids},
            "contentDetails": {
                "enableAutoStart": auto_start,
                "enableAutoStop": auto_stop,
                "enableDvr": enable_dvr,
                "latencyPreference": latency,
                # Sem "monitor stream" a transmissão pode ir direto de ready -> live.
                "monitorStream": {"enableMonitorStream": False, "broadcastStreamDelayMs": 0},
            },
        }
        return self._exec(lambda yt: yt.liveBroadcasts().insert(part="snippet,status,contentDetails", body=body))

    # Campos de contentDetails que o update exige reenviar (senão voltam ao padrão).
    _CONTENT_KEYS = (
        "enableAutoStart", "enableAutoStop", "enableDvr", "enableEmbed", "recordFromStart",
        "latencyPreference", "enableClosedCaptions", "closedCaptionsType", "projection",
    )

    def update_broadcast(
        self,
        broadcast_id: str,
        title: str | None = None,
        description: str | None = None,
        scheduled_start: datetime | None = None,
        scheduled_end: datetime | None = None,
        clear_end: bool = False,
        privacy: str | None = None,
        made_for_kids: bool | None = None,
        latency: str | None = None,
        enable_dvr: bool | None = None,
        auto_start: bool | None = None,
        auto_stop: bool | None = None,
    ) -> dict:
        current = self.get_broadcast(broadcast_id)
        if current is None:
            raise UserError(tr("Transmissão não encontrada"))
        s, st, cd = current["snippet"], current["status"], current.get("contentDetails", {})

        snippet = {
            "title": title if title is not None else s["title"],
            "description": description if description is not None else s.get("description", ""),
            "scheduledStartTime": to_iso(scheduled_start) if scheduled_start else s["scheduledStartTime"],
        }
        end = None if clear_end else (to_iso(scheduled_end) if scheduled_end else s.get("scheduledEndTime"))
        if end:
            snippet["scheduledEndTime"] = end
        status = {"privacyStatus": privacy or st["privacyStatus"]}
        if made_for_kids is not None:
            status["selfDeclaredMadeForKids"] = made_for_kids
        body = {"id": broadcast_id, "snippet": snippet, "status": status}
        parts = ["snippet", "status"]

        changes = {
            "latencyPreference": latency, "enableDvr": enable_dvr,
            "enableAutoStart": auto_start, "enableAutoStop": auto_stop,
        }
        changes = {k: v for k, v in changes.items() if v is not None and cd.get(k) != v}
        if changes:
            content = {k: cd[k] for k in self._CONTENT_KEYS if k in cd}
            content.update(changes)
            mon = cd.get("monitorStream", {})
            content["monitorStream"] = {
                "enableMonitorStream": mon.get("enableMonitorStream", False),
                "broadcastStreamDelayMs": mon.get("broadcastStreamDelayMs", 0),
            }
            body["contentDetails"] = content
            parts.append("contentDetails")

        return self._exec(lambda yt: yt.liveBroadcasts().update(part=",".join(parts), body=body))

    def set_thumbnail(self, video_id: str, data: bytes, mimetype: str) -> dict:
        """Envia a miniatura (foto de capa). O canal precisa estar verificado no YouTube."""
        media = MediaIoBaseUpload(io.BytesIO(data), mimetype=mimetype, resumable=False)
        return self._exec(lambda yt: yt.thumbnails().set(videoId=video_id, media_body=media))

    def delete_broadcast(self, broadcast_id: str) -> None:
        self._exec(lambda yt: yt.liveBroadcasts().delete(id=broadcast_id))

    def bind(self, broadcast_id: str, stream_id: str | None) -> dict:
        """Vincula (ou desvincula, com stream_id=None) uma chave de transmissão."""
        return self._exec(
            lambda yt: yt.liveBroadcasts().bind(id=broadcast_id, part="id,contentDetails", streamId=stream_id)
        )

    def transition(self, broadcast_id: str, status: str) -> dict:
        """status: testing | live | complete"""
        return self._exec(
            lambda yt: yt.liveBroadcasts().transition(broadcastStatus=status, id=broadcast_id, part="id,status")
        )

    # ----------------------------------------------------------- playlists
    def list_playlists(self) -> list[dict]:
        """Playlists do canal conectado (até 200)."""
        items, token = [], None
        for _ in range(4):
            resp = self._exec(
                lambda yt: yt.playlists().list(part="id,snippet,status", mine=True, maxResults=50, pageToken=token)
            )
            items.extend(resp.get("items", []))
            token = resp.get("nextPageToken")
            if not token:
                break
        return items

    def playlist_items_of(self, playlist_id: str, video_id: str) -> list[str]:
        """Ids dos itens da playlist que apontam para o vídeo (vazio = não está nela)."""
        resp = self._exec(
            lambda yt: yt.playlistItems().list(part="id", playlistId=playlist_id, videoId=video_id, maxResults=50)
        )
        return [i["id"] for i in resp.get("items", [])]

    def add_to_playlist(self, playlist_id: str, video_id: str) -> bool:
        """Coloca o vídeo na playlist, se ainda não estiver (o YouTube aceitaria repetido).
        Retorna True se adicionou."""
        if self.playlist_items_of(playlist_id, video_id):
            return False
        body = {"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
        self._exec(lambda yt: yt.playlistItems().insert(part="snippet", body=body))
        return True

    def remove_from_playlist(self, playlist_id: str, video_id: str) -> int:
        removed = 0
        for item_id in self.playlist_items_of(playlist_id, video_id):
            self._exec(lambda yt, i=item_id: yt.playlistItems().delete(id=i))
            removed += 1
        return removed

    # ------------------------------------------------------------- streams
    def list_streams(self) -> list[dict]:
        items, token = [], None
        for _ in range(4):
            resp = self._exec(
                lambda yt: yt.liveStreams().list(part=STREAM_PARTS, mine=True, maxResults=50, pageToken=token)
            )
            items.extend(resp.get("items", []))
            token = resp.get("nextPageToken")
            if not token:
                break
        return items

    def get_stream_key(self, stream_id: str) -> str | None:
        resp = self._exec(lambda yt: yt.liveStreams().list(part="cdn", id=stream_id))
        items = resp.get("items", [])
        return items[0].get("cdn", {}).get("ingestionInfo", {}).get("streamName") if items else None

    def get_stream_status(self, stream_id: str) -> str:
        """active | inactive | ready | created | error | unknown"""
        resp = self._exec(lambda yt: yt.liveStreams().list(part="status", id=stream_id))
        items = resp.get("items", [])
        return items[0]["status"]["streamStatus"] if items else "unknown"

    def create_stream(self, title: str, ingestion_type: str = "rtmp") -> dict:
        body = {
            "snippet": {"title": title},
            "cdn": {"ingestionType": ingestion_type, "resolution": "variable", "frameRate": "variable"},
            "contentDetails": {"isReusable": True},
        }
        return self._exec(lambda yt: yt.liveStreams().insert(part="snippet,cdn,contentDetails,status", body=body))

    def delete_stream(self, stream_id: str) -> None:
        self._exec(lambda yt: yt.liveStreams().delete(id=stream_id))
