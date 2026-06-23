"""System tray wrapper around main.py - runs the agent as a child process with
no console window, and gives you a tray icon to check status, view logs, or
quit. The agent's own polling logic is untouched; this just supervises it."""

import os
import subprocess
import sys
import threading

from PIL import Image, ImageDraw
from pystray import Icon, Menu, MenuItem

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(AGENT_DIR, "logs", "agent.log")
CREATE_NO_WINDOW = 0x08000000

_process = None
_lock = threading.Lock()


def _make_icon_image(color: str) -> Image.Image:
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, 60, 60), fill=color)
    draw.arc((16, 12, 48, 44), start=300, end=240, fill="white", width=6)
    draw.line((32, 14, 32, 30), fill="white", width=6)
    return image


ICON_RUNNING = _make_icon_image("#2e7d32")
ICON_STOPPED = _make_icon_image("#b71c1c")


def _start_agent() -> None:
    """Spawns main.py with stdout/stderr discarded - when this tray app itself
    is launched via pythonw.exe, sys.stdout is None/broken, and a child that
    inherits it would crash the first time it tries to log to console."""
    global _process
    with _lock:
        if _process is not None and _process.poll() is None:
            return
        _process = subprocess.Popen(
            [sys.executable, "main.py"],
            cwd=AGENT_DIR,
            creationflags=CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def _stop_agent() -> None:
    global _process
    with _lock:
        if _process is not None and _process.poll() is None:
            _process.terminate()
            try:
                _process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                _process.kill()
        _process = None


def _is_running() -> bool:
    with _lock:
        return _process is not None and _process.poll() is None


def _watch_agent(icon: Icon) -> None:
    """Keeps the tray icon's color honest if the agent process ever dies."""
    import time

    while True:
        time.sleep(3)
        icon.icon = ICON_RUNNING if _is_running() else ICON_STOPPED


def _open_log(icon: Icon, item: MenuItem) -> None:
    if os.path.isfile(LOG_PATH):
        os.startfile(LOG_PATH)


def _restart_agent(icon: Icon, item: MenuItem) -> None:
    _stop_agent()
    _start_agent()
    icon.icon = ICON_RUNNING


def _quit(icon: Icon, item: MenuItem) -> None:
    _stop_agent()
    icon.stop()


def main() -> None:
    _start_agent()

    icon = Icon(
        "Remote Device Manager",
        icon=ICON_RUNNING,
        title="Remote Device Manager - Agent Running",
        menu=Menu(
            MenuItem("Remote Device Manager", None, enabled=False),
            Menu.SEPARATOR,
            MenuItem("Open Log File", _open_log),
            MenuItem("Restart Agent", _restart_agent),
            MenuItem("Quit", _quit),
        ),
    )

    threading.Thread(target=_watch_agent, args=(icon,), daemon=True).start()
    icon.run()


if __name__ == "__main__":
    main()
