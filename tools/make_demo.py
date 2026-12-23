"""Render docs/demo.gif: the solver playing, drawn offline with Pillow."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tetris_solver.game import Game  # noqa: E402
from tetris_solver.gui import BG, COLORS, GRID, MUTED, PANEL, TEXT, WELL, ACCENT, shade  # noqa: E402
from tetris_solver.moves import apply_action  # noqa: E402
from tetris_solver.solver import Solver  # noqa: E402

SEED, PIECES = 12, 48
C = 18
W, H = 10, 20
BX, BY = 28, 112
WIDTH, HEIGHT = 540, BY + H * C + 32
PX = BX + W * C + 32

GLYPHS = {
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "S": ["###", "#..", "###", "..#", "###"],
    "O": ["###", "#.#", "#.#", "#.#", "###"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
}
TITLE = "TETRIS SOLVER"
TP = 9
ORDER = list(COLORS.values())


def font(size, bold=False):
    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), "DejaVuSans.ttf"):
        for base in ("C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu"):
            p = os.path.join(base, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


F_LABEL, F_BIG, F_SMALL, F_BANNER = font(11, True), font(20, True), font(12), font(22, True)


def block(d, x, y, size, color, kind="solid"):
    if kind == "ghost":
        d.rectangle([x + 1, y + 1, x + size - 2, y + size - 2], fill=shade(color, -0.75), outline=color)
        return
    d.rectangle([x + 1, y + 1, x + size - 2, y + size - 2], fill=color, outline=shade(color, -0.35))
    if size >= 10:
        d.rectangle([x + 3, y + 3, x + size - 4, y + 3 + max(1, size // 8)], fill=shade(color, 0.35))


def draw_title(d, t):
    width = (len(TITLE) * 4 - 1) * TP
    x0 = (WIDTH - width) // 2
    k = 0
    for i, ch in enumerate(TITLE):
        if ch == " ":
            continue
        color = ORDER[k % len(ORDER)]
        k += 1
        drop = max(0.0, 1 - max(0.0, t - i * 0.05) / 0.35)
        oy = 24 - int(drop * drop * 120)
        for gy, row in enumerate(GLYPHS[ch]):
            for gx, c in enumerate(row):
                if c == "#":
                    px, py = x0 + (i * 4 + gx) * TP, oy + gy * TP
                    d.rectangle([px, py, px + TP - 1, py + TP - 1], fill=color, outline=shade(color, -0.3))
                    d.line([px + 2, py + 2, px + TP - 3, py + 2], fill=shade(color, 0.4))
    d.text((WIDTH // 2, 24 + 5 * TP + 14), "searches every reachable placement · SRS spins · builds for quads",
           fill=MUTED, font=F_SMALL, anchor="mm")


def frame(t, colors, piece, active, target, queue, result, hold=None, flash=(), banner=""):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(img)
    draw_title(d, t)
    d.rectangle([BX - 4, BY - 4, BX + W * C + 3, BY + H * C + 3], fill=WELL, outline=GRID, width=2)
    for y in range(H):
        for x in range(W):
            px, py = BX + x * C, BY + y * C
            if y in flash:
                d.rectangle([px + 1, py + 1, px + C - 2, py + C - 2], fill="#ffffff")
            elif colors[y][x]:
                block(d, px, py, C, shade(COLORS[colors[y][x]], -0.12))
            else:
                d.rectangle([px, py, px + C - 1, py + C - 1], outline=GRID)
    if piece and target and target != active:
        for x, y in piece.cells_at(*target):
            if y >= 0 and not colors[y][x]:
                block(d, BX + x * C, BY + y * C, C, COLORS[piece.name], "ghost")
    if piece and active:
        for x, y in piece.cells_at(*active):
            if y >= 0:
                block(d, BX + x * C, BY + y * C, C, COLORS[piece.name])
    if banner:
        d.text((BX + W * C // 2, BY + H * C * 0.3), banner, fill=ACCENT, font=F_BANNER, anchor="mm",
               stroke_width=3, stroke_fill=BG)

    d.text((PX, BY - 4), "HOLD", fill=MUTED, font=F_LABEL)
    d.rectangle([PX, BY + 14, PX + 60, BY + 74], fill=PANEL)
    if hold:
        st = hold.states[0]
        s = 13
        w, h = (st.maxx - st.minx + 1) * s, (st.maxy - st.miny + 1) * s
        for cx, cy in st.cells:
            block(d, PX + 30 - w // 2 + (cx - st.minx) * s, BY + 44 - h // 2 + (cy - st.miny) * s, s,
                  COLORS[hold.name])
    NX = PX + 70
    d.text((NX, BY - 4), "NEXT", fill=MUTED, font=F_LABEL)
    d.rectangle([NX, BY + 14, WIDTH - 28, BY + 74], fill=PANEL)
    x = NX + 10
    for i, p in enumerate(queue[:4]):
        s = 13 if i == 0 else 9
        st = p.states[0]
        h = (st.maxy - st.miny + 1) * s
        for cx, cy in st.cells:
            block(d, x + (cx - st.minx) * s, BY + 44 - h // 2 + (cy - st.miny) * s, s,
                  COLORS[p.name] if i == 0 else shade(COLORS[p.name], -0.2))
        x += (st.maxx - st.minx + 1) * s + 14

    y = BY + 92
    d.rectangle([PX, y, WIDTH - 28, y + 236], fill=PANEL)
    rows = [("Score", f"{result.score:,}"), ("Lines", str(result.lines)), ("Pieces", str(result.pieces)),
            ("T-spins", str(result.tspins))]
    for i, (name, val) in enumerate(rows):
        yy = y + 18 + i * 54
        d.text((PX + 16, yy), name.upper(), fill=MUTED, font=F_LABEL)
        d.text((PX + 16, yy + 16), val, fill=TEXT, font=F_BIG)
    return img


def main(out):
    game = Game(Solver(lookahead=True), seed=SEED)
    colors = [[None] * W for _ in range(H)]
    frames, durations = [], []
    t = 0.0
    banner, banner_until = "", 0.0

    def emit(ms, **kw):
        nonlocal t
        frames.append(frame(t, colors, queue=game.queue[1:], result=game.result, hold=game.hold,
                            banner=banner if t < banner_until else "", **kw))
        durations.append(ms)
        t += ms / 1000

    for _ in range(14):
        emit(60, piece=None, active=None, target=None)
    for _ in range(PIECES):
        move = game.plan()
        if move is None:
            break
        piece = game.piece_for(move)
        target = (move.rotation, move.x, move.y)
        state = piece.spawn(W)
        steps = list(move.path)
        emit(70, piece=piece, active=state, target=target)
        while steps:
            a = steps.pop(0)
            state = apply_action(game.board, piece, state, a)
            if a == "down" and steps and steps[0] == "down":
                state = apply_action(game.board, piece, state, steps.pop(0))
            emit(30 if a == "down" else 70, piece=piece, active=state, target=target)
        _, lines = game.commit(move)
        for x, y in piece.cells_at(*target):
            colors[y][x] = piece.name
        full = [y for y in range(H) if all(colors[y])]
        if lines == 4:
            banner, banner_until = "QUAD", t + 1.4
        if full:
            emit(90, piece=None, active=None, target=None, flash=full)
            kept = [r for y, r in enumerate(colors) if y not in full]
            colors[:] = [[None] * W for _ in full] + kept
        emit(60, piece=None, active=None, target=None)
    durations[-1] = 2000

    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0,
                   optimize=True, disposal=1)
    print(f"{len(frames)} frames, {sum(durations) / 1000:.1f}s, {os.path.getsize(out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "docs", "demo.gif"))
