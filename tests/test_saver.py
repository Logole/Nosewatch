from nosewatch.saver import Rhythm
from nosewatch.storage import load_settings


def run(r, until, hold=lambda t: False, rest=20):
    return [r.camera_wanted(float(t), rest, hold(t)) for t in range(until)]


def test_12s_on_20s_off():
    on = run(Rhythm(), 65)
    assert on == [True] * 12 + [False] * 20 + [True] * 12 + [False] * 20 + [True]


def test_hold_keeps_camera_on_then_rests():
    on = run(Rhythm(), 25, hold=lambda t: t < 18)
    assert on[:18] == [True] * 18 and on[18] is False


def test_hold_ends_a_rest_immediately():
    r = Rhythm()
    run(r, 15)
    assert r.camera_wanted(15.0, 20, True)


def test_long_standby_starts_a_fresh_window():
    r = Rhythm()
    run(r, 15)
    assert r.camera_wanted(3600.0, 20, False) and r.camera_wanted(3611.0, 20, False)


def test_standby_inside_a_window_starts_a_fresh_window():
    r = Rhythm()
    run(r, 5)
    assert r.camera_wanted(3600.0, 20, False) and r.camera_wanted(3611.0, 20, False)


def test_settings(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"laptop_mode": true, "rest_s": 1}')
    assert load_settings(p).laptop_mode is True and load_settings(p).rest_s == 5
    p.write_text('{"laptop_mode": "yes"}')
    assert load_settings(p).laptop_mode is False
