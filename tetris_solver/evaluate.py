from dataclasses import dataclass, astuple


@dataclass
class Weights:
    landing_height: float = -4.500158825082766
    rows_cleared: float = 3.4181268101392694
    row_transitions: float = -3.2178882868487753
    col_transitions: float = -9.348695305445199
    holes: float = -7.899265427351652
    wells: float = -3.3855972247263626

    def as_list(self):
        return list(astuple(self))

    @classmethod
    def from_list(cls, values):
        return cls(*values)


def row_transitions(board):
    total = 0
    w = board.width
    for r in board.rows:
        padded = (r << 1) | 1 | (1 << (w + 1))
        total += bin((padded ^ (padded >> 1)) & ((1 << (w + 1)) - 1)).count("1")
    return total


def col_transitions(board):
    total = 0
    prev = 0
    for r in board.rows:
        total += bin(r ^ prev).count("1")
        prev = r
    return total + bin(board.full ^ prev).count("1")


def holes(board):
    total = 0
    cover = 0
    for r in board.rows:
        total += bin(cover & ~r).count("1")
        cover |= r
    return total


def wells(board):
    total = 0
    w = board.width
    for x in range(w):
        depth = 0
        for r in board.rows:
            left = x == 0 or r >> (x - 1) & 1
            right = x == w - 1 or r >> (x + 1) & 1
            if not r >> x & 1 and left and right:
                depth += 1
                total += depth
            else:
                depth = 0
    return total


def features(board, piece_cells, move, lines):
    top = min(y for _, y in piece_cells)
    bottom = max(y for _, y in piece_cells)
    landing = board.height - (move.y + (top + bottom) / 2)
    return [
        landing,
        lines,
        row_transitions(board),
        col_transitions(board),
        holes(board),
        wells(board),
    ]


def score(board, piece_cells, move, lines, weights):
    return sum(f * w for f, w in zip(features(board, piece_cells, move, lines), weights.as_list()))
