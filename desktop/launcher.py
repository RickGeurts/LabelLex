"""LabelLex desktop shell: runs the FastAPI backend in-process and shows the
built frontend in a native window (pywebview → WKWebView on macOS).

Run directly with the repo venv:
    .venv/bin/python desktop/launcher.py

or build the macOS app bundle with desktop/build_macos_app.sh.
"""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

import uvicorn  # noqa: E402
import webview  # noqa: E402

APP_NAME = "LabelLex"
# Fixed port so the WebView origin is stable across launches — localStorage
# (panel toggles, collapsed label tree) is keyed by origin.
PREFERRED_PORT = 47615
HOST = "127.0.0.1"


def _redirect_output_when_detached() -> None:
    if sys.stdout is not None and sys.stdout.isatty():
        return
    log_dir = Path.home() / "Library" / "Logs" / APP_NAME
    log_dir.mkdir(parents=True, exist_ok=True)
    log = open(log_dir / "labellex.log", "a", buffering=1, encoding="utf-8")
    sys.stdout = sys.stderr = log
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)


def _pick_port() -> int:
    for port in (PREFERRED_PORT, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            # Match uvicorn's SO_REUSEADDR, else the previous run's TIME_WAIT
            # socket makes a relaunch look like the port is taken.
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((HOST, port))
            except OSError:
                continue
            return s.getsockname()[1]
    raise RuntimeError("no free port")


def _wait_for_health(base_url: str, server_thread: threading.Thread) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if not server_thread.is_alive():
            raise RuntimeError("backend exited during startup; see log")
        try:
            with urllib.request.urlopen(f"{base_url}/api/health", timeout=1):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("backend did not become healthy within 30 s")


def _brand_macos_app() -> None:
    """When run outside the .app bundle (plain venv python), the Dock would
    show the Python rocket and the menu bar 'Python'. Patch both at runtime."""
    if sys.platform != "darwin":
        return
    try:
        from AppKit import NSApplication, NSImage
        from Foundation import NSBundle
    except ImportError:
        return
    info = NSBundle.mainBundle().infoDictionary()
    if info is not None and info.get("CFBundleName") != APP_NAME:
        info["CFBundleName"] = APP_NAME
        png = REPO_ROOT / "desktop" / "build" / "icon_1024.png"
        if png.is_file():
            image = NSImage.alloc().initWithContentsOfFile_(str(png))
            NSApplication.sharedApplication().setApplicationIconImage_(image)


def main() -> None:
    _redirect_output_when_detached()

    dist = REPO_ROOT / "frontend" / "dist" / "index.html"
    if not dist.is_file():
        raise SystemExit(
            "frontend/dist is missing — run `npm run build` in frontend/ first "
            "(desktop/build_macos_app.sh does this for you)."
        )

    port = _pick_port()
    base_url = f"http://{HOST}:{port}"
    server = uvicorn.Server(
        uvicorn.Config("app.main:app", host=HOST, port=port, log_level="info")
    )
    server_thread = threading.Thread(target=server.run, name="uvicorn", daemon=True)
    server_thread.start()
    _wait_for_health(base_url, server_thread)

    _brand_macos_app()
    webview.create_window(
        APP_NAME,
        f"{base_url}/projects",
        width=1480,
        height=940,
        min_size=(960, 640),
        text_select=True,
    )
    webview.start(
        private_mode=False,
        storage_path=str(Path.home() / "Library" / "Application Support" / APP_NAME / "webview"),
    )

    server.should_exit = True
    server_thread.join(timeout=10)


if __name__ == "__main__":
    main()
