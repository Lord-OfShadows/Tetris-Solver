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
    w = board.width
    mask = (1 << (w + 1)) - 1
    wall = 1 | (1 << (w + 1))
    total = 0
    for r in board.rows:
        p = (r << 1) | wall
        total += ((p ^ (p >> 1)) & mask).bit_count()
    return total


def col_transitions(board):
    total = 0
    prev = 0
    for r in board.rows:
        total += (r ^ prev).bit_count()
        prev = r
    return total + (board.full ^ prev).bit_count()


def holes(board):
    total = 0
    cover = 0
    for r in board.rows:
        total += (cover & ~r).bit_count()
        cover |= r
    return total


def wells(board):
    w, full = board.width, board.full
    edge = 1 << (w - 1)
    depth = [0] * w
    total = 0
    active = 0
    for r in board.rows:
        wm = ~r & full & ((r << 1) | 1) & ((r >> 1) | edge)
        if not (wm | active):
            continue
        for x in range(w):
            if wm >> x & 1:
                depth[x] += 1
                total += depth[x]
            elif active >> x & 1:
                depth[x] = 0
        active = wm
    return total


def features(board, piece_cells, move, lines):
    top = min(y for _, y in piece_cells)
    bottom = max(y for _, y in piece_cells)
    landing = board.height - (move.y + (top + bottom) / 2)
    return (
        landing,
        lines,
        row_transitions(board),
        col_transitions(board),
        holes(board),
        wells(board),
    )


def score(board, piece_cells, move, lines, weights):
    return sum(f * w for f, w in zip(features(board, piece_cells, move, lines), weights))
