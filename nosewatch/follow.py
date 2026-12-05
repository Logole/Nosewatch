"""Which part of the image to analyse and which face to measure: follow the face, search when it is gone."""

import math

from .measure import FACE_LEFT, FACE_RIGHT

CROP_FACES = 2.5     # crop: this many face widths wide and high
MIN_CROP = 80        # pixels
TILE = 0.6           # size of a search tile, fraction of the image
CHECK_EVERY_S = 5.0  # look at the whole image for a clearly nearer face
SWITCH = 1.3         # another face takes over only if it is this much wider
NEAR = 1.0           # the same face is at most this many face widths away
EPS = 1e-9


def _place(points, frame_w, frame_h):
    left, right = points[FACE_LEFT], points[FACE_RIGHT]
    return (left[0] + right[0]) / 2, (left[1] + right[1]) / 2, math.dist(left[:2], right[:2])


class Follower:
    def __init__(self):
        self._face = None  # centre x, centre y, width as fractions: survives a change of resolution
        self._tile = 0
        self._now = self._next_check = 0.0
        self._checking = False

    @property
    def following(self) -> bool:
        return self._face is not None

    def box(self, now_s: float, frame_w: int, frame_h: int) -> tuple[int, int, int, int]:
        """Left, top, right, bottom of the part to analyse next."""
        self._now = now_s
        self._checking = False
        whole = (0, 0, frame_w, frame_h)
        if self._face is None:
            w, h = int(frame_w * TILE), int(frame_h * TILE)
            tiles = [whole] + [(x, y, x + w, y + h) for y in (0, frame_h - h) for x in (0, frame_w - w)]
            self._tile += 1
            return tiles[(self._tile - 1) % len(tiles)]
        if now_s >= self._next_check - EPS:
            self._next_check = now_s + CHECK_EVERY_S
            self._checking = True
            return whole
        x, y, width = self._face
        x, y = min(max(x, 0.0), 1.0) * frame_w, min(max(y, 0.0), 1.0) * frame_h
        half = max(CROP_FACES * width * frame_w, MIN_CROP) / 2
        left = min(max(round(x - half), 0), frame_w - 1)
        top = min(max(round(y - half), 0), frame_h - 1)
        return (left, top, max(min(round(x + half), frame_w), left + 1),
                max(min(round(y + half), frame_h), top + 1))

    def choose(self, faces, frame_w: int, frame_h: int) -> int | None:
        """Index of the face to measure; faces are landmarks in pixels of the whole image."""
        places = [_place(points, frame_w, frame_h) for points in faces]
        indices = range(len(places))
        if self._face is None:
            index = max(indices, key=lambda i: places[i][2], default=None)
            if index is None:
                return None
            self._next_check = self._now + CHECK_EVERY_S
        else:
            x, y, width = self._face[0] * frame_w, self._face[1] * frame_h, self._face[2] * frame_w
            offsets = [math.hypot(px - x, py - y) for px, py, _ in places]
            index = min((i for i in indices if offsets[i] <= NEAR * width), key=offsets.__getitem__, default=None)
            mine = width if index is None else places[index][2]
            widest = max(indices, key=lambda i: places[i][2], default=None)
            if widest is not None and places[widest][2] >= SWITCH * mine - EPS:
                index = widest
            if index is None:
                # the whole image is too coarse for a small face: only its own crop decides that it is gone
                if not self._checking:
                    self._face, self._tile = None, 0
                return None
        px, py, width = places[index]
        self._face = (px / frame_w, py / frame_h, width / frame_w)
        return index
