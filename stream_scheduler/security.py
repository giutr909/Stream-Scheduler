"""Proteções do servidor local e criptografia de dados sensíveis.

- Token secreto por execução: toda chamada a /api/ precisa do cabeçalho
  X-Stream-Scheduler-Token. Impede que sites abertos no navegador (CSRF) ou
  outros usuários do computador acionem a API local.
- Validação do Host: bloqueia DNS rebinding (um domínio externo apontando
  para 127.0.0.1 não consegue ler as respostas).
- Limite de tamanho do corpo das requisições.
- Cabeçalhos de segurança (CSP, nosniff, anti-frame, no-referrer).
- DPAPI do Windows para cifrar o token OAuth no disco.
"""

import ctypes
import hmac
import logging
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)

# Token fixo via variável de ambiente só existe para testes, nunca no executável instalado.
_ENV_TOKEN = None if (getattr(sys, "frozen", False) or os.environ.get("STREAM_SCHEDULER_PACKAGED") == "1") else os.environ.get("STREAM_SCHEDULER_API_TOKEN")
API_TOKEN = _ENV_TOKEN if _ENV_TOKEN and len(_ENV_TOKEN) >= 3 else secrets.token_urlsafe(32)
_API_TOKEN_BYTES = API_TOKEN.encode("ascii")
TOKEN_HEADER = b"x-stream-scheduler-token"
MAX_BODY_BYTES = 30 * 1024 * 1024
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
_HOST_RE = re.compile(r"^(\[::1\]|127\.0\.0\.1|localhost)(?::(\d{1,5}))?$")
_EXCHANGE_PATH = "/api/session/exchange"

_bootstrap_lock = threading.Lock()
_bootstrap_code: str | None = None
_bootstrap_expires: float = 0.0


def issue_bootstrap_code(ttl_seconds: float = 120.0) -> str:
    """Gera um código descartável de uso único para trocar pelo API_TOKEN no modo `serve`."""
    global _bootstrap_code, _bootstrap_expires
    code = secrets.token_urlsafe(24)
    with _bootstrap_lock:
        _bootstrap_code = code
        _bootstrap_expires = time.monotonic() + ttl_seconds
    return code


def consume_bootstrap_code(code: str) -> str | None:
    """Troca o código descartável pelo API_TOKEN (uma única vez e dentro do prazo)."""
    global _bootstrap_code, _bootstrap_expires
    with _bootstrap_lock:
        expected = _bootstrap_code
        if not expected or time.monotonic() > _bootstrap_expires:
            _bootstrap_code = None
            return None
        if not hmac.compare_digest(code, expected):
            return None
        _bootstrap_code = None
        return API_TOKEN

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob: https://i.ytimg.com https://*.ggpht.com https://*.googleusercontent.com; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'"
)
SECURITY_HEADERS = [
    (b"content-security-policy", CSP.encode()),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=(), payment=()"),
]


class _BodyTooLarge(Exception):
    pass


def _hostname(host: str) -> str:
    m = _HOST_RE.match(host.strip())
    if not m:
        return ""
    port = m.group(2)
    if port is not None and not (1 <= int(port) <= 65535):
        return ""
    return m.group(1)


class SecurityMiddleware:
    """Middleware ASGI: Host, token, tamanho do corpo e cabeçalhos de segurança."""

    def __init__(self, app, max_body: int = MAX_BODY_BYTES):
        self.app = app
        self.max_body = max_body

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers: dict[bytes, bytes] = {}
        for k, v in scope.get("headers", []):
            lk = k.lower()
            if lk in (b"host", b"content-length") and lk in headers:
                return await _reject(send, 400, "Cabeçalho duplicado")
            headers[lk] = v
        path = scope.get("path", "")

        if _hostname(headers.get(b"host", b"").decode("latin-1").lower()) not in ALLOWED_HOSTS:
            return await _reject(send, 403, "Host não permitido")

        if path.startswith("/api/") and not (path == _EXCHANGE_PATH and scope.get("method") == "POST"):
            if not hmac.compare_digest(headers.get(TOKEN_HEADER, b""), _API_TOKEN_BYTES):
                return await _reject(send, 401, "Acesso não autorizado")

        length = headers.get(b"content-length")
        if length is not None:
            try:
                if int(length) > self.max_body:
                    return await _reject(send, 413, "Requisição grande demais")
            except ValueError:
                return await _reject(send, 400, "Content-Length inválido")

        received = 0
        started = False

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body:
                    raise _BodyTooLarge
            return message

        async def secured_send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                extra = list(SECURITY_HEADERS)
                if path.startswith("/api/"):
                    extra.append((b"cache-control", b"no-store"))
                message = {**message, "headers": list(message.get("headers", [])) + extra}
            await send(message)

        try:
            await self.app(scope, limited_receive, secured_send)
        except _BodyTooLarge:
            if not started:
                await _reject(send, 413, "Requisição grande demais")


async def _reject(send, status: int, detail: str) -> None:
    body = ('{"detail":"%s"}' % detail).encode("utf-8")
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [(b"content-type", b"application/json; charset=utf-8"),
                    (b"content-length", str(len(body)).encode())] + SECURITY_HEADERS,
    })
    await send({"type": "http.response.body", "body": body})


# ------------------------------------------------------------------ DPAPI
_MAGIC = b"SSDPAPI1"


if sys.platform == "win32":
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_Blob), wintypes.LPCWSTR, ctypes.POINTER(_Blob), ctypes.c_void_p,
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    _crypt32.CryptProtectData.restype = wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.POINTER(_Blob), ctypes.c_void_p,
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    _crypt32.CryptUnprotectData.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p
    _UI_FORBIDDEN = 0x1
    _ENTROPY = b"StreamScheduler/token/v1"  # segredo próprio do app: outro programa do usuário não abre só com a DPAPI

    def _blob(data: bytes):
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    def _call(fn, data: bytes, descr, entropy: bytes | None) -> bytes:
        blob_in, _keep_in = _blob(data)
        ent, _keep_ent = _blob(entropy) if entropy else (None, None)
        blob_out = _Blob()
        if not fn(ctypes.byref(blob_in), descr, ctypes.byref(ent) if ent else None, None, None,
                  _UI_FORBIDDEN, ctypes.byref(blob_out)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            _kernel32.LocalFree(blob_out.pbData)

    def protect(data: bytes) -> bytes:
        """Cifra com a chave do usuário do Windows (só ele, neste PC, consegue abrir)."""
        return _MAGIC + _call(_crypt32.CryptProtectData, data, "Stream Scheduler", _ENTROPY)

    def unprotect(data: bytes) -> bytes:
        """Decifra. Arquivo sem a assinatura de cifra é recusado (não aceita token em texto puro)."""
        if not data.startswith(_MAGIC):
            raise ValueError("arquivo de token sem cifra: recusado")
        try:
            return _call(_crypt32.CryptUnprotectData, data[len(_MAGIC):], None, _ENTROPY)
        except OSError:
            # Arquivos gravados pela versão 1.1.0 (sem entropia); são regravados no próximo salvamento.
            return _call(_crypt32.CryptUnprotectData, data[len(_MAGIC):], None, None)

else:  # fora do Windows: sem DPAPI (dependemos das permissões da pasta)
    def protect(data: bytes) -> bytes:
        return data

    def unprotect(data: bytes) -> bytes:
        return data


# --------------------------------------------------------- pasta de dados
def restrict_file_to_owner(path: Path) -> None:
    """Restringe um arquivo sensível (token, instance.json, credenciais) ao usuário atual no POSIX."""
    if sys.platform != "win32":
        try:
            os.chmod(path, 0o600)
        except OSError as e:
            log.warning("Não foi possível restringir as permissões de %s: %s", path, e)


def write_private_bytes(path: Path, data: bytes) -> None:
    """Grava um arquivo sensível já com permissão 0600 no POSIX (sem janela com umask padrão)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform != "win32":
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            f = os.fdopen(fd, "wb")
        except Exception:
            os.close(fd)
            raise
        with f:
            f.write(data)
        restrict_file_to_owner(path)
    else:
        path.write_bytes(data)


def write_private_text(path: Path, text: str) -> None:
    write_private_bytes(path, text.encode("utf-8"))


def restrict_to_owner(path: Path) -> None:
    """Deixa a pasta (e o que for criado nela) acessível só ao usuário atual, SYSTEM e administradores.

    Necessário quando a pasta de dados não fica em %LOCALAPPDATA% (rodando pelo código-fonte
    ou com STREAM_SCHEDULER_DATA): senão ela herda as permissões do disco, que em discos
    secundários costumam liberar leitura e escrita para todos os usuários do PC.
    """
    if sys.platform != "win32":
        os.chmod(path, 0o700)
        return
    local = os.environ.get("LOCALAPPDATA")
    if local and Path(path).resolve().is_relative_to(Path(local).resolve()):
        return  # %LOCALAPPDATA% já é exclusiva do usuário
    flags = subprocess.CREATE_NO_WINDOW
    sys32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    whoami = str(sys32 / "whoami.exe")
    icacls = str(sys32 / "icacls.exe")
    try:
        out = subprocess.run([whoami, "/user", "/fo", "csv", "/nh"], capture_output=True, text=True,
                             check=True, creationflags=flags, timeout=15).stdout
        sid = out.strip().split(",")[-1].strip('"')
        if not sid.startswith("S-1-"):
            raise ValueError(f"SID inesperado: {sid!r}")
        subprocess.run(
            [icacls, str(path), "/inheritance:r",
             "/grant:r", f"*{sid}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F",
             "/T", "/C", "/Q"],
            capture_output=True, check=True, creationflags=flags, timeout=60)
    except Exception as e:  # noqa: BLE001
        log.error("Não foi possível restringir as permissões de %s: %s", path, e)
        raise RuntimeError(
            f"Não foi possível restringir as permissões da pasta de dados ({path}). "
            "Use uma pasta em disco NTFS pertencente ao seu usuário."
        ) from e
