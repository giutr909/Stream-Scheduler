"""App desktop: janela nativa (WebView2) + ícone na bandeja + servidor local.

Sem .NET Framework 4.6.2+ ou WebView2 (Windows 8.1 / Server 2012 sem os componentes) o app avisa o
que falta, em vez de abrir uma janela quebrada (o pywebview cairia no Internet Explorer).

Fechar a janela só a esconde: o agendador continua rodando na bandeja.
Para sair de verdade use "Sair" no menu do ícone da bandeja.
"""

import ctypes
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from logging.handlers import RotatingFileHandler

from . import config
from .i18n import tr

log = logging.getLogger(__name__)

_mutex_handle = None  # mantém o mutex (Windows) ou arquivo travado (Linux) vivo enquanto o processo existir


def _setup_logging() -> None:
    if sys.stdout is None:  # executável sem console
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not config.PACKAGED:
        root.addHandler(logging.StreamHandler())
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    from .security import restrict_file_to_owner, restrict_to_owner

    restrict_to_owner(config.DATA_DIR)  # antes de gravar log, token, banco ou instance.json
    handler = RotatingFileHandler(config.LOG_PATH, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    restrict_file_to_owner(config.LOG_PATH)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    # Bibliotecas do Google registram cada URL chamada em INFO: só avisos e erros vão para o log.
    for noisy in ("googleapiclient", "google_auth_oauthlib", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def _acquire_single_instance() -> bool:
    global _mutex_handle
    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        _mutex_handle = kernel32.CreateMutexW(None, False, "Local\\StreamSchedulerSingleInstance")
        return kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS
    import fcntl

    config.LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    fh = open(config.LOCK_PATH, "a+", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return False
    _mutex_handle = fh
    return True


def _show_existing_instance() -> None:
    try:
        info = json.loads(config.INSTANCE_PATH.read_text(encoding="utf-8"))
        req = urllib.request.Request(f"http://127.0.0.1:{int(info['port'])}/api/app/show", method="POST",
                                     headers={"X-Stream-Scheduler-Token": info["token"]})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        opener.open(req, timeout=3).close()
    except Exception:  # noqa: BLE001
        pass


def _pick_port(preferred: int) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError(tr("Nenhuma porta local disponível"))


def _start_server(port: int):
    import uvicorn

    from . import web

    server = uvicorn.Server(
        uvicorn.Config(web.app, host="127.0.0.1", port=port, log_config=None, log_level="warning", workers=1,
                       server_header=False, date_header=False)
    )
    thread = threading.Thread(target=server.run, name="http-server", daemon=True)
    thread.start()
    deadline = time.monotonic() + 30
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            raise RuntimeError(tr("O servidor interno não iniciou (veja o log)"))
        time.sleep(0.05)
    return server, thread


def _error_box(message: str) -> None:
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(None, message, config.APP_NAME, 0x10)
        return
    if sys.platform.startswith("linux"):
        if shutil.which("zenity"):
            subprocess.run(["zenity", "--error", "--title", config.APP_NAME, "--text", message], check=False)
            return
        if shutil.which("kdialog"):
            subprocess.run(["kdialog", "--error", message, "--title", config.APP_NAME], check=False)
            return
    print(message, file=sys.stderr)


PREFERRED_SIZE = (1320, 860)
MIN_SIZE = (880, 560)


def _window_geometry(webview) -> tuple[int, int, tuple[int, int]]:
    """Tamanho inicial e mínimo da janela, em pixels lógicos, limitados à área útil da tela principal.

    Em notebooks com escala de 125–150 % a área útil pode ser menor que 1100×650: sem esse limite
    a janela nasceria maior que a tela e o tamanho mínimo impediria de ajustá-la.
    """
    width, height = PREFERRED_SIZE
    try:
        screen = list(webview.screens)[0]
        # WorkingArea (sem a barra de tarefas). Antes de webview.start() o processo ainda não é
        # DPI-aware, então ela vem nas mesmas unidades lógicas de screen.width.
        area = getattr(screen, "frame", None)
        if area is not None and hasattr(area, "Width"):
            avail_w, avail_h = int(area.Width), int(area.Height)
        else:
            avail_w, avail_h = screen.width, screen.height - 48
        width = max(640, min(width, int(avail_w * 0.94)))
        height = max(480, min(height, int(avail_h * 0.94)))
    except Exception:  # noqa: BLE001
        log.debug("Não foi possível ler o tamanho da tela", exc_info=True)
    return width, height, (min(MIN_SIZE[0], width), min(MIN_SIZE[1], height))


def main(start_minimized: bool = False) -> None:
    try:
        _setup_logging()
    except Exception as e:  # noqa: BLE001
        _error_box(tr("Não foi possível iniciar o {app}:\n{error}\n\nLog: {log}", app=config.APP_NAME, error=e,
                      log=config.LOG_PATH))
        return

    if not _acquire_single_instance():
        _show_existing_instance()
        return

    try:
        port = _pick_port(config.DEFAULT_PORT)
        server, server_thread = _start_server(port)
    except Exception as e:  # noqa: BLE001
        log.exception("Falha ao iniciar")
        _error_box(tr("Não foi possível iniciar o {app}:\n{error}\n\nLog: {log}", app=config.APP_NAME, error=e,
                      log=config.LOG_PATH))
        return

    from .security import API_TOKEN, write_private_text

    # instance.json fica na pasta de dados, restrita ao usuário em _setup_logging: só ele lê o token.
    write_private_text(config.INSTANCE_PATH, json.dumps({"port": port, "pid": os.getpid(), "token": API_TOKEN}))
    log.info("Servidor em http://127.0.0.1:%s/", port)
    # O token vai no fragmento (#): fica só na janela, nunca é enviado em requisições nem registrado.
    url = f"http://127.0.0.1:{port}/#k={API_TOKEN}"

    from . import web

    state = {"quitting": False, "notified": False, "tray_active": False, "failed": None}
    window = None
    icon = None

    problem = _native_window_problem()
    if problem:
        log.error("Janela do app indisponível: %s", problem)
        _shutdown(None, server, server_thread)
        _error_box(_window_error_message(problem))
        return

    def show_window(*_):
        if window is not None:
            window.show()
            window.restore()

    def quit_app(*_):
        state["quitting"] = True
        if icon is not None:
            try:
                icon.stop()
            except Exception:  # noqa: BLE001
                pass
        if window is not None:
            try:
                window.destroy()
            except Exception:  # noqa: BLE001
                pass

    web.show_window_callback = show_window
    icon = _start_tray(show_window, quit_app)
    state["tray_active"] = icon is not None

    import webview

    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    width, height, min_size = _window_geometry(webview)
    window = webview.create_window(
        f"{config.APP_NAME} {config.APP_VERSION}", url,
        width=width, height=height, min_size=min_size,
        hidden=start_minimized and state["tray_active"], background_color="#0e1014",
    )

    def on_closing():
        if state["quitting"] or state["failed"] or not state["tray_active"]:
            return True
        window.hide()
        if not state["notified"]:
            state["notified"] = True
            _notify(icon, tr("O agendador continua rodando aqui na bandeja. "
                             "Para fechar de vez, clique com o botão direito em Sair."))
        return False

    def on_webview2_failure(reason: str):
        if state["failed"] or state["quitting"]:
            return
        state["failed"] = reason
        try:
            window.destroy()
        except Exception:  # noqa: BLE001
            log.debug("Falha ao fechar a janela", exc_info=True)

    window.events.closing += on_closing

    # O pywebview só registra no log a falha de inicialização do WebView2 (a janela ficaria em branco).
    watcher = _WebView2FailureWatcher(on_webview2_failure)
    pywebview_log = logging.getLogger("pywebview")
    pywebview_log.addHandler(watcher)
    start_kwargs: dict = {"private_mode": False, "storage_path": str(config.DATA_DIR / "webview")}
    if sys.platform != "win32":
        start_kwargs["icon"] = str(config.ICON_PATH)
    try:
        webview.start(**start_kwargs)
    except Exception as e:  # noqa: BLE001
        log.exception("A janela do app falhou")
        state["failed"] = state["failed"] or str(e)
    finally:
        pywebview_log.removeHandler(watcher)

    # Janela destruída ou "Sair" na bandeja: encerra o servidor e o agendador.
    _shutdown(icon, server, server_thread)
    if state["failed"]:
        _error_box(_window_error_message(state["failed"]))


def _shutdown(icon, server, server_thread) -> None:
    if icon is not None:
        try:
            icon.stop()
        except Exception:  # noqa: BLE001
            pass
    server.should_exit = True
    server_thread.join(timeout=10)
    try:
        config.INSTANCE_PATH.unlink()
    except OSError:
        pass


def _window_error_message(reason: str) -> str:
    if sys.platform != "win32":
        return tr("Não foi possível iniciar o {app}:\n{error}\n\nLog: {log}", app=config.APP_NAME, error=reason,
                  log=config.LOG_PATH)
    return tr("A janela do {app} não pôde ser aberta:\n{reason}\n\n"
              "Instale o .NET Framework 4.8 e o Microsoft Edge WebView2 Runtime (o instalador do app "
              "faz isso automaticamente) e abra o app de novo.\n\nLog: {log}",
              app=config.APP_NAME, reason=reason, log=config.LOG_PATH)


def _native_window_problem() -> str | None:
    """Motivo para a janela do app não poder abrir, ou None se ela deve funcionar.

    No Windows o pywebview precisa do .NET Framework 4.6.2+ e do WebView2; sem eles ele cairia no
    MSHTML (Internet Explorer), que não roda a interface. Nesse caso o app avisa o que falta.
    """
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full") as k:
            release = int(winreg.QueryValueEx(k, "Release")[0])
    except (OSError, ValueError):
        return tr(".NET Framework 4.6.2 ou mais novo não encontrado")
    if release < 394802:  # .NET Framework 4.6.2 (mesmo limite do pywebview)
        return tr(".NET Framework 4.6.2 ou mais novo não encontrado")
    version = _webview2_version()
    if version is None:
        return tr("Microsoft Edge WebView2 Runtime não encontrado")
    if version[0] < 110:
        # Windows 8.1 / Server 2012 R2 param no WebView2 109 (sem correções de segurança desde 2023).
        log.warning("WebView2 %s: versão congelada deste Windows; a interface só carrega conteúdo local",
                    ".".join(map(str, version)))
    return None


_WEBVIEW2_CLIENTS = (
    "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",  # Runtime
    "{2CD8A007-E189-409D-A2C8-9AF4EF3C72AA}",  # Beta
    "{0D50BFEC-CD6A-4F9A-964C-C7416E3ACB10}",  # Dev
    "{65C35B14-6C1D-4122-AC46-7148CC9D6497}",  # Canary
)


def _webview2_version() -> tuple[int, ...] | None:
    """Maior versão instalada do WebView2 (>= 86, a mínima do pywebview), ou None."""
    import platform
    import winreg

    hklm_path = "Microsoft" if platform.machine().lower() == "x86" else "WOW6432Node\\Microsoft"
    best: tuple[int, ...] | None = None
    for guid in _WEBVIEW2_CLIENTS:
        for root, base in ((winreg.HKEY_CURRENT_USER, "Microsoft"), (winreg.HKEY_LOCAL_MACHINE, hklm_path)):
            try:
                with winreg.OpenKey(root, f"SOFTWARE\\{base}\\EdgeUpdate\\Clients\\{guid}") as k:
                    pv = str(winreg.QueryValueEx(k, "pv")[0])
                version = tuple(int(x) for x in pv.split("."))
            except (OSError, ValueError):
                continue
            if version and version[0] >= 86 and (best is None or version > best):
                best = version
    return best


class _WebView2FailureWatcher(logging.Handler):
    """Detecta a falha de inicialização do WebView2, que o pywebview só registra no log (janela em branco)."""

    def __init__(self, on_failure):
        super().__init__(logging.ERROR)
        self.on_failure = on_failure

    def emit(self, record: logging.LogRecord) -> None:
        if "WebView2 initialization failed" in record.getMessage():
            threading.Thread(target=self.on_failure, args=("falha ao iniciar o WebView2",), daemon=True).start()


def _notify(icon, message: str) -> None:
    if icon is None:
        return
    try:
        icon.notify(message, config.APP_NAME)
    except Exception:  # noqa: BLE001
        pass


def _start_tray(show_window, quit_app):
    """Ícone na bandeja (Abrir / Sair). Devolve o ícone ou None se a bandeja não estiver disponível."""
    try:
        import pystray
        from PIL import Image

        icon = pystray.Icon(
            "StreamScheduler",
            Image.open(config.ICON_PATH),
            config.APP_NAME,
            menu=pystray.Menu(
                # Textos avaliados ao abrir o menu: acompanham a troca de idioma sem reiniciar.
                pystray.MenuItem(lambda _item: tr("Abrir"), show_window, default=True),
                pystray.MenuItem(lambda _item: tr("Sair (para o agendador)"), quit_app),
            ),
        )
        if sys.platform.startswith("linux"):
            # No Linux (GTK/AppIndicator), run_detached compartilha o mainloop GTK do pywebview.
            try:
                icon.run_detached()
            except NotImplementedError:
                threading.Thread(target=icon.run, name="tray", daemon=True).start()
        else:
            threading.Thread(target=icon.run, name="tray", daemon=True).start()
        return icon
    except Exception:  # noqa: BLE001
        log.warning("Ícone na bandeja indisponível; fechar a janela encerrará o app", exc_info=True)
        return None
