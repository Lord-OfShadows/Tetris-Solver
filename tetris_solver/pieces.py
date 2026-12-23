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


def _cells(rows):
    return [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"]


def _rotate(cells):
    return [(-y, x) for x, y in cells]


def _normalize(cells):
    mx = min(x for x, _ in cells)
    my = min(y for _, y in cells)
    return tuple(sorted((x - mx, y - my) for x, y in cells))


@dataclass(frozen=True)
class Piece:
    name: str
    rotations: tuple

    @classmethod
    def from_rows(cls, name, rows):
        cells = _cells(rows)
        rots = []
        for _ in range(4):
            n = _normalize(cells)
            if n not in rots:
                rots.append(n)
            cells = _rotate(cells)
        return cls(name, tuple(rots))


PIECES = {name: Piece.from_rows(name, rows) for name, rows in SHAPES.items()}
