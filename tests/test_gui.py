import pytest

tk = pytest.importorskip("tkinter")

from tetris_solver import gui  # noqa: E402


def test_window_fits_768_px_screen():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display available")
    try:
        root.winfo_screenheight = lambda: 768
        gui.App(root)
        root.update_idletasks()
        assert root.winfo_reqheight() <= 0.9 * 768
    finally:
        root.destroy()
