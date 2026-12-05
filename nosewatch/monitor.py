"""Detection logic: measurements and time in, alarm yes/no out."""

from collections import deque
from dataclasses import dataclass
from enum import Enum

MAX_GAP_S = 3.0  # slower measuring (a game at full load) still counts
BLIND_RESET_S = 3.0
CLOSE_SAMPLES = 2
MOVE_WINDOW = 21  # about 3 s at engine.INTERVAL_S
MOVE_SWINGS = 3
SWING_FACTOR = 0.6
DIP_FACTOR = 0.25 # a syllable closes the mouth below threshold + this many movement steps
EPS = 1e-6


class State(Enum):
    ACTIVE = "active"
    ALARM = "alarm"
    BLIND = "blind"
    PAUSED = "paused"


@dataclass(frozen=True)
class Config:
    threshold: float
    movement_step: float
    delay_s: float = 5.0
    repeat_s: float = 10.0
    wide_limit: float = float("inf")  # open wider than this: yawning or eating


@dataclass(frozen=True)
class Result:
    state: State
    mouth_open: bool
    open_for_s: float
    play_sound: bool
    monitored_delta_s: float
    open_delta_s: float
    new_alarm: bool
    alarmed: bool = False  # alarm phase is running, also during a short dropout


def count_swings(values, step: float, dip_below: float = float("inf")) -> int:
    """Counts clear changes of direction. Opening once: 1, one outlier: 2, talking: many.

    A move counts only if its low end is below dip_below: far from the camera an open mouth jitters
    without closing, which is not talking.
    """
    swings = direction = 0
    low = high = None
    for value in values:
        low = value if low is None else min(low, value)
        high = value if high is None else max(high, value)
        if direction <= 0 and value - low > step and low < dip_below:
            direction, swings, high = 1, swings + 1, value
        elif direction >= 0 and high - value > step and value < dip_below:
            direction, swings, low = -1, swings + 1, value
        elif direction > 0:
            low = value
        elif direction < 0:
            high = value
    return swings


class MouthMonitor:
    def __init__(self, config: Config):
        self.config = config
        self.reset()

    def reset(self) -> None:
        self._prev_t = None
        self._prev_visible = False
        self._blind_since = None
        self._window = deque(maxlen=MOVE_WINDOW)
        self._end_episode()

    def _end_episode(self) -> None:
        self._open = False
        self._open_for = 0.0
        self._alarmed = False
        self._closed_streak = 0
        self._next_sound = 0.0

    def update(self, t: float, openness: float | None) -> Result:
        dt = 0.0 if self._prev_t is None else t - self._prev_t
        if dt > MAX_GAP_S + EPS:
            # standby or far too slow measuring: start over and visibly report "can't see you"
            self.reset()
            self._prev_t = t
            return self._result(State.BLIND)
        self._prev_t = t

        if openness is None:
            if self._blind_since is None:
                self._blind_since = t
            elif t - self._blind_since > BLIND_RESET_S + EPS:
                self._end_episode()
            self._prev_visible = False
            self._window.clear()
            return self._result(State.BLIND)

        step = dt if self._prev_visible else 0.0
        self._prev_visible = True
        self._blind_since = None

        if self._is_talking(openness):
            self._end_episode()
            return self._result(State.ACTIVE, monitored=step)

        is_open = self.config.threshold < openness <= self.config.wide_limit
        if is_open:
            self._closed_streak = 0
            if self._open:
                self._open_for += step
            self._open = True
        elif self._open:
            self._closed_streak += 1
            if self._closed_streak >= CLOSE_SAMPLES:
                self._end_episode()
            else:
                self._open_for += step

        play = new_alarm = False
        open_delta = 0.0
        if self._alarmed:
            open_delta = step
            if is_open and self._open_for >= self._next_sound - EPS:
                play = True
                self._next_sound += self.config.repeat_s
        elif is_open and self._open_for >= self.config.delay_s - EPS:
            self._alarmed = play = new_alarm = True
            open_delta = self._open_for
            self._next_sound = self._open_for + self.config.repeat_s

        return self._result(
            State.ALARM if self._alarmed else State.ACTIVE,
            play=play, monitored=step, open_delta=open_delta, new_alarm=new_alarm,
        )

    def _is_talking(self, openness: float) -> bool:
        self._window.append(openness)
        dip = self.config.threshold + self.config.movement_step * DIP_FACTOR
        return count_swings(self._window, self.config.movement_step * SWING_FACTOR, dip) >= MOVE_SWINGS

    def _result(self, state, play=False, monitored=0.0, open_delta=0.0, new_alarm=False) -> Result:
        return Result(state, self._open, self._open_for, play, monitored, open_delta, new_alarm, self._alarmed)
