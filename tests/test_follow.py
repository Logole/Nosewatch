from nosewatch.follow import Follower

W, H = 1920, 1080


def face(cx, cy, width):
    return {234: (cx - width / 2, cy, 0), 454: (cx + width / 2, cy, 0)}


def found(*faces, now=0.0):
    follower = Follower()
    follower.box(now, W, H)
    follower.choose(list(faces), W, H)
    return follower


def test_without_face_whole_image_and_four_corners_take_turns():
    follower = Follower()
    boxes = []
    for i in range(6):
        boxes.append(follower.box(i, W, H))
        assert follower.choose([], W, H) is None
    assert boxes[0] == boxes[5] == (0, 0, W, H)
    assert boxes[1:5] == [(0, 0, 1152, 648), (768, 0, W, 648), (0, 432, 1152, H), (768, 432, W, H)]


def test_widest_face_is_taken_first():
    assert Follower().choose([face(300, 500, 100), face(900, 500, 200)], W, H) == 1


def test_crop_follows_the_face():
    follower = found(face(900, 500, 200))
    assert follower.box(0.1, W, H) == (650, 250, 1150, 750)
    follower.choose([face(960, 500, 200)], W, H)
    assert follower.box(0.2, W, H) == (710, 250, 1210, 750)


def test_crop_stays_inside_image_and_has_a_minimum_size():
    assert found(face(5, 1078, 200)).box(0.1, W, H) == (0, 828, 255, H)
    assert found(face(900, 500, 10)).box(0.1, W, H) == (860, 460, 940, 540)
    left, top, right, bottom = found(face(-80, 1200, 100)).box(0.1, W, H)
    assert 0 <= left < right <= W and 0 <= top < bottom <= H


def test_other_resolution_keeps_the_place():
    follower = found(face(960, 540, 192))
    assert follower.box(0.1, 640, 360) == (240, 100, 400, 260)


def test_similar_faces_do_not_make_it_jump():
    follower = found(face(600, 500, 200))
    follower.box(0.1, W, H)
    assert follower.choose([face(900, 500, 240), face(610, 500, 200)], W, H) == 1


def test_clearly_nearer_face_takes_over():
    follower = found(face(600, 500, 200))
    follower.box(0.1, W, H)
    assert follower.choose([face(600, 500, 200), face(1500, 500, 260)], W, H) == 1


def test_whole_image_is_checked_every_five_seconds():
    follower = found(face(900, 500, 200))
    assert follower.box(4.9, W, H) != (0, 0, W, H)
    follower.choose([face(900, 500, 200)], W, H)
    assert follower.box(5.0, W, H) == (0, 0, W, H)
    follower.choose([face(900, 500, 200)], W, H)
    assert follower.box(5.1, W, H) != (0, 0, W, H)


def test_check_that_misses_my_small_face_keeps_it():
    follower = found(face(900, 500, 40))
    follower.box(5.0, W, H)
    assert follower.choose([face(200, 200, 44)], W, H) is None  # only a neighbour of similar size
    assert follower.following
    assert follower.box(5.0, W, H) == (850, 450, 950, 550)


def test_face_missing_in_its_crop_is_searched_again_from_the_whole_image():
    follower = found(face(900, 500, 200))
    follower.box(0.1, W, H)
    assert follower.choose([], W, H) is None and not follower.following
    assert follower.box(0.2, W, H) == (0, 0, W, H)
