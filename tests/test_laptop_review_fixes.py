"""Tests for the findings of the laptop mode review."""

import pytest

from nosewatch.border import Border
from nosewatch.monitor import State
from nosewatch.storage import Settings

from test_engine_laptop import Laptop


@pytest.mark.parametrize("restart", [
    lambda engine: (engine.pause(None), engine.resume()),
    lambda engine: engine.apply_settings(Settings(laptop_mode=True)),
], ids=["pause", "settings"])
def test_rest_after_restart_is_yellow_if_new_window_saw_nothing(restart):
    s = Laptop()
    assert s.tick(60).state is State.ACTIVE
    restart(s.engine)
    s.camera.frame = None
    status = s.tick(60)
    assert status.resting and status.state is State.BLIND


@pytest.mark.parametrize("width,height", [(800, 600), (3840, 2160)])
def test_border_follows_screen_size_changes(tk_root, monkeypatch, width, height):
    border = Border(tk_root)
    try:
        monkeypatch.setattr(tk_root, "winfo_screenwidth", lambda: width)
        monkeypatch.setattr(tk_root, "winfo_screenheight", lambda: height)
        border.set_visible(True)
        geometries = []
        for strip in border.strips:
            strip.update()
            geometries.append(strip.geometry())
        assert geometries == [f"{width}x10+0+0", f"{width}x10+0+{height - 10}",
                              f"10x{height}+0+0", f"10x{height}+{width - 10}+0"]
    finally:
        for strip in border.strips:
            strip.destroy()
