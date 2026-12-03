"""Daily statistics."""

import threading
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from .storage import is_number, read_json, write_json

KEYS = ("monitored_s", "open_s", "alarms")


@dataclass(frozen=True)
class Day:
    date: date
    monitored_s: float = 0.0
    open_s: float = 0.0
    alarms: int = 0

    @property
    def share(self) -> float:
        return min(self.open_s / self.monitored_s, 1.0) if self.monitored_s > 0 else 0.0


class Stats:
    def __init__(self, path: Path):
        self._path = path
        self._lock = threading.Lock()
        days = read_json(path).get("days")
        self._days = {
            key: {k: entry[k] for k in KEYS}
            for key, entry in (days.items() if isinstance(days, dict) else ())
            if isinstance(entry, dict) and all(is_number(entry.get(k)) for k in KEYS)
        }

    def add(self, day: date, monitored_s: float, open_s: float, alarms: int) -> None:
        with self._lock:
            entry = self._days.setdefault(day.isoformat(), dict.fromkeys(KEYS, 0))
            for key, value in zip(KEYS, (monitored_s, open_s, alarms)):
                entry[key] += value

    def last_days(self, today: date, n: int = 30) -> list[Day]:
        with self._lock:
            dates = [today - timedelta(days=offset) for offset in range(n - 1, -1, -1)]
            return [Day(d, **self._days.get(d.isoformat(), {})) for d in dates]

    def save(self) -> None:
        with self._lock:
            write_json(self._path, {"days": self._days})
