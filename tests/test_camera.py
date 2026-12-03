from nosewatch.camera import Camera


class Fake:
    def __init__(self, ok):
        self.ok, self.released = ok, False

    def isOpened(self):
        return True

    def read(self):
        return (self.ok, "frame" if self.ok else None)

    def release(self):
        self.released = True


def test_failed_camera_is_reopened_after_retry():
    made = [Fake(False), Fake(True)]
    queue = list(made)
    cam = Camera(opener=lambda i: queue.pop(0), retry_s=5)
    assert cam.read(0) is None and made[0].released
    assert cam.read(4) is None and len(queue) == 1
    assert cam.read(5) == "frame"


def test_exception_while_opening_is_retried():
    def boom(i):
        raise OSError("busy")

    cam = Camera(opener=boom, retry_s=5)
    assert cam.read(0) is None
    cam.release()
