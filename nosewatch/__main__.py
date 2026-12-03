"""Entry point: python -m nosewatch"""

import ctypes
import logging
import os
import queue
import sys
import threading
from logging.handlers import RotatingFileHandler

ERROR_ALREADY_EXISTS = 183
REFRESH_MS = 200
STATS_EVERY = 25


def acquire_single_instance(name: str = "Nosewatch"):
    """Returns a mutex handle, or None if the app is already running."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, name)
    if not handle or ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(ctypes.c_void_p(handle))
        return None
    return handle


def _message(text: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, text, "Nosewatch", 0x40)


def run() -> None:
    import tkinter as tk

    from .border import Border
    from .camera import Camera
    from .engine import Engine
    from .face import MODEL_PATH, FaceTracker
    from .sound import Player
    from .stats import Stats
    from .storage import data_dir, load_settings
    from .tray import Tray
    from .window import Window

    if not MODEL_PATH.exists():
        _message("The face model is missing.\n\nRun this in the project folder:\n"
                 ".venv\\Scripts\\python.exe scripts\\download_model.py")
        return

    folder = data_dir()
    settings_path = folder / "settings.json"
    settings = load_settings(settings_path)
    stats = Stats(folder / "stats.json")
    player = Player()
    engine = Engine(Camera(), FaceTracker(MODEL_PATH), player, stats, settings)

    root = tk.Tk()
    window = Window(root, engine, stats, settings, settings_path, player)
    if settings.open_ref is not None:
        root.withdraw()
    border = Border(root)

    # The tray menu runs in its own thread; window actions go through this queue.
    actions = queue.Queue()
    tray = Tray(engine, on_open=lambda: actions.put(window.show), on_quit=lambda: actions.put(root.quit),
                on_seat=lambda: actions.put(window.start_seat_capture))
    stop = threading.Event()
    worker = threading.Thread(target=engine.run, args=(stop,), daemon=True)
    ticks = 0

    def refresh():
        nonlocal ticks
        try:
            while not actions.empty():
                actions.get()()
            window.refresh()
            status = engine.status()
            tray.update(status.state)
            border.set_visible(status.reminder)
            ticks += 1
            if ticks % STATS_EVERY == 0 and root.state() != "withdrawn":
                window.refresh_stats()
        except Exception:
            logging.exception("Error in the user interface")
        root.after(REFRESH_MS, refresh)

    worker.start()
    tray.start()
    try:
        refresh()
        root.mainloop()
    finally:
        stop.set()
        worker.join(timeout=10)
        tray.stop()


def main() -> None:
    # pythonw has no console, but some libraries write to it anyway.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    instance = acquire_single_instance()
    if instance is None:
        _message("Nosewatch is already running. Look for its icon next to the clock.")
        return
    try:
        from .storage import data_dir

        handler = RotatingFileHandler(data_dir() / "app.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
        logging.basicConfig(handlers=[handler], level=logging.INFO,
                            format="%(asctime)s %(levelname)s %(message)s")
        logging.info("Started")
        run()
        logging.info("Stopped")
    except Exception as error:
        logging.exception("Startup error")
        _message(f"Nosewatch quit because of an error:\n\n{error}")


if __name__ == "__main__":
    main()
