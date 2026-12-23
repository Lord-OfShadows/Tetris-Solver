import random
from dataclasses import dataclass, field

from .board import Board
from .moves import apply
from .pieces import PIECES


class BagRandomizer:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.bag = []

    def __next__(self):
        if not self.bag:
            self.bag = list(PIECES)
            self.rng.shuffle(self.bag)
        return PIECES[self.bag.pop()]

    def __iter__(self):
        return self


SCORE_TABLE = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


@dataclass
class GameResult:
    pieces: int = 0
    lines: int = 0
    score: int = 0
    clears: dict = field(default_factory=lambda: {1: 0, 2: 0, 3: 0, 4: 0})


def play(solver, seed=None, max_pieces=None, width=10, height=20, on_step=None):
    board = Board(width, height)
    gen = BagRandomizer(seed)
    result = GameResult()
    current, upcoming = next(gen), next(gen)
    while max_pieces is None or result.pieces < max_pieces:
        move = solver.best_move(board, current, upcoming)
        if move is None:
            break
        board, lines = apply(board, current, move)
        result.pieces += 1
        result.lines += lines
        result.score += SCORE_TABLE[lines]
        if lines:
            result.clears[lines] += 1
        if on_step:
            on_step(board, current, move, result)
        current, upcoming = upcoming, next(gen)
    return result
