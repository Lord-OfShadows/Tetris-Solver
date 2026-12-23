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
    w, f = tune(generations=1, population=4, games=1, max_pieces=30, height=10, log=lambda *_: None)
    assert len(w.as_list()) == 6 and f >= 0
