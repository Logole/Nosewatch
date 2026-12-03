"""Face detection with MediaPipe: camera image in, mouth openness out."""

from pathlib import Path

import numpy

from . import measure as mouth
from .seat import Seat, crop_box, face_seat, pick

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "face_landmarker.task"
USED_POINTS = (mouth.LIP_TOP, mouth.LIP_BOTTOM, mouth.MOUTH_LEFT, mouth.MOUTH_RIGHT,
               mouth.NOSE_TIP, mouth.FACE_LEFT, mouth.FACE_RIGHT)
MAX_FACES = 2  # so that a second face in the crop does not push mine out
SCAN_FACES = 5  # compare all faces while capturing so that the nearest one really wins


class FaceTracker:
    def __init__(self, model_path: Path):
        import mediapipe as mp
        from mediapipe.tasks import python as tasks
        from mediapipe.tasks.python import vision

        self._mp = mp
        # load as bytes: MediaPipe has trouble with non-ASCII paths otherwise
        model = Path(model_path).read_bytes()

        def create(mode, faces):
            return vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                base_options=tasks.BaseOptions(model_asset_buffer=model), running_mode=mode, num_faces=faces))

        self._landmarker = create(vision.RunningMode.VIDEO, MAX_FACES)
        # No tracking here: while capturing it would stick to two bystanders and never see me.
        self._scanner = create(vision.RunningMode.IMAGE, SCAN_FACES)

    def measure(self, frame_bgr, t_ms: int, seat: Seat | None = None) -> float | None:
        """Mouth openness of my face. With a remembered seat only the crop around it is analysed."""
        height, width = frame_bgr.shape[:2]
        left = top = 0
        image = frame_bgr
        if seat is not None:
            left, top, right, bottom = crop_box(seat, width, height)
            image = numpy.ascontiguousarray(frame_bgr[top:bottom, left:right])
        faces = [{i: (x + left, y + top) for i, (x, y) in points.items()}
                 for points in self._detect(image, t_ms)]
        index = pick([face_seat(p, width, height) for p in faces], seat, width, height)
        return None if index is None else self._openness(faces[index])

    def scan(self, frame_bgr, t_ms: int) -> tuple[float | None, Seat | None]:
        """For capturing: whole image, largest (nearest) face and its seat."""
        height, width = frame_bgr.shape[:2]
        faces = self._detect_fresh(frame_bgr)
        seats = [face_seat(p, width, height) for p in faces]
        index = pick(seats, None, width, height)
        if index is None:
            return None, None
        return self._openness(faces[index]), seats[index]

    @staticmethod
    def _openness(points):
        return None if mouth.head_turned(points) else mouth.openness(points)

    def _detect(self, image_bgr, t_ms: int) -> list[dict[int, tuple[float, float]]]:
        return self._points(self._landmarker.detect_for_video(self._image(image_bgr), t_ms), image_bgr)

    def _detect_fresh(self, image_bgr) -> list[dict[int, tuple[float, float]]]:
        return self._points(self._scanner.detect(self._image(image_bgr)), image_bgr)

    def _image(self, image_bgr):
        import cv2

        return self._mp.Image(image_format=self._mp.ImageFormat.SRGB,
                              data=cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB))

    @staticmethod
    def _points(result, image_bgr):
        height, width = image_bgr.shape[:2]
        return [{i: (face[i].x * width, face[i].y * height) for i in USED_POINTS}
                for face in result.face_landmarks]
