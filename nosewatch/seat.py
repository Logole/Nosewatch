"""The remembered seat: where my face is and how big. No facial features."""

import math
from dataclasses import dataclass
from statistics import median

from .measure import FACE_LEFT, FACE_RIGHT

CROP_FACES = 2.5       # crop: this many face widths wide and high
MAX_OFFSET = 0.75      # the centre may be off by this many face widths
SIZE_RANGE = (0.7, 1.5)
EPS = 1e-9


@dataclass(frozen=True)
class Seat:
    x: float       # centre, fraction of the image width
    y: float       # centre, fraction of the image height
    width: float   # face width, fraction of the image width


def face_seat(points, frame_w: int, frame_h: int) -> Seat:
    left, right = points[FACE_LEFT], points[FACE_RIGHT]
    return Seat((left[0] + right[0]) / 2 / frame_w, (left[1] + right[1]) / 2 / frame_h,
                math.dist(left, right) / frame_w)


def crop_box(seat: Seat, frame_w: int, frame_h: int) -> tuple[int, int, int, int]:
    half = CROP_FACES * seat.width * frame_w / 2
    x, y = seat.x * frame_w, seat.y * frame_h
    left = min(max(round(x - half), 0), frame_w - 1)
    top = min(max(round(y - half), 0), frame_h - 1)
    return (left, top, max(min(round(x + half), frame_w), left + 1),
            max(min(round(y + half), frame_h), top + 1))


def pick(faces: list[Seat], seat: Seat | None, frame_w: int, frame_h: int) -> int | None:
    """Which face is mine? Without a remembered seat the largest (nearest) one."""
    if seat is None:
        return max(range(len(faces)), key=lambda i: faces[i].width, default=None)
    best = None
    for index, face in enumerate(faces):
        ratio = face.width / seat.width
        offset = math.hypot((face.x - seat.x) * frame_w, (face.y - seat.y) * frame_h) / (seat.width * frame_w)
        if SIZE_RANGE[0] - EPS <= ratio <= SIZE_RANGE[1] + EPS and offset <= MAX_OFFSET + EPS:
            if best is None or offset < best[0]:
                best = (offset, index)
    return None if best is None else best[1]


def median_seat(seats: list[Seat], minimum: int = 5) -> Seat | None:
    if len(seats) < minimum:
        return None
    return Seat(median(s.x for s in seats), median(s.y for s in seats), median(s.width for s in seats))


def mask(frame, seat: Seat):
    """Copy of the image with everything outside the crop blacked out."""
    import numpy

    left, top, right, bottom = crop_box(seat, frame.shape[1], frame.shape[0])
    result = numpy.zeros_like(frame)
    result[top:bottom, left:right] = frame[top:bottom, left:right]
    return result
