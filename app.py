import threading
import webbrowser

from app import config, create_app


def open_browser(url: str) -> None:
    webbrowser.open(url)


if __name__ == "__main__":
    app = create_app()
    url = f"http://{config.HOST}:{config.PORT}"
    threading.Timer(0.8, open_browser, args=(url,)).start()
    app.run(host=config.HOST, port=config.PORT, debug=False, use_reloader=False)
