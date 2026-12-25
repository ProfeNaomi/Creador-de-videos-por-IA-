"""Lanzador de escritorio nativo para el Estudio de Videos Educativos."""
from __future__ import annotations

import socket
import threading
import time
import webbrowser

import uvicorn

from studio.server import app


def _find_free_port(preferred: int = 8765) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _run_server(port: int) -> None:
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


def main() -> None:
    from engine.paths import CACHE_DIR, ensure_base_dirs

    ensure_base_dirs()
    port = _find_free_port(8765)
    url = f"http://127.0.0.1:{port}"
    server_thread = threading.Thread(target=_run_server, args=(port,), daemon=True)
    server_thread.start()
    time.sleep(0.8)

    try:
        import webview

        webview.create_window(
            title="Estudio de Videos · Matemática en Historia",
            url=url,
            width=1380,
            height=860,
            min_size=(1060, 700),
            background_color="#11091f",
        )
        webview.start()
    except Exception as exc:
        (CACHE_DIR / "desktop.log").write_text(f"Fallback a navegador por: {exc}\n", encoding="utf-8")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
