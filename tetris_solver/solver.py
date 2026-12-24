from dataclasses import replace

from .evaluate import QuadParams, Weights, quad_score, score
from .moves import legal_moves, apply


class Solver:
    """strategy: "quad" keeps the rightmost column open for 4-line clears; "survival" just stays low."""

    def __init__(self, weights=None, lookahead=False, strategy="quad", quad=None, beam=3):
        self.weights = weights or Weights()
        self.lookahead = lookahead
        self.strategy = strategy
        self.quad = quad or QuadParams()
        self.beam = beam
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
        return self.best_play(board, [piece] + ([next_piece] if next_piece else []))

    def best_play(self, board, queue, hold=None, can_hold=False):
        """queue[0] is the current piece. Returns the best Move; move.hold means swap with the hold slot first."""
        scorer = self._scorer(board)
        options = [(queue[0], False, queue[1:2], hold)]
        if can_hold:
            if hold is not None:
                options.append((hold, True, queue[1:2], queue[0]))
            elif len(queue) > 1:
                options.append((queue[1], True, queue[2:3], queue[0]))
        best, best_score = None, float("-inf")
        for piece, used_hold, upcoming, held in options:
            cands = sorted(self._candidates(board, piece, scorer), key=lambda c: c[2], reverse=True)
            if not cands:
                continue
            if self.lookahead and upcoming:
                followers = upcoming + ([held] if can_hold and held is not None else [])
                scored = []
                for m, b, s in cands[:self.beam]:
                    follow = max((s2 for p in followers for _, _, s2 in self._candidates(b, p, scorer)),
                                 default=-1e9)
                    scored.append((s + follow, m))
                total, m = max(scored, key=lambda t: t[0])
            else:
                total, m = cands[0][2], cands[0][0]
            if total > best_score:
                best, best_score = (replace(m, hold=True) if used_hold else m), total
        return best
