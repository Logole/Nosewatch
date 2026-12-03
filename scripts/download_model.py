"""Downloads the face model from Google once."""

import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nosewatch.face import MODEL_PATH  # noqa: E402

URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
       "face_landmarker/float16/1/face_landmarker.task")
MIN_SIZE = 3_000_000


def main() -> None:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = MODEL_PATH.with_name(MODEL_PATH.name + ".tmp")
    urllib.request.urlretrieve(URL, temp)
    size = temp.stat().st_size
    if size < MIN_SIZE:
        temp.unlink()
        sys.exit(f"Download incomplete ({size} bytes). Please try again.")
    os.replace(temp, MODEL_PATH)
    print(f"Model saved: {MODEL_PATH} ({size} bytes)")


if __name__ == "__main__":
    main()
