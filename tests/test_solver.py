from tetris_solver import Board, PIECES
from tetris_solver.evaluate import holes, row_transitions, col_transitions, wells
from tetris_solver.moves import legal_moves, apply
from tetris_solver.solver import Solver


def padded(rows, height=20):
    return Board.from_strings(["." * len(rows[0])] * (height - len(rows)) + rows)


def test_move_count_empty():
    b = Board()
    assert len(legal_moves(b, PIECES["O"])) == 9
    assert len(legal_moves(b, PIECES["I"])) == 17
    assert len(legal_moves(b, PIECES["T"])) == 34


def test_features():
    b = Board.from_strings(["....", "#...", ".#..", "##.#"])
    assert holes(b) == 1
    assert wells(b) >= 1
    assert row_transitions(Board(4, 1)) == 2
    assert col_transitions(Board(4, 1)) == 4


def test_tuck_under_overhang():
    b = padded(["......####", "##........"])
    cells = {tuple(PIECES["I"].cells_at(m.rotation, m.x, m.y)) for m in legal_moves(b, PIECES["I"])}
    assert any(all(y == 19 and x >= 6 for x, y in c) for c in cells)


def test_tspin_double():
    b = padded(["...XXXXXXX", "X...XXXXXX", "XX.XXXXXXX"])
    t = PIECES["T"]
    spins = [m for m in legal_moves(b, t) if m.spin]
    assert any(apply(b, t, m)[1] == 2 for m in spins)
    best = Solver().best_move(b, t)
    assert best.spin and apply(b, t, best)[1] == 2
    assert best.path[-1] in ("cw", "ccw")


def replay(board, piece, path):
    r, x, y = piece.spawn(board.width)
    for a in path:
        if a in ("cw", "ccw"):
            nr = (r + (1 if a == "cw" else -1)) % 4
            for kx, ky in piece.kicks[(r, nr)]:
                if board.fits(piece, nr, x + kx, y + ky):
                    r, x, y = nr, x + kx, y + ky
                    break
            else:
                raise AssertionError("rotation failed")
        else:
            dx, dy = {"left": (-1, 0), "right": (1, 0), "down": (0, 1)}[a]
            assert board.fits(piece, r, x + dx, y + dy)
            x, y = x + dx, y + dy
    return r, x, y


def test_paths_replay():
    from tetris_solver.game import Game
    g = Game(Solver(), seed=3)
    for _ in range(150):
        for m in legal_moves(g.board, g.current):
            assert replay(g.board, g.current, m.path) == (m.rotation, m.x, m.y)
        g.step()


def test_quad_strategy_takes_quad_and_keeps_well():
    b = padded(["#########."] * 4)
    m = Solver().best_move(b, PIECES["I"])
    assert apply(b, PIECES["I"], m)[1] == 4
    s = Solver()
    flat = padded(["####...###"])
    m = s.best_move(flat, PIECES["O"])
    cells = PIECES["O"].cells_at(m.rotation, m.x, m.y)
    assert all(x != 9 for x, _ in cells)


def test_survival_strategy_still_available():
    b = padded(["#########."])
    m = Solver(strategy="survival").best_move(b, PIECES["I"])
    assert apply(b, PIECES["I"], m)[1] == 1


def test_fused_features_match():
    import random
    from tetris_solver.evaluate import stack_features
    rng = random.Random(0)
    for _ in range(200):
        rows = [0] * 8 + [rng.getrandbits(10) for _ in range(12)]
        b = Board(10, 20, rows)
        assert stack_features(b) == (row_transitions(b), col_transitions(b), holes(b), wells(b))
        bit = 1 << 9
        mb = Board(10, 20, [r | bit for r in rows])
        assert stack_features(b, bit) == (row_transitions(mb), col_transitions(mb), holes(mb), wells(mb))


def test_matches_reference_search():
    import random
    from tests._reference_moves import legal_moves as reference
    rng = random.Random(1)
    for trial in range(300):
        height = rng.randint(0, 14)
        rows = [0] * (20 - height) + [rng.getrandbits(10) & ~(1 << rng.randrange(10)) for _ in range(height)]
        b = Board(10, 20, rows)
        for piece in PIECES.values():
            def summary(moves):
                return sorted((tuple(sorted(piece.cells_at(m.rotation, m.x, m.y))), m.spin) for m in moves)
            new, old = legal_moves(b, piece), reference(b, piece)
            assert summary(new) == summary(old), (trial, piece.name)
            for m in new:
                assert replay(b, piece, m.path) == (m.rotation, m.x, m.y)
