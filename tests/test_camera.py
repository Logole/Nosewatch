from nosewatch.camera import HEIGHT_PROPERTY, WIDTH_PROPERTY, Camera


class Fake:
    def __init__(self, ok, settable=True):
        self.ok, self.released, self.settable, self.asked = ok, False, settable, {}

    def set(self, key, value):
        if not self.settable:
            raise RuntimeError("not supported")
        self.asked[key] = value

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


def test_higher_resolution_is_requested_once_per_opening():
    fake = Fake(True)
    cam = Camera(opener=lambda i: fake)
    assert cam.read(0) == "frame"
    assert fake.asked == {WIDTH_PROPERTY: 1280, HEIGHT_PROPERTY: 720}
    fake.asked = {}
    cam.read(1)
    assert fake.asked == {}


def test_camera_that_refuses_the_resolution_still_works():
    cam = Camera(opener=lambda i: Fake(True, settable=False))
    assert cam.read(0) == "frame"
