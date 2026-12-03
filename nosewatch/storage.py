"""Local files: settings and safe reading/writing of JSON."""

import json
import math
import os
import shutil
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from .seat import Seat

FORMER_FOLDER = "Nasenwaechter"
LIMITS = {"delay_s": (2.0, 30.0), "repeat_s": (3.0, 60.0), "volume": (0.0, 1.0), "rest_s": (5.0, 60.0)}


def data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / "Nosewatch"
    if not path.exists():
        path.mkdir(parents=True)
        _take_over(Path(base) / FORMER_FOLDER, path)
    return path


def _take_over(old: Path, new: Path) -> None:
    """Copies settings and statistics of the former German version, so calibration is kept."""
    for name in ("settings.json", "stats.json"):
        if (old / name).is_file():
            shutil.copyfile(old / name, new / name)


def _backup_path(path: Path) -> Path:
    backup, number = path.with_name(path.name + ".bak"), 1
    while backup.exists():
        number += 1
        backup = path.with_name(f"{path.name}.bak.{number}")
    return backup


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("not an object")
        return data
    except FileNotFoundError:
        return {}
    except (ValueError, RecursionError):
        os.replace(path, _backup_path(path))
        return {}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with open(temp, "w", encoding="utf-8") as file:
        file.write(json.dumps(data, indent=2))
        file.flush()
        os.fsync(file.fileno())  # otherwise a power cut can leave an empty file behind
    os.replace(temp, path)


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


@dataclass
class Settings:
    delay_s: float = 5.0
    repeat_s: float = 10.0
    volume: float = 0.8
    sound_path: str | None = None
    closed_ref: float | None = None
    open_ref: float | None = None
    laptop_mode: bool = False
    rest_s: float = 20.0
    seat_x: float | None = None
    seat_y: float | None = None
    seat_w: float | None = None

    @property
    def seat(self) -> Seat | None:
        values = (self.seat_x, self.seat_y, self.seat_w)
        if any(v is None for v in values):
            return None
        if not (0 <= self.seat_x <= 1 and 0 <= self.seat_y <= 1 and 0 < self.seat_w <= 1):
            return None
        return Seat(*values)

    def set_seat(self, seat: Seat) -> None:
        # landmarks can lie just outside the image at its edge; the protection would silently be lost
        self.seat_x, self.seat_y = min(max(seat.x, 0.0), 1.0), min(max(seat.y, 0.0), 1.0)
        self.seat_w = min(seat.width, 1.0)


def load_settings(path: Path) -> Settings:
    data = read_json(path)
    settings = Settings()
    for field in fields(Settings):
        value = data.get(field.name)
        if field.name == "laptop_mode":
            settings.laptop_mode = value is True
        elif field.name == "sound_path":
            if isinstance(value, str):
                settings.sound_path = value
        elif is_number(value):
            low, high = LIMITS.get(field.name, (-math.inf, math.inf))
            setattr(settings, field.name, min(max(value, low), high))
    return settings


def save_settings(path: Path, settings: Settings) -> None:
    write_json(path, asdict(settings))
