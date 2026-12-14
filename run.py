"""Stream Scheduler — agendador de transmissões ao vivo do YouTube.

Uso:
  python run.py                abre o app (janela + ícone na bandeja)
  python run.py --minimized    abre só na bandeja (usado ao iniciar com o Windows)
  python run.py serve          modo navegador (sem janela nativa)
  python run.py auth           conecta a conta do YouTube (OAuth) pelo terminal
  python run.py logout         remove o token salvo
"""

import argparse
import logging
import threading
import webbrowser


def main() -> None:
    parser = argparse.ArgumentParser(description="Agendador de transmissões do YouTube")
    parser.add_argument("--minimized", action="store_true", help="iniciar escondido na bandeja")
    sub = parser.add_subparsers(dest="cmd")
    serve = sub.add_parser("serve", help="modo navegador")
    serve.add_argument("--host", default="127.0.0.1", help="endereço (padrão: só esta máquina)")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--no-browser", action="store_true", help="não abrir o navegador")
    sub.add_parser("auth", help="conecta a conta do YouTube")
    sub.add_parser("logout", help="desconecta a conta")
    args = parser.parse_args()

    if args.cmd is None:
        from stream_scheduler.desktop import main as desktop_main

        desktop_main(start_minimized=args.minimized)
        return

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # Bibliotecas do Google registram cada URL chamada em INFO.
    for noisy in ("googleapiclient", "google_auth_oauthlib", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    from stream_scheduler import config
    from stream_scheduler.security import restrict_to_owner

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    restrict_to_owner(config.DATA_DIR)

    if args.cmd in ("auth", "logout"):
        from stream_scheduler.youtube_client import YouTubeClient

        yt = YouTubeClient(config.CLIENT_SECRET_PATH, config.TOKEN_PATH, config.LEGACY_TOKEN_PATH)
        if args.cmd == "logout":
            yt.logout(wait=True)
            if config.DB_PATH.exists():
                from stream_scheduler.storage import Store

                Store(config.DB_PATH).clear_all()
            print("Token removido e revogado no Google; agendamentos, rotinas e log locais apagados.")
            return
        if not yt.has_client_secret():
            raise SystemExit(f"Coloque o arquivo OAuth do Google Cloud em: {config.CLIENT_SECRET_PATH}")
        yt.login()
        ch = yt.channel()
        print(f"Conectado ao canal: {ch['title'] if ch else '(nenhum canal encontrado)'}")
        return

    import uvicorn

    from stream_scheduler.security import API_TOKEN
    from stream_scheduler.web import app

    if args.host not in ("127.0.0.1", "localhost", "::1"):
        raise SystemExit("Por segurança o servidor só escuta nesta máquina (127.0.0.1).")
    # O token secreto vai no fragmento (#) da URL: só quem abrir este link acessa a API.
    url = f"http://127.0.0.1:{args.port}/#k={API_TOKEN}"
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, args=(url,)).start()
    print(f"Stream Scheduler em {url}\n(link pessoal desta execução; Ctrl+C para sair)")
    uvicorn.run(app, host=args.host, port=args.port, workers=1, log_level="warning",
                server_header=False, date_header=False)


if __name__ == "__main__":
    main()
