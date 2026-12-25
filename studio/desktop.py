"""Lanzador de escritorio nativo para el Estudio de Videos Educativos."""
from __future__ import annotations

import socket
import sys
import threading
import time
import traceback
import webbrowser

from engine.paths import CACHE_DIR, ensure_base_dirs


def _ensure_streams() -> None:
    """Bajo pythonw.exe (sin consola), sys.stdout y sys.stderr son None; los redirigimos a un log."""
    ensure_base_dirs()
    log_path = CACHE_DIR / "desktop.log"
    if sys.stdout is None:
        sys.stdout = log_path.open("a", encoding="utf-8", buffering=1)
    if sys.stderr is None:
        sys.stderr = log_path.open("a", encoding="utf-8", buffering=1)


def _find_free_port(preferred: int = 8765) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_for_server(port: int, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.1)
    return False


def _run_server(port: int) -> None:
    try:
        import uvicorn
        from studio.server import app

        uvicorn.run(
            app,
            host="127.0.0.1",
            port=port,
            log_config=None,
            access_log=False,
        )
    except Exception:
        traceback.print_exc()


def main() -> None:
    _ensure_streams()
    port = _find_free_port(8765)
    url = f"http://127.0.0.1:{port}"
    server_thread = threading.Thread(target=_run_server, args=(port,), daemon=True)
    server_thread.start()

    if not _wait_for_server(port, timeout=15.0):
        print(f"ERROR: El servidor local no respondió en {url}")
        return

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
    except Exception:
        traceback.print_exc()
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
