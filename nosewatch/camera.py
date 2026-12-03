"""Webcam that retries automatically when it is busy or gone."""

import logging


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

    def release(self) -> None:
        capture, self._capture = self._capture, None
        self._next_try = None
        if capture is not None:
            try:
                capture.release()
            except Exception:
                logging.warning("Camera could not be released", exc_info=True)
