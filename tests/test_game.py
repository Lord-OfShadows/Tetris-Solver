from tetris_solver.game import BagRandomizer, play
from tetris_solver.solver import Solver


def test_bag_has_all_seven():
    g = BagRandomizer(1)
    assert sorted(next(g).name for _ in range(7)) == sorted("IJLOSTZ")


def test_solver_survives():
    r = play(Solver(), seed=0, max_pieces=300)
    assert r.pieces == 300
    assert r.lines > 100


def test_tune_smoke():
    from tetris_solver.tune import tune
    w, q = tune(generations=1, population=3, games=1, pieces=20, lookahead=False, jobs=1, log=lambda *_: None)
    assert len(w.as_list()) == 6 and q.quad_bonus > 0


def test_hold_swaps_pieces():
    from tetris_solver.game import Game
    from tetris_solver.moves import legal_moves
    from dataclasses import replace
    g = Game(Solver(), seed=4)
    first, second, third = g.queue[0], g.queue[1], g.queue[2]
    m = replace(legal_moves(g.board, second)[0], hold=True)
    assert g.piece_for(m) is second
    placed, _ = g.commit(m)
    assert placed is second and g.hold is first and g.queue[0] is third
    m = replace(legal_moves(g.board, first)[0], hold=True)
    placed, _ = g.commit(m)
    assert placed is first and g.hold is third


def test_holds_i_for_quad():
    from tetris_solver import Board, PIECES
    b = Board.from_strings(["." * 10] * 16 + ["#########."] * 4)
    m = Solver().best_play(b, [PIECES["O"], PIECES["S"]], hold=PIECES["I"], can_hold=True)
    assert m.hold
