from tetris_solver import Board, PIECES


def test_rotation_counts():
    counts = {n: len(p.rotations) for n, p in PIECES.items()}
    assert counts == {"I": 2, "O": 1, "T": 4, "S": 2, "Z": 2, "J": 4, "L": 4}


def test_drop_and_clear():
    b = Board(4, 4)
    i = PIECES["I"].rotations[0]
    y = b.drop_y(i, 0)
    assert y == 3
    assert b.place(i, 0, y) == 1
    assert b.rows == [0, 0, 0, 0]


def test_heights():
    b = Board.from_strings(["....", "#...", "#.#.", "####"])
    assert b.column_heights() == [3, 1, 2, 1]


def test_fits_blocked():
    b = Board.from_strings(["....", "....", "....", "####"])
    assert b.drop_y(PIECES["O"].rotations[0], 1) == 1
    assert b.drop_y(PIECES["O"].rotations[0], 3) is None
