from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    rotation: int
    x: int
    y: int


def legal_moves(board, piece):
    for r, cells in enumerate(piece.rotations):
        w = max(x for x, _ in cells) + 1
        for ox in range(board.width - w + 1):
            y = board.drop_y(cells, ox)
            if y is not None:
                yield Move(r, ox, y)


def apply(board, piece, move):
    b = board.copy()
    lines = b.place(piece.rotations[move.rotation], move.x, move.y)
    return b, lines
