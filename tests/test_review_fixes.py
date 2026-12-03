"""Tests for the findings of the final review."""

import math
import os
import random

from nosewatch.engine import INTERVAL_S
from nosewatch.monitor import Config, MouthMonitor, State
from nosewatch.storage import Settings, load_settings, write_json

from test_engine import Setup

CFG = Config(threshold=0.11, movement_step=0.09, wide_limit=0.38)


def talk(trial, base, amp):
    """Model of talking: 3-6 syllables per second, varying pace, a little measurement noise."""
    rng = random.Random(trial)
    monitor = MouthMonitor(CFG)
    rate, phase, t, alarms = rng.uniform(3.0, 6.0), rng.random(), 0.0, 0
    while t < 60:
        rate = min(7.0, max(2.5, rate + rng.gauss(0, 0.05)))
        step = INTERVAL_S + rng.uniform(-0.016, 0.016)
        phase += step * rate
        value = base + amp * abs(math.sin(math.pi * phase)) + rng.gauss(0, 0.01)
        alarms += monitor.update(t, value).new_alarm
        t += step
    return alarms


def test_talking_rarely_alarms():
    for base, amp in ((0.02, 0.20), (0.05, 0.15), (0.08, 0.12)):
        alarms = sum(talk(trial, base, amp) for trial in range(100))
        assert alarms <= 5, (base, amp, alarms)  # at most 5 in 100 minutes of non-stop talking


def test_steady_slightly_open_mouth_with_noise_still_alarms():
    for trial in range(100):
        rng, monitor = random.Random(trial), MouthMonitor(CFG)
        results = [monitor.update(i * INTERVAL_S, 0.15 + rng.gauss(0, 0.01)) for i in range(int(6.2 / INTERVAL_S))]
        assert any(r.new_alarm for r in results), trial


def test_alarm_comes_after_5s_even_right_after_closed_mouth():
    monitor = MouthMonitor(CFG)
    values = [0.02] * 20 + [0.2] * 27
    first = next(i for i, v in enumerate(values) if monitor.update(i * 0.2, v).play_sound)
    assert first == 45


def test_yawn_does_not_alarm():
    monitor = MouthMonitor(CFG)
    values = [0.15] * 3 + [0.55] * 33
    assert not any(monitor.update(i * 0.2, v).play_sound for i, v in enumerate(values))


def test_engine_ignores_yawn_with_calibrated_limit():
    s = Setup()
    s.tracker.value = 0.55
    s.tick(40)
    assert s.player.played == []


def test_slow_measuring_under_load_still_alarms():
    monitor = MouthMonitor(CFG)
    assert any(monitor.update(i * 1.5, 0.2).play_sound for i in range(10))


def test_far_too_slow_measuring_is_shown_as_blind():
    monitor = MouthMonitor(CFG)
    states = [monitor.update(i * 4.0, 0.2).state for i in range(5)]
    assert states[1:] == [State.BLIND] * 4


def test_stalled_engine_does_not_stay_green():
    s = Setup()
    s.tick(3)
    assert s.engine.status().state is State.ACTIVE
    s.now += 10
    assert s.engine.status().state is State.BLIND


def test_data_is_flushed_to_disk_before_replacing(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(os, "fsync", lambda fd: calls.append("fsync"))
    real_replace = os.replace
    monkeypatch.setattr(os, "replace", lambda a, b: (calls.append("replace"), real_replace(a, b)))
    write_json(tmp_path / "s.json", {"a": 1})
    assert calls == ["fsync", "replace"]


def test_second_broken_file_does_not_overwrite_first_backup(tmp_path):
    path = tmp_path / "s.json"
    for content in ("broken1", "broken2"):
        path.write_text(content)
        assert load_settings(path) == Settings()
    backups = sorted(p.read_text() for p in tmp_path.glob("s.json*.bak*"))
    assert backups == ["broken1", "broken2"]
