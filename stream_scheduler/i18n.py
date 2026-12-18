"""Idiomas do app (português do Brasil, inglês e espanhol).

O texto em português é a própria chave (como no gettext): `tr("Texto {x}", x=1)` devolve a
tradução no idioma atual, já formatada. Texto sem tradução cadastrada sai em português.

Ordem de escolha do idioma:
  1. o escolhido em Configurações (settings.json na pasta de dados);
  2. o escolhido no instalador do Windows (HKCU\\Software\\StreamScheduler\\Language);
  3. o idioma do sistema (português, espanhol; qualquer outro usa inglês).
"""

from __future__ import annotations

import json
import logging
import os
import sys
import threading

from . import config

log = logging.getLogger(__name__)

LANGUAGES = {"pt-BR": "Português (Brasil)", "en": "English", "es": "Español"}
DEFAULT = "en"

_SETTINGS_PATH = config.DATA_DIR / "settings.json"
_lock = threading.Lock()
_current: str | None = None


def normalize(value: str | None) -> str | None:
    """'pt_BR.UTF-8', 'pt', 'ptbr' -> 'pt-BR'; 'en-US' -> 'en'; 'es_AR' -> 'es'; outros -> None."""
    if not value:
        return None
    v = value.strip().lower().replace("_", "-")
    if v.startswith("pt"):
        return "pt-BR"
    if v.startswith("es"):
        return "es"
    if v.startswith("en"):
        return "en"
    return None


def _from_settings() -> str | None:
    try:
        return normalize(json.loads(_SETTINGS_PATH.read_text(encoding="utf-8")).get("language"))
    except (OSError, ValueError, AttributeError):
        return None


def _from_installer() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\StreamScheduler") as k:
            return normalize(winreg.QueryValueEx(k, "Language")[0])
    except OSError:
        return None


def _from_system() -> str | None:
    if sys.platform == "win32":
        try:
            import ctypes

            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return {0x16: "pt-BR", 0x0A: "es", 0x09: "en"}.get(primary)
        except Exception:  # noqa: BLE001
            return None
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        lang = normalize(os.environ.get(var, "").split(":")[0])
        if lang:
            return lang
    return None


def get_language() -> str:
    global _current
    if _current is None:
        with _lock:
            if _current is None:
                _current = _from_settings() or _from_installer() or _from_system() or DEFAULT
    return _current


def set_language(lang: str) -> str:
    """Troca o idioma e grava a escolha em settings.json. Retorna o código normalizado."""
    global _current
    code = normalize(lang)
    if code not in LANGUAGES:
        raise ValueError(f"unsupported language: {lang!r}")
    with _lock:
        try:
            data = json.loads(_SETTINGS_PATH.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except (OSError, ValueError):
            data = {}
        data["language"] = code
        _SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        _SETTINGS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        _current = code
    return code


def tr(text: str, **kwargs) -> str:
    lang = get_language()
    if lang != "pt-BR":
        entry = _CATALOG.get(text)
        if entry:
            text = entry[0] if lang == "en" else entry[1]
    return text.format(**kwargs) if kwargs else text


def all_translations(text: str) -> list[str]:
    """O texto em todos os idiomas (para reconhecer mensagens gravadas antes de trocar o idioma)."""
    return [text, *_CATALOG.get(text, ())]


# ------------------------------------------------------------------ catálogo
# português: (inglês, espanhol)
_CATALOG: dict[str, tuple[str, str]] = {
    # app desktop
    "Nenhuma porta local disponível": ("No local port available", "No hay ningún puerto local disponible"),
    "O servidor interno não iniciou (veja o log)": ("The internal server did not start (see the log)",
                                                    "El servidor interno no se inició (vea el registro)"),
    "Não foi possível iniciar o {app}:\n{error}\n\nLog: {log}": (
        "Could not start {app}:\n{error}\n\nLog: {log}", "No se pudo iniciar {app}:\n{error}\n\nRegistro: {log}"),
    "O agendador continua rodando aqui na bandeja. Para fechar de vez, clique com o botão direito em Sair.": (
        "The scheduler keeps running here in the tray. To quit for good, right-click and choose Quit.",
        "El programador sigue funcionando aquí en la bandeja. Para cerrarlo del todo, haga clic derecho en Salir."),
    "Abrir": ("Open", "Abrir"),
    "Sair (para o agendador)": ("Quit (stops the scheduler)", "Salir (detiene el programador)"),
    "A janela do {app} não pôde ser aberta:\n{reason}\n\n"
    "Instale o .NET Framework 4.8 e o Microsoft Edge WebView2 Runtime (o instalador do app "
    "faz isso automaticamente) e abra o app de novo.\n\nLog: {log}": (
        "The {app} window could not be opened:\n{reason}\n\n"
        "Install .NET Framework 4.8 and Microsoft Edge WebView2 Runtime (the app installer "
        "does this automatically) and open the app again.\n\nLog: {log}",
        "No se pudo abrir la ventana de {app}:\n{reason}\n\n"
        "Instale .NET Framework 4.8 y Microsoft Edge WebView2 Runtime (el instalador de la app "
        "lo hace automáticamente) y abra la app de nuevo.\n\nRegistro: {log}"),
    ".NET Framework 4.6.2 ou mais novo não encontrado": (
        ".NET Framework 4.6.2 or newer not found", "No se encontró .NET Framework 4.6.2 o posterior"),
    "Microsoft Edge WebView2 Runtime não encontrado": (
        "Microsoft Edge WebView2 Runtime not found", "No se encontró Microsoft Edge WebView2 Runtime"),
    # imagens
    "Não foi possível reduzir a imagem para menos de 2 MB": ("Could not reduce the image below 2 MB",
                                                             "No se pudo reducir la imagen a menos de 2 MB"),
    "Formato não aceito. Use JPG, PNG, WEBP, BMP ou GIF": ("Unsupported format. Use JPG, PNG, WEBP, BMP or GIF",
                                                           "Formato no admitido. Use JPG, PNG, WEBP, BMP o GIF"),
    "Imagem com resolução grande demais (máx. 40 megapixels)": (
        "Image resolution too large (max. 40 megapixels)", "Resolución de imagen demasiado grande (máx. 40 megapíxeles)"),
    "Arquivo não é uma imagem válida. Use JPG, PNG, WEBP, BMP ou GIF": (
        "The file is not a valid image. Use JPG, PNG, WEBP, BMP or GIF",
        "El archivo no es una imagen válida. Use JPG, PNG, WEBP, BMP o GIF"),
    "Arquivo de imagem corrompido": ("Corrupted image file", "Archivo de imagen dañado"),
    # agendador
    "Aguardando horário": ("Waiting for start time", "Esperando la hora de inicio"),
    "No ar (encerramento automático agendado)": ("Live (automatic end scheduled)",
                                                 "En vivo (finalización automática programada)"),
    "No ar": ("Live", "En vivo"),
    "Transmissão não encontrada no YouTube (foi excluída?)": ("Broadcast not found on YouTube (was it deleted?)",
                                                              "Transmisión no encontrada en YouTube (¿se eliminó?)"),
    'A transmissão já está no estado "{state}"': ('The broadcast is already in the "{state}" state',
                                                  'La transmisión ya está en el estado "{state}"'),
    "Tempo de espera de {minutes} min esgotado. Último status: {status}": (
        "Waited {minutes} min without success. Last status: {status}",
        "Se agotó la espera de {minutes} min. Último estado: {status}"),
    "YouTube processando a transição ({state})...": ("YouTube is processing the transition ({state})...",
                                                     "YouTube está procesando la transición ({state})..."),
    "Nenhuma chave de transmissão vinculada; aguardando vínculo": (
        "No stream key bound; waiting for one", "No hay ninguna clave de transmisión vinculada; esperando"),
    "Aguardando sinal do encoder na chave (status: {status})": (
        "Waiting for the encoder signal on the key (status: {status})",
        "Esperando la señal del codificador en la clave (estado: {status})"),
    'Transição para "{target}" solicitada': ('Transition to "{target}" requested',
                                             'Transición a "{target}" solicitada'),
    "Transmissão encerrada automaticamente": ("Broadcast ended automatically", "Transmisión finalizada automáticamente"),
    "Transmissão encerrada": ("Broadcast ended", "Transmisión finalizada"),
    "Horário atingido; iniciando transmissão": ("Start time reached; starting broadcast",
                                                "Llegó la hora; iniciando la transmisión"),
    "Transmissão já estava encerrada": ("Broadcast had already ended", "La transmisión ya había finalizado"),
    "Erro da API do YouTube: {error}": ("YouTube API error: {error}", "Error de la API de YouTube: {error}"),
    "Erro inesperado: {error}": ("Unexpected error: {error}", "Error inesperado: {error}"),
    'Transição para "testing" solicitada (pré-requisito do live)': (
        'Transition to "testing" requested (required before going live)',
        'Transición a "testing" solicitada (requisito previo para el vivo)'),
    "Não foi possível iniciar: {error}": ("Could not start: {error}", "No se pudo iniciar: {error}"),
    "Encoder ainda sem sinal; aguardando": ("Encoder still has no signal; waiting",
                                            "El codificador aún no tiene señal; esperando"),
    "Agendador iniciado": ("Scheduler started", "Programador iniciado"),
    # API local
    "Substituído por novo agendamento": ("Replaced by a new schedule", "Reemplazado por una nueva programación"),
    "Disponível apenas no Windows e no Linux": ("Available only on Windows and Linux",
                                                "Disponible solo en Windows y Linux"),
    "Arquivo de credenciais OAuth importado": ("OAuth credentials file imported",
                                               "Archivo de credenciales OAuth importado"),
    "Conta desconectada; agendamentos, rotinas e log locais apagados": (
        "Account disconnected; local schedules, routines and log deleted",
        "Cuenta desconectada; programaciones, rutinas y registro locales eliminados"),
    "Transmissão criada: {title} ({id})": ("Broadcast created: {title} ({id})", "Transmisión creada: {title} ({id})"),
    "Transmissão atualizada: {title}": ("Broadcast updated: {title}", "Transmisión actualizada: {title}"),
    "Miniatura enviada para {id}": ("Thumbnail uploaded for {id}", "Miniatura enviada para {id}"),
    "Transmissão excluída": ("Broadcast deleted", "Transmisión eliminada"),
    "Transmissão excluída: {id}": ("Broadcast deleted: {id}", "Transmisión eliminada: {id}"),
    "Transmissão encerrada manualmente: {id}": ("Broadcast ended manually: {id}",
                                                "Transmisión finalizada manualmente: {id}"),
    "Substituído por 'Iniciar agora'": ("Replaced by 'Start now'", "Reemplazado por 'Iniciar ahora'"),
    "Chave de transmissão criada: {name}": ("Stream key created: {name}", "Clave de transmisión creada: {name}"),
    "Chave de transmissão excluída: {id}": ("Stream key deleted: {id}", "Clave de transmisión eliminada: {id}"),
    "Hora oficial obtida via {source}: relógio do PC com desvio de {offset} s (corrigido automaticamente)": (
        "Official time obtained via {source}: PC clock off by {offset} s (corrected automatically)",
        "Hora oficial obtenida vía {source}: reloj del PC desviado {offset} s (corregido automáticamente)"),
    "Não foi possível obter a hora oficial pela internet; usando o relógio do PC até a próxima tentativa": (
        "Could not get the official time from the internet; using the PC clock until the next attempt",
        "No se pudo obtener la hora oficial por internet; se usa el reloj del PC hasta el próximo intento"),
    "Início automático agendado": ("Automatic start scheduled", "Inicio automático programado"),
    "{title} - chave": ("{title} - key", "{title} - clave"),
    "{what} grande demais (máx. {size})": ("{what} too large (max. {size})", "{what} demasiado grande (máx. {size})"),
    "Conta conectada: {name}": ("Account connected: {name}", "Cuenta conectada: {name}"),
    "Arquivo": ("File", "Archivo"),
    "Imagem": ("Image", "Imagen"),
    "Importe primeiro o arquivo de credenciais do Google Cloud": (
        "Import the Google Cloud credentials file first", "Importe primero el archivo de credenciales de Google Cloud"),
    "O horário de início deve estar no futuro": ("The start time must be in the future",
                                                 "La hora de inicio debe estar en el futuro"),
    "O término deve ser depois do início": ("The end must be after the start", "El final debe ser posterior al inicio"),
    "Transmissão não encontrada": ("Broadcast not found", "Transmisión no encontrada"),
    "Início imediato solicitado": ("Immediate start requested", "Inicio inmediato solicitado"),
    "Chave não encontrada": ("Key not found", "Clave no encontrada"),
    "Encerramento automático exige horário de término": ("Automatic end requires an end time",
                                                         "La finalización automática requiere una hora de fin"),
    "Agendamento não encontrado": ("Schedule not found", "Programación no encontrada"),
    "Iniciar com o Windows: ativado": ("Start with Windows: on", "Iniciar con Windows: activado"),
    "Iniciar com o Windows: desativado": ("Start with Windows: off", "Iniciar con Windows: desactivado"),
    "Iniciar com o Linux: ativado": ("Start with Linux: on", "Iniciar con Linux: activado"),
    "Iniciar com o Linux: desativado": ("Start with Linux: off", "Iniciar con Linux: desactivado"),
    "Falha ao conectar conta: {error}": ("Failed to connect account: {error}", "Error al conectar la cuenta: {error}"),
    "Arquivo não é um JSON válido": ("The file is not valid JSON", "El archivo no es un JSON válido"),
    "Encerramento automático ignorado: defina o horário de término": (
        "Automatic end ignored: set an end time", "Finalización automática ignorada: defina la hora de fin"),
    "Início automático desativado": ("Automatic start disabled", "Inicio automático desactivado"),
    "Encerrada manualmente": ("Ended manually", "Finalizada manualmente"),
    "Cancelado pelo usuário": ("Cancelled by the user", "Cancelado por el usuario"),
    "Agendamento cancelado": ("Schedule cancelled", "Programación cancelada"),
    "Transmissão criada, mas falhou ao criar/vincular a chave: {error}": (
        "Broadcast created, but creating/binding the key failed: {error}",
        "Transmisión creada, pero falló al crear/vincular la clave: {error}"),
    "Dados salvos, mas falhou ao trocar a chave: {error}": ("Changes saved, but switching the key failed: {error}",
                                                            "Datos guardados, pero falló el cambio de clave: {error}"),
    "(sem canal)": ("(no channel)", "(sin canal)"),
    # rotinas
    "Criação interrompida (o app foi fechado); confira no YouTube": (
        "Creation interrupted (the app was closed); check on YouTube",
        "Creación interrumpida (se cerró la app); revise en YouTube"),
    "Não foi possível criar a transmissão: {error}": ("Could not create the broadcast: {error}",
                                                      "No se pudo crear la transmisión: {error}"),
    "(confira no YouTube)": ("(check on YouTube)", "(revise en YouTube)"),
    "Transmissão criada, mas falhou ao vincular a chave: {error}": (
        "Broadcast created, but binding the key failed: {error}",
        "Transmisión creada, pero falló al vincular la clave: {error}"),
    'Transmissão criada pela rotina "{name}"': ('Broadcast created by the routine "{name}"',
                                               'Transmisión creada por la rutina "{name}"'),
    "O término deve ser diferente do início": ("The end must be different from the start",
                                               "El fin debe ser distinto del inicio"),
    "Rotina não encontrada": ("Routine not found", "Rutina no encontrada"),
    "Chave de transmissão não encontrada no YouTube": ("Stream key not found on YouTube",
                                                       "Clave de transmisión no encontrada en YouTube"),
    "Limite de {n} rotinas atingido": ("Limit of {n} routines reached", "Se alcanzó el límite de {n} rutinas"),
    'Rotina criada: "{name}"': ('Routine created: "{name}"', 'Rutina creada: "{name}"'),
    'Rotina atualizada: "{name}"': ('Routine updated: "{name}"', 'Rutina actualizada: "{name}"'),
    'Rotina ativada: "{name}"': ('Routine enabled: "{name}"', 'Rutina activada: "{name}"'),
    'Rotina pausada: "{name}"': ('Routine paused: "{name}"', 'Rutina pausada: "{name}"'),
    'Rotina excluída: "{name}"': ('Routine deleted: "{name}"', 'Rutina eliminada: "{name}"'),
    "Rotina pausada": ("Routine paused", "Rutina pausada"),
    "Miniatura não enviada; o app tenta de novo em alguns minutos. YouTube: {error}": (
        "Thumbnail not uploaded; the app will try again in a few minutes. YouTube: {error}",
        "Miniatura no enviada; la app lo intentará de nuevo en unos minutos. YouTube: {error}"),
    "Miniatura não enviada. YouTube: {error}": ("Thumbnail not uploaded. YouTube: {error}",
                                               "Miniatura no enviada. YouTube: {error}"),
    "O YouTube recusou a miniatura. Confira se o canal conectado tem miniaturas personalizadas liberadas (youtube.com/verify). YouTube: {error}": (
        "YouTube refused the thumbnail. Check that the connected channel has custom thumbnails enabled (youtube.com/verify). YouTube: {error}",
        "YouTube rechazó la miniatura. Revise que el canal conectado tenga las miniaturas personalizadas habilitadas (youtube.com/verify). YouTube: {error}"),
    'Rotina "{name}": {n} data(s) liberada(s) para criar de novo': (
        'Routine "{name}": {n} date(s) released to be created again',
        'Rutina "{name}": {n} fecha(s) liberada(s) para crear de nuevo'),
    'Miniatura salva na rotina "{name}"': ('Thumbnail saved in the routine "{name}"',
                                          'Miniatura guardada en la rutina "{name}"'),
    "Miniatura não encontrada": ("Thumbnail not found", "Miniatura no encontrada"),
    "Não foi possível pôr na playlist: {error}": ("Could not add to the playlist: {error}",
                                                  "No se pudo agregar a la lista de reproducción: {error}"),
    "Não foi possível atualizar a playlist: {error}": ("Could not update the playlist: {error}",
                                                       "No se pudo actualizar la lista de reproducción: {error}"),
    "chave: {error}": ("stream key: {error}", "clave: {error}"),
    "miniatura: {error}": ("thumbnail: {error}", "miniatura: {error}"),
    'Rotina "{name}": {n} transmissão(ões) já criada(s) atualizada(s)': (
        'Routine "{name}": {n} already created broadcast(s) updated',
        'Rutina "{name}": {n} transmisión(es) ya creada(s) actualizada(s)'),
    "Rotina excluída": ("Routine deleted", "Rutina eliminada"),
    # cliente do YouTube
    "Não parece um arquivo de credenciais OAuth do Google (client_secret)": (
        "This does not look like a Google OAuth credentials file (client_secret)",
        "No parece un archivo de credenciales OAuth de Google (client_secret)"),
    "Credencial do tipo 'Aplicativo da Web'. Crie uma do tipo 'App para computador'.": (
        "This is a 'Web application' credential. Create one of type 'Desktop app'.",
        "Credencial del tipo 'Aplicación web'. Cree una del tipo 'App de escritorio'."),
    "Arquivo de credenciais com campos inválidos": ("Credentials file has invalid fields",
                                                    "Archivo de credenciales con campos no válidos"),
    "client_id inválido: o arquivo não é uma credencial do Google": (
        "Invalid client_id: the file is not a Google credential",
        "client_id no válido: el archivo no es una credencial de Google"),
    "Conta conectada ao Stream Scheduler. Pode fechar esta aba.": (
        "Account connected to Stream Scheduler. You can close this tab.",
        "Cuenta conectada a Stream Scheduler. Puede cerrar esta pestaña."),
    "Arquivo de credenciais do Google ilegível ou inválido": ("Google credentials file unreadable or invalid",
                                                              "Archivo de credenciales de Google ilegible o no válido"),
    "Conta do YouTube não conectada": ("YouTube account not connected", "Cuenta de YouTube no conectada"),
    "Tempo esgotado aguardando o login no navegador. Tente conectar novamente.": (
        "Timed out waiting for sign-in in the browser. Please try connecting again.",
        "Se agotó el tiempo de espera para iniciar sesión en el navegador. Intente conectar de nuevo."),
}
