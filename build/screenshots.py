"""Gera os prints da documentação (docs/images/*.png) com dados fictícios.

Sobe a interface e a API locais de verdade, trocando só o cliente do YouTube por um falso
(nenhuma chamada ao Google é feita), e fotografa cada tela com o Playwright usando o navegador
já instalado (Microsoft Edge por padrão). Assim os prints acompanham a interface atual.

Requisitos, num ambiente separado do de build:
  python -m venv .venv-docs
  .venv-docs\\Scripts\\pip install -r requirements.txt playwright
  .venv-docs\\Scripts\\python build\\screenshots.py            (--channel chrome para usar o Chrome)

Todos os nomes, canais e chaves são inventados.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "images"

# Pasta de dados temporária: não toca na configuração de quem roda o script.
os.environ["STREAM_SCHEDULER_DATA"] = tempfile.mkdtemp(prefix="ss-shots-")
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

# "Agora" das cenas: domingo, 13/12/2026, 19:30:03 em Brasília.
TZ = timezone(timedelta(hours=-3))
NOW = datetime(2026, 12, 13, 19, 30, 3, tzinfo=TZ)


def iso(d: int, hh: int, mm: int = 0) -> str:
    """Data em dezembro/2026, hora de Brasília, no formato da API (UTC)."""
    return datetime(2026, 12, d, hh, mm, tzinfo=TZ).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


# ------------------------------------------------------------------ dados fictícios
STREAMS = [
    {
        "id": "stream-obs",
        "snippet": {"title": "OBS Estúdio Principal"},
        "cdn": {"ingestionType": "rtmp", "ingestionInfo": {
            "streamName": "xxxx-xxxx-xxxx-xxxx-xxxx",
            "ingestionAddress": "rtmp://a.rtmp.youtube.com/live2",
            "backupIngestionAddress": "rtmp://b.rtmp.youtube.com/live2?backup=1"}},
        "status": {"streamStatus": "active", "healthStatus": {"status": "good"}},
        "contentDetails": {"isReusable": True},
    },
    {
        "id": "stream-vmix",
        "snippet": {"title": "Encoder Backup (vMix)"},
        "cdn": {"ingestionType": "rtmp", "ingestionInfo": {
            "streamName": "yyyy-yyyy-yyyy-yyyy-yyyy",
            "ingestionAddress": "rtmp://a.rtmp.youtube.com/live2",
            "backupIngestionAddress": "rtmp://b.rtmp.youtube.com/live2?backup=1"}},
        "status": {"streamStatus": "inactive", "healthStatus": {"status": "noData"}},
        "contentDetails": {"isReusable": True},
    },
]

# (id, título, legenda e subtítulo da miniatura, cor, estado, privacidade, chave, início, fim)
_BC = [
    ("bc-resumo", "Resumo da Semana — Edição #42", ("Resumo da Semana", "Edição #42"), (140, 140, 150),
     "complete", "public", "stream-obs", (11, 18), (11, 19, 30)),
    ("bc-culto", "Culto de Domingo — Manhã", ("Culto de Domingo", "Manhã"), (220, 60, 60), "live",
     "public", "stream-obs", (13, 19), (13, 20, 30)),
    ("bc-live", "Live Semanal: Bastidores e Perguntas", ("Bastidores & Q&A", "Live semanal com a equipe"),
     (59, 130, 246), "ready", "public", "stream-obs", (14, 20), (14, 21, 30)),
    ("bc-workshop", "Workshop de Produção Audiovisual", ("Workshop OBS & Áudio", "Produção audiovisual prática"),
     (34, 197, 94), "ready", "unlisted", "stream-vmix", (16, 19), (16, 21)),
    ("bc-especial", "Especial de Encerramento do Mês", ("Especial de Dezembro", "Encerramento do mês"),
     (245, 158, 11), "ready", "public", "stream-obs", (20, 21), (20, 23)),
]
THUMBS: dict[str, tuple[tuple[str, str], tuple[int, int, int]]] = {}
BROADCASTS = []
for bid, title, caption, color, life, priv, sid, start, end in _BC:
    THUMBS[bid] = (caption, color)
    BROADCASTS.append({
        "id": bid,
        "snippet": {
            "title": title, "description": "",
            "scheduledStartTime": iso(*start), "scheduledEndTime": iso(*end),
            # Miniatura personalizada: o YouTube acrescenta a versão (?v=...) no fim da URL.
            "thumbnails": {"medium": {"url": f"https://i.ytimg.com/vi/{bid}/mqdefault.jpg?v=6b203b90"}},
        },
        "status": {"lifeCycleStatus": life, "privacyStatus": priv, "selfDeclaredMadeForKids": False},
        "contentDetails": {"boundStreamId": sid, "enableAutoStart": False, "enableAutoStop": False,
                           "enableDvr": True, "latencyPreference": "normal"},
    })

CHANNEL = {"id": "UC-exemplo", "title": "Estúdio Ao Vivo",
           "thumbnail": "https://yt3.googleusercontent.com/exemplo-avatar=s88"}


PLAYLISTS = [("PL-cultos", "Cultos ao vivo", "public"), ("PL-lives", "Lives semanais", "public"),
             ("PL-ensaios", "Ensaios", "unlisted")]


class FakeYouTube:
    """Mesma interface usada por web.py, respondendo com os dados fictícios acima."""

    authenticated = True
    secret = True

    def is_authenticated(self):
        return self.authenticated

    def has_client_secret(self):
        return self.secret

    def channel(self):
        return CHANNEL

    def list_broadcasts(self, status="upcoming"):
        groups = {"upcoming": {"ready", "created", "testStarting", "testing"},
                  "active": {"live", "liveStarting", "testing"}, "completed": {"complete", "revoked"}}
        items = BROADCASTS if status == "all" else [b for b in BROADCASTS
                                                    if b["status"]["lifeCycleStatus"] in groups[status]]
        return sorted(items, key=lambda b: b["snippet"]["scheduledStartTime"])

    def get_broadcast(self, bid):
        return next((b for b in BROADCASTS if b["id"] == bid), None)

    def list_streams(self):
        return STREAMS

    def get_stream_key(self, sid):
        return "xxxx-xxxx-xxxx-xxxx-xxxx"

    def list_playlists(self):
        return [{"id": pid, "snippet": {"title": title}, "status": {"privacyStatus": priv}}
                for pid, title, priv in PLAYLISTS]

    def playlist_items_of(self, playlist_id, video_id):
        return []

    def __getattr__(self, name):  # criar, editar, excluir...: não usados nos prints
        def refuse(*_a, **_k):
            raise RuntimeError(f"{name} não disponível no gerador de prints")
        return refuse


class FakeClock:
    def start(self):
        pass

    def stop(self):
        pass

    def sync(self):
        pass

    def status(self):
        return {"now": NOW.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), "offset_seconds": 0.012,
                "source": "NTP a.st1.ntp.br", "synced": True,
                "synced_at": (NOW - timedelta(minutes=2)).astimezone(timezone.utc).isoformat(), "error": None}


# ------------------------------------------------------------------ imagens fictícias
def _font(size: int, bold: bool = False):
    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
        for base in (Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path("/usr/share/fonts/truetype/dejavu")):
            if (base / name).exists():
                return ImageFont.truetype(str(base / name), size)
    return ImageFont.load_default()


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def thumbnail(caption: str, subtitle: str, color: tuple[int, int, int]) -> bytes:
    w, h = 640, 360
    img = Image.new("RGB", (w, h), (22, 24, 30))
    d = ImageDraw.Draw(img)
    for y in range(h):  # degradê discreto na cor da série
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(22 + (c - 22) * 0.28 * (1 - t)) for c in color))
    d.rectangle((0, 0, 12, h), fill=color)
    d.ellipse((w - 260, -140, w + 120, 220), outline=color, width=4)
    d.rounded_rectangle((44, 60, 120, 68), radius=4, fill=color)
    d.text((44, 120), caption, font=_font(46, True), fill=(255, 255, 255))
    d.text((46, 184), subtitle, font=_font(26), fill=(200, 204, 212))
    return _png(img)


def avatar() -> bytes:
    s = 176
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, s - 1, s - 1), fill=(124, 58, 237))
    f = _font(72, True)
    tw = d.textlength("EA", font=f)
    d.text(((s - tw) / 2, s / 2 - 46), "EA", font=f, fill=(255, 255, 255))
    return _png(img)


# ------------------------------------------------------------------ servidor
def start_server():
    import uvicorn
    from fastapi.routing import APIRoute

    from stream_scheduler import config, web
    from stream_scheduler.security import API_TOKEN

    fake = FakeYouTube()
    web.yt = fake
    web.clock = FakeClock()
    web.scheduler.start = lambda: None
    # Caminhos mostrados na tela: os padrões do Windows, não a pasta temporária.
    config.DATA_DIR = PureWindowsPath(r"%LOCALAPPDATA%\StreamScheduler")
    config.CLIENT_SECRET_PATH = config.DATA_DIR / "client_secret.json"
    web.app.router.routes[:] = [r for r in web.app.router.routes
                                if not (isinstance(r, APIRoute) and r.path == "/api/app/autostart")]
    web.app.add_api_route("/api/app/autostart", lambda: {"supported": True, "enabled": True, "os_name": "Windows"},
                          methods=["GET"])

    store = web.store
    jobs = [("bc-resumo", "done", "Encerrada automaticamente no horário de término", True, 15),
            ("bc-culto", "live", "Transmissão no ar (encerramento automático programado)", True, 15),
            ("bc-live", "pending", "Aguardando horário de início", True, 15),
            ("bc-workshop", "pending", "Aguardando horário de início", False, 20)]
    for bid, state, msg, auto_stop, wait in jobs:
        b = fake.get_broadcast(bid)
        parse = lambda v: datetime.fromisoformat(v.replace("Z", "+00:00"))  # noqa: E731
        job = store.add_job(bid, b["snippet"]["title"], parse(b["snippet"]["scheduledStartTime"]),
                            parse(b["snippet"]["scheduledEndTime"]), auto_stop, wait)
        store.update_job(job["id"], state=state, message=msg)
    for minutes, level, msg in [(-75, "info", "Agendador iniciado"),
                                (-31, "info", "Culto de Domingo — Manhã: aguardando sinal do encoder"),
                                (-30, "info", "Culto de Domingo — Manhã: no ar"),
                                (-5, "warning", "Encoder Backup (vMix): sem sinal")]:
        ts = (NOW + timedelta(minutes=minutes)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        store._write("INSERT INTO events (ts, job_id, level, message) VALUES (?,?,?,?)", (ts, None, level, msg))

    _seed_routines(store)

    server = uvicorn.Server(uvicorn.Config(web.app, host="127.0.0.1", port=0, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    return fake, f"http://127.0.0.1:{port}/", API_TOKEN


def _seed_routines(store) -> None:
    """Rotinas fictícias. As próximas ocorrências são calculadas pela hora real do PC."""
    from stream_scheduler.timeutil import to_iso, utcnow

    culto = store.add_routine(
        name="Culto de Domingo", weekdays=[6], start_time="19:00", end_time="20:30",
        title_template="Culto de Domingo · {data} às {hora}", description_template="Culto ao vivo — {dia_semana}, {data}.",
        privacy="public", stream_id="stream-obs", auto_stop=True, wait_minutes=15, ahead_hours=48, next_number=58,
        playlist_ids=["PL-cultos"])
    live = store.add_routine(
        name="Live Semanal", weekdays=[1, 3], start_time="20:00", end_time="21:30",
        title_template="Live Semanal #{n} — {dia_semana}, {dia}/{mes}", privacy="public", stream_id="stream-obs",
        auto_stop=True, wait_minutes=10, ahead_hours=24, next_number=43)
    store.add_routine(
        name="Ensaio do Coral", weekdays=[5], start_time="15:00", end_time="17:00",
        title_template="Ensaio do Coral — {data}", privacy="unlisted", stream_id="stream-vmix", ahead_hours=24,
        enabled=False)
    from stream_scheduler.imaging import prepare_thumbnail

    store.set_routine_thumb(culto["id"], "all", *prepare_thumbnail(
        thumbnail("Culto de Domingo", "Ao vivo", (220, 60, 60))))
    store.set_routine_thumb(live["id"], "all", *prepare_thumbnail(
        thumbnail("Live Semanal", "Bastidores", (59, 130, 246))))
    store.set_routine_thumb(live["id"], "3", *prepare_thumbnail(  # quinta-feira com capa própria
        thumbnail("Live de Quinta", "Perguntas do chat", (245, 158, 11))))
    for weeks, state in ((3, "created"), (2, "created"), (1, "created")):
        when = to_iso(utcnow() - timedelta(weeks=weeks))
        run_id, _ = store.reserve_run(culto["id"], when)
        store.finish_run(run_id, state, broadcast_id=f"bc-old-{weeks}")


# ------------------------------------------------------------------ prints
SCENES = [
    # arquivo, tela, altura da janela (px CSS; a largura é 1280 e a escala 1.5 => 1920 px)
    ("01-setup.png", "setup", 840),
    ("02-transmissoes.png", "broadcasts", 820),
    ("03-nova-transmissao.png", "new", 1240),
    ("04-calendario.png", "calendar", 820),
    ("05-chaves-sinal.png", "streams", 800),
    ("06-agendamentos.png", "jobs", 760),
    ("07-configuracoes.png", "settings", 780),
    ("08-rotinas.png", "routines", 700),
    ("09-nova-rotina.png", "routine-new", 1440),
]


def main() -> None:
    from playwright.sync_api import sync_playwright

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--channel", default="msedge", help="navegador instalado: msedge, chrome…")
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    ap.add_argument("--lang", default="pt-BR", choices=["pt-BR", "en", "es"],
                    help="idioma da interface (os prints da documentação usam pt-BR)")
    args = ap.parse_args()
    from stream_scheduler import i18n

    i18n._current = args.lang  # não lê nem grava o settings.json do usuário
    i18n.set_language = lambda lang: lang
    args.out.mkdir(parents=True, exist_ok=True)

    fake, base, token = start_server()
    thumbs = {bid: thumbnail(cap, sub, color) for bid, ((cap, sub), color) in THUMBS.items()}
    avatar_png = avatar()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        for fname, view, height in SCENES:
            fake.authenticated = fake.secret = view != "setup"
            ctx = browser.new_context(viewport={"width": 1280, "height": height}, device_scale_factor=1.5,
                                      locale=args.lang, timezone_id="America/Sao_Paulo", color_scheme="dark")
            page = ctx.new_page()
            page.route("https://i.ytimg.com/**", lambda r: r.fulfill(
                content_type="image/png", body=thumbs.get(r.request.url.split("/")[-2], avatar_png)))
            page.route("https://yt3.googleusercontent.com/**", lambda r: r.fulfill(content_type="image/png",
                                                                                    body=avatar_png))
            hash_view = "" if view == "setup" else f"&v={'routines' if view == 'routine-new' else view}"
            page.goto(f"{base}#k={token}{hash_view}")
            page.wait_for_load_state("networkidle")
            if view == "broadcasts":
                page.click("#bc-filter button[data-f=all]")
            elif view == "new":
                _fill_editor(page)
            elif view == "routine-new":
                _fill_routine(page)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(600)  # animações e imagens
            page.mouse.move(0, height - 1)  # sem hover em botões
            page.screenshot(path=str(args.out / fname))
            print("ok", fname)
            ctx.close()
        browser.close()


def _fill_editor(page) -> None:
    page.fill("input[name=title]", "Live de Lançamento — Novo Estúdio")
    page.fill("textarea[name=description]",
              "Transmissão ao vivo apresentando o novo cenário e respondendo perguntas do chat.")
    page.fill("input[name=start_date]", "2026-12-13")
    page.click("#ed-quick-time button[data-t='20:00']")
    page.click("#ed-quick-dur button[data-d='60']")
    page.select_option("select[name=privacy]", "public")
    page.select_option("select[name=latency]", "low")
    page.set_input_files("#ed-thumb-file", files=[{
        "name": "capa.png", "mimeType": "image/png",
        "buffer": thumbnail("Novo Estúdio", "Live de lançamento", (124, 58, 237))}])
    page.wait_for_selector("#ed-playlists input[data-pl]")
    page.check("#ed-playlists input[data-pl='PL-lives']")
    page.click("#ed-heading")  # tira o foco dos campos


def _fill_routine(page) -> None:
    page.click("button[data-action=new-routine]")
    page.fill("#routine-form input[name=name]", "Culto de Quarta")
    page.click("#rt-days button[data-day='6']")  # tira o domingo (padrão)
    page.click("#rt-days button[data-day='2']")  # quarta
    page.fill("#routine-form input[name=start_time]", "19:30")
    page.fill("#routine-form input[name=end_time]", "21:00")
    page.fill("#routine-form input[name=title_template]", "Culto de Quarta #{n} · {data} às {hora}")
    page.fill("#routine-form textarea[name=description_template]", "Culto ao vivo — {dia_semana}, {dia} de {mes_nome}.")
    page.fill("#routine-form input[name=next_number]", "12")
    page.select_option("#routine-form select[name=privacy]", "public")
    page.check("#routine-form input[name=auto_stop]")
    for slot, (cap, sub, color) in {"all": ("Culto de Quarta", "Ao vivo", (59, 130, 246)),
                                    "2": ("Quarta da Família", "Especial", (34, 197, 94))}.items():
        page.evaluate(f"rtThumbSlot = '{slot}'")
        page.set_input_files("#rt-thumb-file", files=[{"name": "capa.png", "mimeType": "image/png",
                                                        "buffer": thumbnail(cap, sub, color)}])
    page.wait_for_selector("#rt-playlists input[data-pl]")
    page.check("#rt-playlists input[data-pl='PL-cultos']")
    page.click("#rt-heading")
    page.wait_for_timeout(700)  # pré-visualização (com espera de digitação)


if __name__ == "__main__":
    main()
