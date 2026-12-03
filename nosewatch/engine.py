"""Connects camera, face detection, detection logic, sound and statistics."""

import logging
import threading
import time
from dataclasses import dataclass, replace
from datetime import date

from . import calibration, sound
from .monitor import Config, MouthMonitor, State
from .saver import Rhythm
from .seat import Seat, median_seat
from .storage import Settings

INTERVAL_S = 0.14  # at 0.2 s fast syllables look like a mouth that is calmly open
SAVE_EVERY_S = 60.0
STALE_AFTER_S = 3.0
REST_POLL_S = 0.5


@dataclass(frozen=True)
class Status:
    state: State
    openness: float | None = None
    mouth_open: bool = False
    open_for_s: float = 0.0
    frame: object | None = None
    paused_until: float | None = None
    reminder: bool = False  # laptop mode: show the red frame
    resting: bool = False   # laptop mode: camera is taking a break
    capturing: bool = False  # capture in progress, the whole image is analysed


def make_config(settings: Settings) -> Config:
    if settings.closed_ref is None or settings.open_ref is None:
        reference = calibration.DEFAULT
    else:
        reference = calibration.Calibration(settings.closed_ref, settings.open_ref)
    return Config(reference.threshold, reference.movement_step, settings.delay_s, settings.repeat_s,
                  reference.wide_limit)


class Engine:
    def __init__(self, camera, tracker, player, stats, settings: Settings,
                 clock=time.monotonic, today=date.today, load_sound=sound.load_alarm):
        self._camera, self._tracker, self._player, self._stats = camera, tracker, player, stats
        self._clock, self._today, self._load_sound = clock, today, load_sound
        self._lock = threading.Lock()
        self._monitor = MouthMonitor(make_config(settings))
        self._alarm = load_sound(settings.sound_path, settings.volume)
        self._paused = False
        self._paused_until = None
        self._capture = None
        self._capture_seats, self._last_seats = [], []
        self._seat = settings.seat
        self._laptop, self._rest_s = settings.laptop_mode, settings.rest_s
        self._rhythm = Rhythm()
        self._watching = False
        self._saw_something = False
        self._start = clock()
        self._last_ms = -1
        self._status = Status(State.BLIND)
        self._updated = self._start

    # Only the engine thread calls this; camera and detection run without the lock
    # so that the user interface does not freeze meanwhile.
    def step(self) -> Status:
        now = self._clock()
        with self._lock:
            if self._paused and self._paused_until is not None and now >= self._paused_until:
                self._paused, self._paused_until = False, None
            paused = self._paused
        if paused:
            self._camera.release()
            return self._publish_paused()
        rest = self._rest_if_due(now)
        if rest is not None:
            self._camera.release()
            return rest

        with self._lock:
            scanning, seat = self._capture is not None, self._seat

        frame = value = found = None
        try:
            frame = self._camera.read(now)
            if frame is not None:
                self._last_ms = max(int((now - self._start) * 1000), self._last_ms + 1)
                if scanning:
                    value, found = self._tracker.scan(frame, self._last_ms)
                else:
                    value = self._tracker.measure(frame, self._last_ms, seat)
        except Exception:
            logging.exception("Measurement failed")

        with self._lock:
            self._updated = self._clock()
            self._saw_something = self._saw_something or value is not None
            if self._paused:
                self._status = Status(State.PAUSED, paused_until=self._paused_until)
            elif self._capture is not None:
                if scanning and value is not None:
                    self._capture.append(value)
                if found is not None:
                    self._capture_seats.append(found)
                self._monitor.reset()
                state = State.BLIND if value is None else State.ACTIVE
                self._status = Status(state, value, frame=frame, capturing=True)
            else:
                result = self._monitor.update(now, value)
                if result.play_sound and not self._laptop:
                    self._player.play(self._alarm)
                if result.monitored_delta_s or result.open_delta_s or result.new_alarm:
                    self._stats.add(self._today(), result.monitored_delta_s,
                                    result.open_delta_s, int(result.new_alarm))
                self._status = Status(result.state, value, result.mouth_open, result.open_for_s, frame,
                                      reminder=self._laptop and result.alarmed)
            return self._status

    def _rest_if_due(self, now: float) -> Status | None:
        """In laptop mode returns the resting status while the camera should be off."""
        with self._lock:
            if not self._laptop:
                return None
            hold = self._capture is not None or self._watching or self._status.mouth_open
            if self._rhythm.camera_wanted(now, self._rest_s, hold):
                if self._status.resting:
                    self._saw_something = False
                return None
            self._monitor.reset()
            self._updated = now
            state = State.ACTIVE if self._saw_something else State.BLIND
            self._status = Status(state, resting=True)
            return self._status

    def _publish_paused(self) -> Status:
        with self._lock:
            self._status = Status(State.PAUSED, paused_until=self._paused_until)
            return self._status

    def run(self, stop: threading.Event) -> None:
        last_save = self._clock()
        try:
            while not stop.is_set():
                started = self._clock()
                try:
                    self.step()
                except Exception:
                    logging.exception("Error while monitoring")
                if started - last_save >= SAVE_EVERY_S:
                    self._save()
                    last_save = started
                interval = REST_POLL_S if self.status().resting else INTERVAL_S
                stop.wait(max(0.0, interval - (self._clock() - started)))
        finally:
            self._save()
            self._camera.release()

    def _save(self) -> None:
        try:
            self._stats.save()
        except OSError:
            logging.exception("Statistics could not be saved")

    def status(self) -> Status:
        with self._lock:
            # If the camera hangs, the icon must not stay green.
            if self._status.state is not State.PAUSED and self._clock() - self._updated > STALE_AFTER_S:
                return Status(State.BLIND)
            return self._status

    def pause(self, seconds: float | None) -> None:
        with self._lock:
            self._paused = True
            self._paused_until = None if seconds is None else self._clock() + seconds
            self._monitor.reset()
            self._new_window()
            self._status = Status(State.PAUSED, paused_until=self._paused_until)

    def resume(self) -> None:
        with self._lock:
            self._paused, self._paused_until = False, None
            self._monitor.reset()
            self._new_window()

    def apply_settings(self, settings: Settings) -> None:
        alarm = self._load_sound(settings.sound_path, settings.volume)
        with self._lock:
            self._alarm = alarm
            self._monitor.config = make_config(settings)
            self._seat = settings.seat
            self._monitor.reset()
            self._laptop, self._rest_s = settings.laptop_mode, settings.rest_s
            self._new_window()
            self._status = replace(self._status, reminder=False, resting=False, mouth_open=False)

    def _new_window(self) -> None:
        """Fresh section; what earlier sections saw no longer counts."""
        self._rhythm.reset()
        self._saw_something = False

    def set_watching(self, watching: bool) -> None:
        """The camera stays on while somebody is looking at the window."""
        with self._lock:
            self._watching = watching

    def begin_capture(self) -> None:
        with self._lock:
            self._capture, self._capture_seats = [], []

    def end_capture(self) -> list[float]:
        with self._lock:
            values, self._capture = self._capture or [], None
            self._last_seats = self._capture_seats
            return values

    def captured_seat(self) -> Seat | None:
        """The seat seen during the last capture."""
        with self._lock:
            return median_seat(self._last_seats)
