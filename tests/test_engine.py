import threading
from datetime import date

from nosewatch.engine import Engine
from nosewatch.monitor import State
from nosewatch.seat import Seat
from nosewatch.storage import Settings


class Camera:
    frame = "frame"

    def __init__(self):
        self.reads, self.released = 0, False

    def read(self, now):
        self.reads += 1
        self.released = False
        return self.frame

    def release(self):
        self.released = True


class Tracker:
    value = 0.2
    fail = False

    found = Seat(0.5, 0.5, 0.2)

    def __init__(self):
        self.times, self.seats, self.scans = [], [], 0

    def scan(self, frame, t_ms):
        self.times.append(t_ms)
        self.scans += 1
        return self.value, self.found

    def measure(self, frame, t_ms, seat=None):
        self.seats.append(seat)
        self.times.append(t_ms)
        if self.fail:
            self.fail = False
            raise RuntimeError("broken")
        return self.value


class Player:
    def __init__(self):
        self.played = []

    def play(self, data):
        self.played.append(data)


class Stats:
    def __init__(self):
        self.alarms, self.open_s, self.saved = 0, 0.0, 0

    def add(self, day, monitored_s, open_s, alarms):
        self.alarms += alarms
        self.open_s += open_s

    def save(self):
        self.saved += 1


class Setup:
    def __init__(self):
        self.now = 0.0
        self.camera, self.tracker, self.player, self.stats = Camera(), Tracker(), Player(), Stats()
        self.engine = Engine(self.camera, self.tracker, self.player, self.stats, Settings(),
                             clock=lambda: self.now, today=lambda: date(2026, 12, 3),
                             load_sound=lambda path, volume: b"tone")

    def tick(self, n=1):
        for _ in range(n):
            self.now += 0.25
            status = self.engine.step()
        return status


def test_open_mouth_plays_sound_and_records_alarm():
    s = Setup()
    s.tick(21)
    assert s.player.played == [b"tone"]
    assert s.stats.alarms == 1 and s.stats.open_s == 5.0


def test_pause_releases_camera_and_resumes_by_itself():
    s = Setup()
    s.engine.pause(900)
    assert s.tick(5).state is State.PAUSED
    assert s.camera.released and s.camera.reads == 0
    s.now += 900
    assert s.engine.step().state is State.ACTIVE


def test_pause_clears_running_count():
    s = Setup()
    s.tick(19)
    s.engine.pause(None)
    s.engine.resume()
    s.tick(5)
    assert s.player.played == []


def test_no_frame_is_blind():
    s = Setup()
    s.camera.frame = None
    assert s.tick().state is State.BLIND


def test_tracker_error_does_not_stop_engine():
    s = Setup()
    s.tracker.fail = True
    assert s.tick().state is State.BLIND
    assert s.tick().state is State.ACTIVE


def test_capture_collects_without_alarm():
    s = Setup()
    s.engine.begin_capture()
    s.tick(40)
    assert s.player.played == [] and s.stats.open_s == 0
    assert len(s.engine.end_capture()) == 40


def test_tracker_timestamps_strictly_increase_even_if_clock_stands():
    s = Setup()
    s.engine.step()
    s.engine.step()
    assert s.tracker.times[1] > s.tracker.times[0]


def test_new_settings_change_delay():
    s = Setup()
    s.engine.apply_settings(Settings(delay_s=2))
    s.tick(9)
    assert len(s.player.played) == 1


def test_run_saves_stats_and_releases_camera_on_stop():
    s = Setup()
    stop = threading.Event()
    stop.set()
    s.engine.run(stop)
    assert s.stats.saved == 1 and s.camera.released
