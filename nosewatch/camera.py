"""Webcam that retries automatically when it is busy or gone."""

import logging

WIDTH_PROPERTY, HEIGHT_PROPERTY = 3, 4  # cv2.CAP_PROP_FRAME_WIDTH and _HEIGHT
RESOLUTION = {WIDTH_PROPERTY: 1280, HEIGHT_PROPERTY: 720}  # more pixels on the mouth at a distance


def _open_default(index):
    import cv2
    return cv2.VideoCapture(index, cv2.CAP_DSHOW)


class Camera:
    def __init__(self, index: int = 0, opener=None, retry_s: float = 5.0):
        self._index = index
        self._opener = opener or _open_default
        self._retry_s = retry_s
        self._capture = None
        self._next_try = None

    def read(self, now: float):
        if self._capture is None and self._next_try is not None and now < self._next_try:
            return None
        try:
            if self._capture is None:
                self._capture = self._opener(self._index)
                self._request_resolution()
            if self._capture.isOpened():
                ok, frame = self._capture.read()
                if ok:
                    self._next_try = None
                    return frame
        except Exception:
            logging.warning("Camera error", exc_info=True)
        self.release()
        self._next_try = now + self._retry_s
        return None

    def _request_resolution(self) -> None:
        """A camera that cannot do it delivers what it has; that is used as it is."""
        try:
            for key, value in RESOLUTION.items():
                self._capture.set(key, value)
        except Exception:
            logging.warning("Resolution could not be set", exc_info=True)

    def release(self) -> None:
        capture, self._capture = self._capture, None
        self._next_try = None
        if capture is not None:
            try:
                capture.release()
            except Exception:
                logging.warning("Camera could not be released", exc_info=True)
