"""Icon in the notification area next to the clock."""

import pystray
from PIL import Image, ImageDraw

from .monitor import State

COLORS = {State.ACTIVE: "#2fa84f", State.ALARM: "#d7332f", State.PAUSED: "#8a8a8a", State.BLIND: "#e8b21e"}
TITLES = {State.ACTIVE: "active", State.ALARM: "alarm", State.PAUSED: "paused", State.BLIND: "can't see you"}


def _image(color):
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(image).ellipse((4, 4, 60, 60), fill=color, outline="white", width=4)
    return image


class Tray:
    def __init__(self, engine, on_open, on_quit, on_seat):
        item = pystray.MenuItem
        menu = pystray.Menu(
            item("Open", lambda: on_open(), default=True),
            pystray.Menu.SEPARATOR,
            item("Pause for 15 minutes", lambda: engine.pause(15 * 60)),
            item("Pause for 1 hour", lambda: engine.pause(60 * 60)),
            item("Pause until resumed", lambda: engine.pause(None)),
            item("Resume", lambda: engine.resume()),
            item("Recapture seat", lambda: on_seat()),
            pystray.Menu.SEPARATOR,
            item("Quit", lambda: on_quit()),
        )
        self._state = State.BLIND
        self._icon = pystray.Icon("nosewatch", _image(COLORS[self._state]), self._title(), menu)

    def _title(self):
        return f"Nosewatch – {TITLES[self._state]}"

    def start(self):
        self._icon.run_detached()

    def update(self, state):
        if state is not self._state:
            self._state = state
            self._icon.icon = _image(COLORS[state])
            self._icon.title = self._title()

    def stop(self):
        self._icon.stop()
