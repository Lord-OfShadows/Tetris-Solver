from tetris_solver import Board, PIECES


def test_distinct_shapes():
    counts = {n: len({s.shape for s in p.states}) for n, p in PIECES.items()}
    assert counts == {"I": 2, "O": 1, "T": 4, "S": 2, "Z": 2, "J": 4, "L": 4}


def test_spawn_fits_top():
    for p in PIECES.values():
        r, x, y = p.spawn(10)
        assert y + p.states[0].miny == 0


def test_place_and_clear():
    b = Board(4, 4)
    i = PIECES["I"]
    assert b.fits(i, 0, 0, 2)
    assert not b.fits(i, 0, 0, 3)
    assert b.place(i, 0, 0, 2) == 1
    assert b.rows == [0, 0, 0, 0]


def test_heights():
    b = Board.from_strings(["....", "#...", "#.#.", "####"])
    assert b.column_heights() == [3, 1, 2, 1]
