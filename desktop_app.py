"""Aura Radar — desktop launcher.

Spawns the same Flask app in the background (or re-uses an already-running
server on the same port) and opens it in a native OS window powered by
Edge WebView2 (Windows), WKWebView (macOS) or WebKitGTK (Linux).

Run:
    python desktop_app.py

The launcher is intentionally lightweight so the existing Flask routes,
templates, and data pipeline keep working unchanged.
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# When frozen by PyInstaller (--noconsole), sys.stdout/stderr are None and
# any print() or werkzeug log write would raise. Route them to devnull.
FROZEN = bool(getattr(sys, "frozen", False))
if FROZEN and (sys.stdout is None or sys.stderr is None):
    _devnull = open(os.devnull, "w")
    sys.stdout = sys.stdout or _devnull
    sys.stderr = sys.stderr or _devnull

DEFAULT_PORT = 5001
DEFAULT_HOST = "127.0.0.1"
# Native window / taskbar icon: the tiled 180px render, so the black
# wordmark stays visible against a dark taskbar.
ICON_PATH = ROOT / "static" / "img" / "logo-180.png"


def _is_server_up(host: str, port: int, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _can_bind(host: str, port: int) -> bool:
    """True when the OS lets us listen on this port.

    Windows (and some endpoint-security agents) can refuse explicit ports with
    WinError 10013 even when nothing is listening there, so we probe before we
    commit to a port.
    """
    if port == 0:
        return True
    try:
        with socket.socket() as s:
            s.bind((host, port))
        return True
    except OSError:
        return False


def _pick_free_port(host: str) -> int:
    """Ask the OS for an ephemeral port (bind to 0), then hand it to Flask."""
    with socket.socket() as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def _wait_for_server(host: str, port: int, timeout: float = 12.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _is_server_up(host, port, timeout=0.4):
            return True
        time.sleep(0.15)
    return False


def _start_server_in_background(host: str, port: int) -> threading.Thread:
    from app import app  # local import so webview import doesn't pull flask first

    def _run():
        # use_reloader=False avoids forking; threaded=True lets JS share one process.
        app.run(host=host, port=port, debug=False, use_reloader=False,
                threaded=True)

    t = threading.Thread(target=_run, name="aura-radar-flask", daemon=True)
    t.start()
    return t


def _build_url(host: str, port: int) -> str:
    return f"http://{host}:{port}/?v=12"


def _choose_geometry() -> tuple[int, int, int, int]:
    """Pick a comfortable default window size per monitor, capped sensibly."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        w = max(1200, min(1600, int(sw * 0.78)))
        h = max(820, min(1080, int(sh * 0.82)))
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        return w, h, x, y
    except Exception:
        return 1440, 920, 60, 40


def main() -> int:
    parser = argparse.ArgumentParser(description="Aura Radar desktop launcher")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT,
                        help="Flask server port (default 5001)")
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help="Bind host (default 127.0.0.1)")
    parser.add_argument("--browser", action="store_true",
                        help="Fall back to system browser instead of native window")
    parser.add_argument("--no-start", action="store_true",
                        help="Don't auto-start the Flask server; assume one is running")
    args = parser.parse_args()

    port = args.port
    started_locally = False
    if not _is_server_up(args.host, port):
        if args.no_start:
            print(f"[aura-desktop] no server on {args.host}:{port} and "
                  "--no-start given; please run `python app.py` first.",
                  file=sys.stderr)
            return 1
        # Some Windows setups / endpoint agents refuse explicit ports
        # (WinError 10013). Fall back to an OS-assigned ephemeral port.
        if not _can_bind(args.host, port):
            port = _pick_free_port(args.host)
            print(f"[aura-desktop] port {args.port} is blocked by the OS "
                  f"(WinError 10013); falling back to {port}")
        print(f"[aura-desktop] starting Flask on {args.host}:{port} ...")
        _start_server_in_background(args.host, port)
        if not _wait_for_server(args.host, port):
            print("[aura-desktop] server failed to start in time", file=sys.stderr)
            return 2
        started_locally = True
    else:
        print(f"[aura-desktop] reusing existing server on {args.host}:{port}")

    url = _build_url(args.host, port)
    print(f"[aura-desktop] opening {url}")

    if args.browser:
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            return 0

    # Try native window; if webview init fails (no WebView2 runtime etc.)
    # gracefully fall back to the default browser.
    try:
        import webview  # imported here so help works even without webview installed
    except Exception as e:
        print(f"[aura-desktop] webview unavailable ({e}); opening browser",
              file=sys.stderr)
        webbrowser.open(url)
        return 0

    w, h, x, y = _choose_geometry()

    window_kwargs = dict(
        title="Aura Radar — Beauty Insights",
        url=url,
        width=w,
        height=h,
        x=x,
        y=y,
        resizable=True,
        easy_drag=False,
        text_select=True,
        background_color="#F5F8FC",
    )
    if ICON_PATH.exists():
        try:
            window_kwargs["icon"] = str(ICON_PATH)
        except Exception:
            pass

    try:
        window = webview.create_window(**window_kwargs)
    except TypeError:
        # Older pywebview builds don't accept every kwarg
        for k in ("easy_drag", "text_select", "background_color", "icon", "x", "y"):
            window_kwargs.pop(k, None)
        window = webview.create_window(**window_kwargs)

    print(f"[aura-desktop] native window {w}×{h} at ({x},{y})")
    webview.start()

    # If the user closes the window, shut down the local server.
    if started_locally:
        # Flask's servewerk server has no clean shutdown hook from this thread;
        # because it's a daemon thread it dies with the process.
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())