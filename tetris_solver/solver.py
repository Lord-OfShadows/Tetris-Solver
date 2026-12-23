from .evaluate import Weights, score
from .moves import legal_moves, apply


class Solver:
    def __init__(self, weights=None, lookahead=False):
        self.weights = weights or Weights()
        self.lookahead = lookahead
        self._w = tuple(self.weights.as_list())

    def _candidates(self, board, piece):
        for m in legal_moves(board, piece):
            b, lines = apply(board, piece, m)
            yield m, b, score(b, piece.rotations[m.rotation], m, lines, self._w)

    def best_move(self, board, piece, next_piece=None):
        best, best_score = None, float("-inf")
        for m, b, s in self._candidates(board, piece):
            if self.lookahead and next_piece is not None:
                follow = max((s2 for _, _, s2 in self._candidates(b, next_piece)), default=float("-inf"))
                s = s + follow
            if s > best_score:
                best, best_score = m, s
        return best
