import os
import sys
from pathlib import Path

APP_NAME = "Stream Scheduler"
APP_VERSION = "1.3.0"

FROZEN = getattr(sys, "frozen", False)  # True quando empacotado pelo PyInstaller
PACKAGED = FROZEN or os.environ.get("STREAM_SCHEDULER_PACKAGED") == "1"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if "STREAM_SCHEDULER_DATA" in os.environ:
    DATA_DIR = Path(os.environ["STREAM_SCHEDULER_DATA"])
elif PACKAGED:
    if sys.platform == "win32":
        # Instalado em Program Files não dá para gravar ao lado do .exe.
        DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "StreamScheduler"
    else:
        # Padrão XDG Base Directory no Linux (~/.local/share/stream-scheduler).
        _xdg_data = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        DATA_DIR = Path(_xdg_data) / "stream-scheduler"
else:
    DATA_DIR = PROJECT_ROOT / "data"

CLIENT_SECRET_PATH = DATA_DIR / "client_secret.json"
TOKEN_PATH = DATA_DIR / "token.bin"  # token OAuth cifrado com DPAPI (Windows) ou protegido por permissão 0600 (Linux)
LEGACY_TOKEN_PATH = DATA_DIR / "token.json"  # versões antigas (texto puro): migrado e apagado
DB_PATH = DATA_DIR / "scheduler.db"
LOG_PATH = DATA_DIR / "stream-scheduler.log"
INSTANCE_PATH = DATA_DIR / "instance.json"
LOCK_PATH = DATA_DIR / "instance.lock"

STATIC_DIR = Path(__file__).resolve().parent / "static"
ICON_PATH = Path(__file__).resolve().parent / "assets" / "icon.png"

DEFAULT_PORT = int(os.environ.get("STREAM_SCHEDULER_PORT", "8765"))

# Intervalo (s) entre verificações do agendador.
TICK_SECONDS = int(os.environ.get("STREAM_SCHEDULER_TICK", "15"))
