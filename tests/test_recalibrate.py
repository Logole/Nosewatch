"""The measurement changed: calibrations of the earlier method must not be used."""

import tkinter

from nosewatch.stats import Stats
from nosewatch.storage import Settings, load_settings, save_settings
from nosewatch.window import CALIBRATE_HINT, Window

from test_window import Engine


def test_old_calibration_is_dropped_but_settings_stay(tmp_path):
    path = tmp_path / "s.json"
    path.write_text('{"delay_s": 7, "closed_ref": 0.01, "open_ref": 0.3, "seat_x": 0.5, "laptop_mode": true}')
    settings = load_settings(path)
    assert (settings.closed_ref, settings.open_ref) == (None, None)
    assert settings.delay_s == 7 and settings.laptop_mode


def test_new_calibration_survives_saving_and_loading(tmp_path):
    path = tmp_path / "s.json"
    save_settings(path, Settings(closed_ref=0.02, open_ref=0.25))
    settings = load_settings(path)
    assert (settings.closed_ref, settings.open_ref) == (0.02, 0.25) and settings.measure_version == 2


def test_window_asks_to_calibrate(tmp_path, tk_root):
    root = tkinter.Toplevel(tk_root)
    root.withdraw()
    try:
        window = Window(root, Engine(), Stats(tmp_path / "t.json"), Settings(), tmp_path / "s.json", player=None)
        assert window.message.get() == CALIBRATE_HINT and "calibrate" in CALIBRATE_HINT
    finally:
        root.destroy()
