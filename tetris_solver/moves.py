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


def _neighbors(board, piece, r, x, y):
    if board.fits(piece, r, x - 1, y):
        yield LEFT, (r, x - 1, y)
    if board.fits(piece, r, x + 1, y):
        yield RIGHT, (r, x + 1, y)
    if board.fits(piece, r, x, y + 1):
        yield DOWN, (r, x, y + 1)
    for action, nr in ((CW, (r + 1) % 4), (CCW, (r - 1) % 4)):
        for kx, ky in piece.kicks[(r, nr)]:
            if board.fits(piece, nr, x + kx, y + ky):
                yield action, (nr, x + kx, y + ky)
                break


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


def _path(parents, seeds, st, last=None):
    steps = []
    if last:
        st, action = last
        steps.append(action)
    while st in parents:
        st, action = parents[st]
        steps.append(action)
    return seeds.get(st, ()) + tuple(reversed(steps))


def _seeds(board, piece, start):
    sr, sx, sy = start
    top = next((y for y, r in enumerate(board.rows) if r), board.height)
    if top <= sy + piece.size + 1:
        return {start: ()}
    seeds = {}
    for r, s in enumerate(piece.states):
        y = top - 1 - s.maxy
        for x in range(-s.minx, board.width - s.maxx):
            shift = (RIGHT,) * (x - sx) if x > sx else (LEFT,) * (sx - x)
            seeds[(r, x, y)] = _ROT_PATH[r] + shift + (DOWN,) * (y - sy)
    return seeds


def legal_moves(board, piece):
    start = piece.spawn(board.width)
    if not board.fits(piece, *start):
        return []
    seeds = _seeds(board, piece, start)
    parents = {}
    via_rot = {}
    seen = set(seeds)
    q = deque(seeds)
    finals = []
    while q:
        st = q.popleft()
        for action, nxt in _neighbors(board, piece, *st):
            if action in (CW, CCW) and nxt not in via_rot:
                via_rot[nxt] = (st, action)
            if nxt not in seen:
                seen.add(nxt)
                parents[nxt] = (st, action)
                q.append(nxt)
        r, x, y = st
        if not board.fits(piece, r, x, y + 1):
            finals.append(st)

    best = {}
    for st in finals:
        r, x, y = st
        s = piece.states[r]
        if y + s.miny < 0:
            continue
        spin = st in via_rot and is_tspin(board, piece, r, x, y)
        key = (s.shape, x + s.minx, y + s.miny)
        if key not in best or (spin and not best[key][1]):
            best[key] = (st, spin)
    moves = []
    for st, spin in best.values():
        path = _path(parents, seeds, st, via_rot[st] if spin else None)
        moves.append(Move(*st, spin=spin, path=path))
    return moves


def apply(board, piece, move):
    b = board.copy()
    lines = b.place(piece, move.rotation, move.x, move.y)
    return b, lines
