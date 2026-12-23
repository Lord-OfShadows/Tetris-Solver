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
            yield m, b, score(b, piece, m, lines, self._w)

    def best_move(self, board, piece, next_piece=None):
        cands = sorted(self._candidates(board, piece), key=lambda c: c[2], reverse=True)
        if not cands:
            return None
        if not (self.lookahead and next_piece is not None):
            return cands[0][0]
        best, best_score = cands[0][0], float("-inf")
        for m, b, s in cands[:8]:
            follow = max((s2 for _, _, s2 in self._candidates(b, next_piece)), default=-1e9)
            if s + follow > best_score:
                best, best_score = m, s + follow
        return best
