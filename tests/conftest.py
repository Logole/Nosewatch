import tkinter

import pytest


@pytest.fixture(scope="session")
def tk_root():
    # Only one Tk instance: creating it repeatedly fails now and then on Windows.
    root = tkinter.Tk()
    root.withdraw()
    yield root
    root.destroy()
