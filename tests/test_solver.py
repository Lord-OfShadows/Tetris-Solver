from tetris_solver import Board, PIECES
from tetris_solver.evaluate import holes, row_transitions, col_transitions, wells
from tetris_solver.moves import legal_moves
from tetris_solver.solver import Solver


def test_move_count_empty():
    b = Board()
    assert len(list(legal_moves(b, PIECES["O"]))) == 9
    assert len(list(legal_moves(b, PIECES["I"]))) == 7 + 10
    assert len(list(legal_moves(b, PIECES["T"]))) == 34


def test_features():
    b = Board.from_strings(["....", "#...", ".#..", "##.#"])
    assert holes(b) == 1
    assert wells(b) >= 1
    assert row_transitions(Board(4, 1)) == 2
    assert col_transitions(Board(4, 1)) == 4


def test_solver_fills_line():
    b = Board.from_strings(["....", "....", "....", "###."])
    s = Solver()
    m = s.best_move(b, PIECES["I"])
    assert m.rotation == 1 and m.x == 3
