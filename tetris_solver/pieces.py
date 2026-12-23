from dataclasses import dataclass

SHAPES = {
    "I": ["....", "####", "....", "...."],
    "O": ["##", "##"],
    "T": [".#.", "###", "..."],
    "S": [".##", "##.", "..."],
    "Z": ["##.", ".##", "..."],
    "J": ["#..", "###", "..."],
    "L": ["..#", "###", "..."],
}

# SRS kicks, y pointing down. Key: (from_rotation, to_rotation).
_JLSTZ = {
    (0, 1): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    (1, 0): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    (1, 2): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    (2, 1): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    (2, 3): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    (3, 2): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    (3, 0): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    (0, 3): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
}
_I = {
    (0, 1): [(0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)],
    (1, 0): [(0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)],
    (1, 2): [(0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)],
    (2, 1): [(0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)],
    (2, 3): [(0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)],
    (3, 2): [(0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)],
    (3, 0): [(0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)],
    (0, 3): [(0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)],
}
_O = {k: [(0, 0)] for k in _I}


@dataclass(frozen=True)
class State:
    cells: tuple
    rows: tuple
    minx: int
    maxx: int
    miny: int
    maxy: int
    shape: tuple
    bottoms: tuple


def _state(cells):
    xs = [x for x, _ in cells]
    ys = [y for _, y in cells]
    rows = {}
    for x, y in cells:
        rows[y] = rows.get(y, 0) | 1 << (x - min(xs))
    shape = tuple(sorted((x - min(xs), y - min(ys)) for x, y in cells))
    bottoms = tuple((c, max(y for x, y in cells if x == c)) for c in sorted(set(xs)))
    return State(tuple(cells), tuple(sorted(rows.items())), min(xs), max(xs), min(ys), max(ys), shape, bottoms)


@dataclass(frozen=True)
class Piece:
    name: str
    size: int
    states: tuple
    kicks: dict

    @classmethod
    def build(cls, name, rows):
        n = len(rows)
        cells = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"]
        states = []
        for _ in range(4):
            states.append(_state(cells))
            cells = [(n - 1 - y, x) for x, y in cells]
        kicks = _I if name == "I" else _O if name == "O" else _JLSTZ
        return cls(name, n, tuple(states), kicks)

    def spawn(self, width):
        return (0, (width - self.size) // 2, -self.states[0].miny)

    def cells_at(self, r, x, y):
        return [(x + cx, y + cy) for cx, cy in self.states[r].cells]

    def __hash__(self):
        return hash(self.name)


PIECES = {name: Piece.build(name, rows) for name, rows in SHAPES.items()}
