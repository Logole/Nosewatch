"""A red frame around the main screen: a visible reminder that does not get in the way."""

import ctypes
import tkinter as tk

COLOR = "#e0201b"
ALPHA = 0.9  # keep below 1.0, otherwise Tk removes the style needed for click-through
GWL_EXSTYLE = -20
CLICK_THROUGH = 0x20 | 0x80000       # WS_EX_TRANSPARENT | WS_EX_LAYERED
NO_FOCUS = 0x08000000 | 0x80         # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
HWND_TOPMOST = -1
SWP_KEEP = 0x1 | 0x2 | 0x10          # NOSIZE | NOMOVE | NOACTIVATE


class Border:
    """The windows always exist and are only made transparent, so the focus never changes."""

    def __init__(self, root: tk.Misc, width_px: int = 10):
        self._root, self._width_px = root, width_px
        self._screen = self._screen_size()
        self.visible = False
        self.strips = [self._strip(root, box) for box in self._boxes()]

    def _screen_size(self):
        return self._root.winfo_screenwidth(), self._root.winfo_screenheight()

    def _boxes(self):
        (width, height), edge = self._screen, self._width_px
        return (f"{width}x{edge}+0+0", f"{width}x{edge}+0+{height - edge}",
                f"{edge}x{height}+0+0", f"{edge}x{height}+{width - edge}+0")

    def _fit_to_screen(self):
        """Projector, dock or another resolution: adjust the frame."""
        size = self._screen_size()
        if size != self._screen:
            self._screen = size
            for strip, box in zip(self.strips, self._boxes()):
                strip.geometry(box)

    def _strip(self, root, box):
        strip = tk.Toplevel(root, bg=COLOR)
        strip.overrideredirect(True)
        strip.attributes("-alpha", 0.0)
        strip.attributes("-topmost", True)
        strip.geometry(box)
        strip.update_idletasks()
        user32 = ctypes.windll.user32
        handle = self._handle(strip)
        style = user32.GetWindowLongW(handle, GWL_EXSTYLE)
        user32.SetWindowLongW(handle, GWL_EXSTYLE, style | CLICK_THROUGH | NO_FOCUS)
        return strip

    @staticmethod
    def _handle(strip):
        return ctypes.windll.user32.GetParent(strip.winfo_id())

    def set_visible(self, visible: bool) -> None:
        if visible:
            self._fit_to_screen()
            # bring to the front on every call in case another program covers it
            for strip in self.strips:
                ctypes.windll.user32.SetWindowPos(self._handle(strip), HWND_TOPMOST, 0, 0, 0, 0, SWP_KEEP)
        if visible == self.visible:
            return
        self.visible = visible
        for strip in self.strips:
            strip.attributes("-alpha", ALPHA if visible else 0.0)
