"""Power saving: decides when the camera should run."""

STANDBY_GAP_S = 5.0


class Rhythm:
    def __init__(self, active_s: float = 12.0):
        self._active_s = active_s
        self.reset()

    def reset(self) -> None:
        """The next call starts a fresh section."""
        self._start = None
        self._rest_until = None
        self._last = None

    def camera_wanted(self, now: float, rest_s: float, hold: bool) -> bool:
        if self._last is not None and now - self._last > STANDBY_GAP_S:
            self.reset()
        self._last = now
        if self._rest_until is not None:
            if now < self._rest_until and not hold:
                return False
            self._rest_until = self._start = None
        if self._start is None:
            self._start = now
        if hold or now - self._start < self._active_s:
            return True
        self._rest_until = now + rest_s
        return False
