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
TSPIN_TABLE = {0: 400, 1: 800, 2: 1200, 3: 1600}


@dataclass
class GameResult:
    pieces: int = 0
    lines: int = 0
    score: int = 0
    tspins: int = 0
    clears: dict = field(default_factory=lambda: {1: 0, 2: 0, 3: 0, 4: 0})


class Game:
    def __init__(self, solver, seed=None, width=10, height=20, preview=5):
        self.solver = solver
        self.board = Board(width, height)
        self.gen = BagRandomizer(seed)
        self.queue = [next(self.gen) for _ in range(preview + 1)]
        self.result = GameResult()
        self.over = False

    @property
    def current(self):
        return self.queue[0]

    def plan(self):
        move = self.solver.best_move(self.board, self.queue[0], self.queue[1])
        if move is None:
            self.over = True
        return move

    def commit(self, move):
        piece = self.queue.pop(0)
        self.queue.append(next(self.gen))
        self.board, lines = apply(self.board, piece, move)
        r = self.result
        r.pieces += 1
        r.lines += lines
        if move.spin:
            r.tspins += 1
            r.score += TSPIN_TABLE[lines]
        else:
            r.score += SCORE_TABLE[lines]
        if lines:
            r.clears[lines] += 1
        return piece, lines

    def step(self):
        move = self.plan()
        if move is None:
            return None
        return (move, *self.commit(move))


def play(solver, seed=None, max_pieces=None, width=10, height=20, on_step=None):
    g = Game(solver, seed, width, height, preview=1)
    while max_pieces is None or g.result.pieces < max_pieces:
        out = g.step()
        if out is None:
            break
        if on_step:
            move, piece, _ = out
            on_step(g.board, piece, move, g.result)
    return g.result
