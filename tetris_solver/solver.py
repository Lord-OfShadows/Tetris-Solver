from .evaluate import QuadParams, Weights, quad_score, score
from .moves import legal_moves, apply


class Solver:
    """strategy: "quad" keeps the rightmost column open for 4-line clears; "survival" just stays low."""

    def __init__(self, weights=None, lookahead=False, strategy="quad", quad=None):
        self.weights = weights or Weights()
        self.lookahead = lookahead
        self.strategy = strategy
        self.quad = quad or QuadParams()
        self._w = tuple(self.weights.as_list())

    def _scorer(self, board):
        h = max(board.column_heights())
        if self.strategy == "quad" and h < self.quad.danger_height:
            well = board.width - 1
            return lambda b, p, m, l: quad_score(b, p, m, l, self._w, self.quad, well, h)
        return lambda b, p, m, l: score(b, p, m, l, self._w)

    def _candidates(self, board, piece, scorer):
        for m in legal_moves(board, piece):
            b, lines = apply(board, piece, m)
            yield m, b, scorer(b, piece, m, lines)

    def best_move(self, board, piece, next_piece=None):
        scorer = self._scorer(board)
        cands = sorted(self._candidates(board, piece, scorer), key=lambda c: c[2], reverse=True)
        if not cands:
            return None
        if not (self.lookahead and next_piece is not None):
            return cands[0][0]
        best, best_score = cands[0][0], float("-inf")
        for m, b, s in cands[:8]:
            follow = max((s2 for _, _, s2 in self._candidates(b, next_piece, scorer)), default=-1e9)
            if s + follow > best_score:
                best, best_score = m, s + follow
        return best
