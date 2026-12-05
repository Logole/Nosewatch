import tkinter
from dataclasses import replace
from datetime import date

import numpy
import pytest

from nosewatch.engine import Status
from nosewatch.monitor import State
from nosewatch.stats import Stats
from nosewatch.storage import Settings, load_settings
from nosewatch.window import Window, format_duration


class Engine:
    def __init__(self):
        self.now_status = Status(State.ACTIVE, 0.01, frame=numpy.zeros((480, 640, 3), numpy.uint8))
        self.values, self.applied, self.capturing, self.resumed = [], [], False, 0
        self.watching = None

    def set_watching(self, watching):
        self.watching = watching

    def status(self):
        return self.now_status

    def resume(self):
        self.resumed += 1

    def begin_capture(self):
        self.capturing = True

    def end_capture(self):
        self.capturing = False
        return self.values.pop(0)

    def apply_settings(self, settings):
        self.applied.append(settings)


@pytest.fixture
def make(tmp_path, tk_root):
    root = tkinter.Toplevel(tk_root)
    root.withdraw()
    clock = [0.0]
    engine = Engine()
    stats = Stats(tmp_path / "t.json")
    stats.add(date.today(), 3600, 360, 4)
    window = Window(root, engine, stats, Settings(), tmp_path / "s.json", player=None,
                    clock=lambda: clock[0])
    yield window, engine, clock, tmp_path / "s.json"
    root.destroy()


def calibrate(window, clock):
    window.start_calibration()
    for _ in range(80):
        clock[0] += 0.25
        window.refresh()


def test_successful_calibration_is_saved_and_applied(make):
    window, engine, clock, path = make
    engine.values = [[0.02] * 20, [0.22] * 20]
    calibrate(window, clock)
    assert load_settings(path).open_ref == pytest.approx(0.22)
    assert engine.applied and not engine.capturing and engine.resumed == 1


def test_failed_calibration_keeps_old_values(make):
    window, engine, clock, path = make
    window.settings.closed_ref, window.settings.open_ref = 0.01, 0.3
    engine.values = [[], []]
    calibrate(window, clock)
    assert (window.settings.closed_ref, window.settings.open_ref) == (0.01, 0.3)
    assert "face" in window.message.get() and not engine.applied


def test_saving_settings_from_form(make):
    window, engine, clock, path = make
    window.delay.set("8")
    window.volume.set(40)
    window.save_form()
    assert load_settings(path).delay_s == 8 and load_settings(path).volume == pytest.approx(0.4)


def test_nonsense_in_form_keeps_previous_value(make):
    window, engine, clock, path = make
    window.delay.set("abc")
    window.repeat.set("1000")
    window.save_form()
    assert load_settings(path).delay_s == 5 and load_settings(path).repeat_s == 60


def test_statistics_show_today(make):
    window = make[0]
    window.refresh_stats()
    assert "4 alarms" in window.today_text.get() and "10 %" in window.today_text.get()


def test_format_duration():
    assert format_duration(7500) == "2 h 05 min"
    assert format_duration(65) == "1 min 05 s"


def test_laptop_settings_saved(make):
    window, engine, clock, path = make
    window.laptop.set(True)
    window.rest.set("99")
    window.save_form()
    assert load_settings(path).laptop_mode is True and load_settings(path).rest_s == 60


def test_minimized_window_does_not_watch(make):
    window, engine = make[0], make[1]
    window.refresh()
    assert engine.watching is False
    window.root.deiconify()
    window.root.update()
    window.refresh()
    assert engine.watching is True
    window.root.iconify()
    window.root.update()
    window.refresh()
    assert engine.watching is False


def test_rest_is_shown(make):
    window, engine = make[0], make[1]
    engine.now_status = replace(engine.now_status, resting=True, openness=None, frame=None)
    window.refresh()
    assert "Power-saving break" in window.state_text.get()


def test_second_calibration_start_is_ignored(make):
    window, engine, clock, path = make
    engine.values = [[0.02] * 20, [0.22] * 20]
    window.start_calibration()
    window.start_calibration()
    for _ in range(80):
        clock[0] += 0.25
        window.refresh()
    assert engine.values == [] and engine.resumed == 1


def test_there_is_no_seat_button_any_more(make):
    window = make[0]

    def texts(widget):
        for child in widget.winfo_children():
            if "text" in child.keys():
                yield str(child.cget("text"))
            yield from texts(child)

    found = list(texts(window.root))
    assert "Calibrate" in found and not any("seat" in text.lower() for text in found)
