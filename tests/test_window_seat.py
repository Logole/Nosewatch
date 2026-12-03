import numpy
import pytest

from nosewatch.engine import Status
from nosewatch.monitor import State
from nosewatch.seat import Seat
from nosewatch.storage import Settings, load_settings
from nosewatch.window import Window

from test_window import Engine, calibrate, make  # noqa: F401

ME = Seat(0.5, 0.5, 0.2)


def capture_seat(window, clock):
    window.start_seat_capture()
    for _ in range(24):
        clock[0] += 0.25
        window.refresh()


def test_calibration_saves_seat_of_first_capture(make):
    window, engine, clock, path = make
    engine.values = [[0.02] * 20, [0.22] * 20]
    engine.seats = [ME, Seat(0.9, 0.9, 0.5)]
    calibrate(window, clock)
    assert load_settings(path).seat == ME


def test_seat_capture_keeps_mouth_values(make):
    window, engine, clock, path = make
    window.settings.closed_ref, window.settings.open_ref = 0.01, 0.3
    engine.values, engine.seats = [[]], [ME]
    capture_seat(window, clock)
    saved = load_settings(path)
    assert saved.seat == ME and (saved.closed_ref, saved.open_ref) == (0.01, 0.3)
    assert engine.applied and not engine.capturing


def test_seat_capture_without_face_keeps_old_seat_and_shows_window(make):
    window, engine, clock, path = make
    window.settings.set_seat(ME)
    engine.values, engine.seats = [[]], [None]
    capture_seat(window, clock)
    assert window.settings.seat == ME and not engine.applied
    assert "face" in window.message.get() and window.root.state() == "normal"


def test_seat_capture_is_ignored_during_calibration(make):
    window, engine, clock, path = make
    engine.values = [[0.02] * 20, [0.22] * 20]
    engine.seats = [ME, ME]
    window.start_calibration()
    window.start_seat_capture()
    for _ in range(80):
        clock[0] += 0.25
        window.refresh()
    assert engine.values == [] and window.settings.open_ref == pytest.approx(0.22)


def test_hint_when_calibrated_without_seat(tmp_path, tk_root):
    import tkinter

    from nosewatch.stats import Stats

    root = tkinter.Toplevel(tk_root)
    root.withdraw()
    try:
        window = Window(root, Engine(), Stats(tmp_path / "t.json"), Settings(closed_ref=0.01, open_ref=0.3),
                        tmp_path / "s.json", player=None)
        assert "Recapture seat" in window.message.get()
    finally:
        root.destroy()


def test_preview_is_black_outside_my_seat_except_while_capturing(make):
    window, engine, clock, path = make
    window.settings.set_seat(ME)
    frame = numpy.full((480, 640, 3), 9, numpy.uint8)
    status = Status(State.ACTIVE, 0.01, frame=frame)
    assert window.preview_frame(status)[0, 0].sum() == 0
    window.start_seat_capture()
    assert window.preview_frame(status)[0, 0].sum() == 27
