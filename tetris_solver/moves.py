from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    rotation: int
    x: int
    y: int


def legal_moves(board, piece):
    surf = board.surface()
    for r, bottom in enumerate(piece.bottoms):
        w = len(bottom)
        for ox in range(board.width - w + 1):
            y = min(surf[ox + c] - 1 - b for c, b in enumerate(bottom))
            if y >= 0:
                yield Move(r, ox, y)


def apply(board, piece, move):
    b = board.copy()
    lines = b.place(piece.rotations[move.rotation], move.x, move.y)
    return b, lines
