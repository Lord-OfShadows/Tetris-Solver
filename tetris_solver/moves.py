from collections import deque
from dataclasses import dataclass, field

LEFT, RIGHT, DOWN, CW, CCW = "left", "right", "down", "cw", "ccw"


@dataclass(frozen=True)
class Move:
    rotation: int
    x: int
    y: int
    spin: bool = field(default=False, compare=False)
    path: tuple = field(default=(), compare=False, repr=False)
    hold: bool = field(default=False, compare=False)


def apply_action(board, piece, state, action):
    r, x, y = state
    if action in (CW, CCW):
        nr = (r + (1 if action == CW else -1)) % 4
        for kx, ky in piece.kicks[(r, nr)]:
            if board.fits(piece, nr, x + kx, y + ky):
                return nr, x + kx, y + ky
        return state
    dx, dy = {LEFT: (-1, 0), RIGHT: (1, 0), DOWN: (0, 1)}[action]
    return (r, x + dx, y + dy) if board.fits(piece, r, x + dx, y + dy) else state


def is_tspin(board, piece, r, x, y):
    if piece.name != "T":
        return False
    corners = ((x, y), (x + 2, y), (x, y + 2), (x + 2, y + 2))
    return sum(board.filled(cx, cy) for cx, cy in corners) >= 3


_ROT_PATH = {0: (), 1: (CW,), 2: (CW, CW), 3: (CCW,)}


def _path(parents, base, st, last=None):
    steps = []
    if last:
        st, action = last
        steps.append(action)
    while st in parents:
        st, action = parents[st]
        steps.append(action)
    return base(st) + tuple(reversed(steps))


_TABLES = {}


def _table(piece, width):
    """table[r][x + 4] = (maxy, ((dy, mask), ...)) or None when the piece leaves the board sideways."""
    key = (piece.name, width)
    if key not in _TABLES:
        _TABLES[key] = [
            [((s.maxy, tuple((dy, bits << (x + s.minx)) for dy, bits in s.rows))
              if 0 <= x + s.minx and x + s.maxx < width else None) for x in range(-4, width + 4)]
            for s in piece.states
        ]
    return _TABLES[key]


def legal_moves(board, piece):
    """Every distinct resting placement reachable from spawn by shifts, soft drops and SRS rotations.

    When the spawn area is clear, positions straight above each column's landing spot are known to be
    reachable without searching; only moves that leave those columns (tucks, kicks) are searched.
    """
    start = piece.spawn(board.width)
    if not board.fits(piece, *start):
        return []
    w, h, rows = board.width, board.height, board.rows
    table = _table(piece, w)
    kicks = piece.kicks
    rot = {r: (((r + 1) % 4, kicks[(r, (r + 1) % 4)]), ((r - 1) % 4, kicks[(r, (r - 1) % 4)])) for r in range(4)}
    cache = {}

    def fits(r, x, y):
        k = (r, x, y)
        v = cache.get(k)
        if v is None:
            e = table[r][x + 4] if -4 <= x < w + 4 else None
            v = e is not None and y + e[0] < h
            if v:
                for dy, m in e[1]:
                    yy = y + dy
                    if yy >= 0 and rows[yy] & m:
                        v = False
                        break
            cache[k] = v
        return v

    def rotate(st, action):
        r, x, y = st
        nr, ks = rot[r][0 if action == CW else 1]
        for kx, ky in ks:
            if fits(nr, x + kx, y + ky):
                return nr, x + kx, y + ky
        return None

    sr, sx, sy = start
    top = next((y for y, r in enumerate(rows) if r), h)
    parents, via_rot, seen = {}, {}, set()
    q = deque()
    drop = {}

    def in_col(r, x, y):
        d = drop.get((r, x))
        return d is not None and sy <= y <= d

    def base(st):
        if st == start:
            return ()
        r, x, y = st
        shift = (RIGHT,) * (x - sx) if x > sx else (LEFT,) * (sx - x)
        return _ROT_PATH[r] + shift + (DOWN,) * (y - sy)

    def push(nxt, st, action):
        if nxt not in seen and not in_col(*nxt):
            seen.add(nxt)
            parents[nxt] = (st, action)
            q.append(nxt)

    if top > sy + piece.size + 1:
        surf = [h - c for c in board.column_heights()]
        for r, s in enumerate(piece.states):
            for x in range(-s.minx, w - s.maxx):
                drop[(r, x)] = min(surf[x + cx] - 1 - cy for cx, cy in s.bottoms)
        finals = [(r, x, d) for (r, x), d in drop.items()]
        for (r, x), d in drop.items():
            lo = top - 1 - piece.states[r].maxy
            for dx, action in ((-1, LEFT), (1, RIGHT)):
                nd = drop.get((r, x + dx))
                if nd is not None:
                    for y in range(max(lo, nd + 1), d + 1):
                        if fits(r, x + dx, y):
                            push((r, x + dx, y), (r, x, y), action)
            for action, (nr, _) in zip((CW, CCW), rot[r]):
                nd = drop.get((nr, x))
                for y in range(lo if nd is None else max(lo, nd + 1), d + 1):
                    nxt = rotate((r, x, y), action)
                    if nxt and not in_col(*nxt):
                        via_rot.setdefault(nxt, ((r, x, y), action))
                        push(nxt, (r, x, y), action)
    else:
        finals = []
        seen.add(start)
        q.append(start)

    while q:
        st = q.popleft()
        r, x, y = st
        for action, nxt in ((LEFT, (r, x - 1, y)), (RIGHT, (r, x + 1, y)), (DOWN, (r, x, y + 1))):
            if fits(*nxt):
                push(nxt, st, action)
        if not fits(r, x, y + 1):
            finals.append(st)
        for action in (CW, CCW):
            nxt = rotate(st, action)
            if nxt and not in_col(*nxt):
                via_rot.setdefault(nxt, (st, action))
                push(nxt, st, action)

    best = {}
    for st in finals:
        r, x, y = st
        s = piece.states[r]
        if y + s.miny < 0:
            continue
        spin = False
        if is_tspin(board, piece, r, x, y):
            if st not in via_rot and in_col(*st):
                for action, pr in ((CW, (r - 1) % 4), (CCW, (r + 1) % 4)):
                    for kx, ky in kicks[(pr, r)]:
                        prev = (pr, x - kx, y - ky)
                        if (in_col(*prev) or prev in seen) and rotate(prev, action) == st:
                            via_rot[st] = (prev, action)
                            break
                    if st in via_rot:
                        break
            spin = st in via_rot
        key = (s.shape, x + s.minx, y + s.miny)
        if key not in best or (spin and not best[key][1]):
            best[key] = (st, spin)
    return [Move(*st, spin=spin, path=_path(parents, base, st, via_rot[st] if spin else None))
            for st, spin in best.values()]


def apply(board, piece, move):
    b = board.copy()
    lines = b.place(piece, move.rotation, move.x, move.y)
    return b, lines
