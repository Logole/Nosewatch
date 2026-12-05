"""Face detection with MediaPipe: camera image in, mouth openness out."""

from pathlib import Path

import numpy

from . import measure as mouth
from .follow import Follower

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "face_landmarker.task"
USED_POINTS = (mouth.LIP_TOP, mouth.LIP_BOTTOM, mouth.MOUTH_LEFT, mouth.MOUTH_RIGHT,
               mouth.NOSE_TIP, mouth.FACE_LEFT, mouth.FACE_RIGHT)
MAX_FACES = 5  # compare all faces so that the nearest one can win


class FaceTracker:
    def __init__(self, model_path: Path):
        import mediapipe as mp
        from mediapipe.tasks import python as tasks
        from mediapipe.tasks.python import vision

        self._mp = mp
        # load as bytes: MediaPipe has trouble with non-ASCII paths otherwise
        model = Path(model_path).read_bytes()
        # Each image on its own: the analysed crop moves, which would confuse MediaPipe's video tracking.
        self._landmarker = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=tasks.BaseOptions(model_asset_buffer=model),
            running_mode=vision.RunningMode.IMAGE, num_faces=MAX_FACES))
        self._follower = Follower()

    def measure(self, frame_bgr, now_s: float) -> float | None:
        """Mouth openness of the followed face, None if there is none or only its profile."""
        height, width = frame_bgr.shape[:2]
        for _ in range(2):  # if a check of the whole image misses the face, look at its crop right away
            left, top, right, bottom = self._follower.box(now_s, width, height)
            found = self._detect(numpy.ascontiguousarray(frame_bgr[top:bottom, left:right]))
            faces = [{i: (x + left, y + top, z) for i, (x, y, z) in points.items()} for points in found]
            index = self._follower.choose(faces, width, height)
            if index is not None:
                return None if mouth.head_turned(faces[index]) else mouth.openness(faces[index])
            if not self._follower.following:
                break
        return None

    def _detect(self, image_bgr) -> list[dict[int, tuple[float, float, float]]]:
        import cv2

        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB,
                               data=cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB))
        return self._points(self._landmarker.detect(image), image_bgr)

    @staticmethod
    def _points(result, image_bgr):
        height, width = image_bgr.shape[:2]
        # MediaPipe gives depth in the same unit as x
        return [{i: (face[i].x * width, face[i].y * height, face[i].z * width) for i in USED_POINTS}
                for face in result.face_landmarks]
