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


def stack_features(board, mask=0):
    """Row transitions, column transitions, holes and wells in one pass; mask columns count as filled."""
    w, h, full = board.width, board.height, board.full
    rows = board.rows
    start = 0
    while start < h and not rows[start] & ~mask:
        start += 1
    tmask = (1 << (w + 1)) - 1
    wall = 1 | (1 << (w + 1))
    edge = 1 << (w - 1)
    rt = 2 * start
    ct = mask.bit_count()
    prev = cover = mask
    hl = wl = active = 0
    depth = [0] * w
    for y in range(start, h):
        r = rows[y] | mask
        p = (r << 1) | wall
        rt += ((p ^ (p >> 1)) & tmask).bit_count()
        ct += (r ^ prev).bit_count()
        hl += (cover & ~r).bit_count()
        cover |= r
        prev = r
        wm = ~r & full & ((r << 1) | 1) & ((r >> 1) | edge)
        if wm | active:
            ended = active & ~wm
            while ended:
                low = ended & -ended
                depth[low.bit_length() - 1] = 0
                ended ^= low
            bits = wm
            while bits:
                low = bits & -bits
                x = low.bit_length() - 1
                depth[x] += 1
                wl += depth[x]
                bits ^= low
            active = wm
    ct += (full ^ prev).bit_count()
    return rt, ct, hl, wl


def features(board, piece, move, lines, mask=0):
    s = piece.states[move.rotation]
    landing = board.height - (move.y + (s.miny + s.maxy) / 2)
    return (landing, lines, *stack_features(board, mask))


def score(board, piece, move, lines, weights):
    return sum(f * w for f, w in zip(features(board, piece, move, lines), weights))


@dataclass
class QuadParams:
    quad_bonus: float = 60.0
    small_clear_penalty: float = 40.0
    well_cell_penalty: float = 40.0
    danger_height: int = 14


def quad_score(board, piece, move, lines, weights, qp, well, height_before):
    bit = 1 << well
    f = features(board, piece, move, 0, bit)
    s = sum(a * b for a, b in zip(f, weights))
    if lines == 4:
        s += qp.quad_bonus
    elif lines:
        s -= qp.small_clear_penalty * max(0.0, 1 - height_before / qp.danger_height)
    s -= qp.well_cell_penalty * sum(1 for r in board.rows if r & bit)
    return s
