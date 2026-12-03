import ctypes

import pytest

from nosewatch.border import Border

NEEDED = 0x20 | 0x80000 | 0x08000000 | 0x80  # TRANSPARENT, LAYERED, NOACTIVATE, TOOLWINDOW


@pytest.fixture
def border(tk_root):
    result = Border(tk_root)
    yield result
    for strip in result.strips:
        strip.destroy()


def styles(strip):
    user32 = ctypes.windll.user32
    return user32.GetWindowLongW(user32.GetParent(strip.winfo_id()), -20)


def alphas(border):
    border.strips[0].update()
    return [float(s.attributes("-alpha")) for s in border.strips]


def test_four_click_through_strips_start_invisible(border):
    assert len(border.strips) == 4 and not border.visible
    assert alphas(border) == [0.0] * 4
    assert all(styles(s) & NEEDED == NEEDED for s in border.strips)


def test_show_and_hide_keep_click_through(border):
    border.set_visible(True)
    assert border.visible and all(a > 0.5 for a in alphas(border))
    assert all(styles(s) & NEEDED == NEEDED for s in border.strips)
    border.set_visible(False)
    assert not border.visible and alphas(border) == [0.0] * 4
    assert all(styles(s) & NEEDED == NEEDED for s in border.strips)


def test_strips_frame_the_main_screen(border, tk_root):
    border.strips[0].update()
    width, height = tk_root.winfo_screenwidth(), tk_root.winfo_screenheight()
    boxes = [(s.winfo_x(), s.winfo_y(), s.winfo_width(), s.winfo_height()) for s in border.strips]
    assert boxes == [(0, 0, width, 10), (0, height - 10, width, 10), (0, 0, 10, height), (width - 10, 0, 10, height)]
