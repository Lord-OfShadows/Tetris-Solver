import random
import threading
import time
import tkinter as tk

from .game import Game
from .moves import apply_action
from .pieces import PIECES
from .solver import Solver

W, H = 10, 20
BG = "#101218"
PANEL = "#171a22"
WELL = "#1a1d26"
GRID = "#232733"
TEXT = "#e6e8ee"
MUTED = "#8a90a2"
ACCENT = "#7dd3fc"
COLORS = {
    "I": "#f472b6",
    "O": "#facc6b",
    "T": "#2dd4bf",
    "S": "#a3e635",
    "Z": "#38bdf8",
    "J": "#a78bfa",
    "L": "#fdba74",
}
SPEEDS = [220, 140, 90, 60, 40, 25, 15, 8, 3, 0]
FONT = "Segoe UI"


def shade(color, f):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    if f >= 0:
        r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    else:
        r, g, b = (int(c * (1 + f)) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


class App:
    def __init__(self, root):
        self.root = root
        root.title("Tetris Solver")
        root.configure(bg=BG)
        root.resizable(False, False)

        self.speed = tk.IntVar(value=6)
        self.animate = tk.BooleanVar(value=True)
        self.lookahead = tk.BooleanVar(value=True)
        self.use_hold = tk.BooleanVar(value=True)
        self.quads = tk.BooleanVar(value=True)
        self.show_target = tk.BooleanVar(value=True)
        self.seed_text = tk.StringVar()
        self.stats = {k: tk.StringVar(value="0") for k in
                      ("score", "lines", "pieces", "tspins", "c1", "c2", "c3", "c4", "pps")}
        self.status = tk.StringVar(value="")

        self._build()
        self.running = False
        self.epoch = 0
        self.reset()
        self.root.after(16, self.tick)

    def _build(self):
        CELL = max(18, min(34, int((self.root.winfo_screenheight() * 0.8 - 60) / H)))
        wrap = tk.Frame(self.root, bg=BG, padx=18, pady=18)
        wrap.pack()

        self.canvas = tk.Canvas(wrap, width=W * CELL + 8, height=H * CELL + 8,
                                bg=BG, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="n")
        self.canvas.create_rectangle(1, 1, W * CELL + 7, H * CELL + 7, outline=GRID, width=2, fill=WELL)
        self.cells = []
        for y in range(H):
            row = []
            for x in range(W):
                x0, y0 = 4 + x * CELL, 4 + y * CELL
                body = self.canvas.create_rectangle(x0 + 1, y0 + 1, x0 + CELL - 1, y0 + CELL - 1,
                                                    fill=WELL, outline=GRID)
                shine = self.canvas.create_rectangle(x0 + 4, y0 + 4, x0 + CELL - 4, y0 + 8,
                                                     fill="", outline="")
                row.append((body, shine))
            self.cells.append(row)
        self.cell_state = [[None] * W for _ in range(H)]
        cx = 4 + W * CELL / 2
        self.banner = self.canvas.create_text(cx, 4 + H * CELL * 0.3, text="", fill=TEXT,
                                              font=(FONT, 20, "bold"))
        self.overlay = self.canvas.create_text(cx, 4 + H * CELL / 2, text="", fill=TEXT,
                                               font=(FONT, 22, "bold"), justify="center")

        side = tk.Frame(wrap, bg=BG, padx=18)
        side.grid(row=0, column=1, sticky="n")

        top = tk.Frame(side, bg=BG)
        top.pack(fill="x", pady=(0, 12))
        for col, text in ((0, "HOLD"), (1, "NEXT")):
            tk.Label(top, text=text, bg=BG, fg=MUTED, font=(FONT, 9, "bold")).grid(row=0, column=col, sticky="w")
        self.hold_canvas = tk.Canvas(top, width=74, height=74, bg=PANEL, highlightthickness=0)
        self.hold_canvas.grid(row=1, column=0, pady=(4, 0), padx=(0, 8))
        self.next_canvas = tk.Canvas(top, width=240, height=74, bg=PANEL, highlightthickness=0)
        self.next_canvas.grid(row=1, column=1, pady=(4, 0))

        stats = tk.Frame(side, bg=PANEL, padx=12, pady=10)
        stats.pack(fill="x")
        big = [("Score", "score"), ("Lines", "lines"), ("Pieces", "pieces")]
        for i, (name, key) in enumerate(big):
            tk.Label(stats, text=name, bg=PANEL, fg=MUTED, font=(FONT, 9)).grid(row=i, column=0, sticky="w")
            tk.Label(stats, textvariable=self.stats[key], bg=PANEL, fg=TEXT,
                     font=(FONT, 14, "bold")).grid(row=i, column=1, sticky="e", padx=(20, 0))
        small = [("Singles", "c1"), ("Doubles", "c2"), ("Triples", "c3"), ("Quads", "c4"),
                 ("T-spins", "tspins"), ("Pieces/s", "pps")]
        grid = tk.Frame(stats, bg=PANEL, pady=6)
        grid.grid(row=len(big), column=0, columnspan=2, sticky="ew")
        for i, (name, key) in enumerate(small):
            r, c = divmod(i, 2)
            tk.Label(grid, text=name, bg=PANEL, fg=MUTED, font=(FONT, 9)).grid(row=r, column=c * 2, sticky="w")
            tk.Label(grid, textvariable=self.stats[key], bg=PANEL, fg=TEXT, font=(FONT, 10)).grid(
                row=r, column=c * 2 + 1, sticky="e", padx=(6, 14 if c == 0 else 0))
        for c in range(4):
            grid.columnconfigure(c, weight=1)
        stats.columnconfigure(1, weight=1)

        ctl = tk.Frame(side, bg=BG, pady=12)
        ctl.pack(fill="x")
        self.play_btn = self._button(ctl, "Play", self.toggle)
        self.play_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self._button(ctl, "Step", self.step_once).grid(row=0, column=1, sticky="ew", padx=4)
        self._button(ctl, "Restart", self.reset).grid(row=0, column=2, sticky="ew", padx=(4, 0))
        for c in range(3):
            ctl.columnconfigure(c, weight=1)

        head = tk.Frame(side, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text="SPEED", bg=BG, fg=MUTED, font=(FONT, 9, "bold")).pack(side="left")
        self.speed_label = tk.Label(head, bg=BG, fg=TEXT, font=(FONT, 9))
        self.speed_label.pack(side="right")
        self.speed.trace_add("write", lambda *_: self._speed_changed())
        tk.Scale(side, from_=1, to=len(SPEEDS), orient="horizontal", variable=self.speed,
                 showvalue=False, bg="#4b5263", fg=TEXT, troughcolor=PANEL, highlightthickness=0,
                 activebackground=ACCENT, sliderrelief="flat", sliderlength=22, width=12,
                 bd=0).pack(fill="x", pady=(2, 8))
        self._speed_changed()

        for text, var in (("Animate moves", self.animate), ("Show target", self.show_target),
                          ("Look ahead (next piece)", self.lookahead), ("Build for quads", self.quads),
                          ("Use hold", self.use_hold)):
            tk.Checkbutton(side, text=text, variable=var, bg=BG, fg=TEXT, selectcolor=PANEL,
                           activebackground=BG, activeforeground=TEXT, font=(FONT, 10),
                           command=self._options_changed, anchor="w").pack(fill="x")

        seed = tk.Frame(side, bg=BG, pady=8)
        seed.pack(fill="x")
        tk.Label(seed, text="Seed", bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="left")
        tk.Entry(seed, textvariable=self.seed_text, width=10, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=(FONT, 10)).pack(side="left", padx=8)
        tk.Label(side, textvariable=self.status, bg=BG, fg=MUTED, font=(FONT, 9)).pack(anchor="w")

        self.root.bind("<space>", lambda e: self.toggle())
        self.root.bind("<Right>", lambda e: self.step_once())
        self.root.bind("r", lambda e: self.reset())

    def _label(self, parent, text):
        tk.Label(parent, text=text, bg=BG, fg=MUTED, font=(FONT, 9, "bold")).pack(anchor="w")

    def _button(self, parent, text, cmd):
        return tk.Button(parent, text=text, command=cmd, bg=PANEL, fg=TEXT, activebackground=GRID,
                         activeforeground=TEXT, relief="flat", bd=0, padx=10, pady=6,
                         font=(FONT, 10, "bold"), cursor="hand2")

    def reset(self):
        self.epoch += 1
        text = self.seed_text.get().strip()
        seed = int(text) if text.lstrip("-").isdigit() else random.randrange(1 << 30)
        self.seed_text.set(str(seed))
        self.game = Game(Solver(lookahead=self.lookahead.get(), strategy=self._strategy()), seed=seed,
                         use_hold=self.use_hold.get())
        self.piece = None
        self.colors = [[None] * W for _ in range(H)]
        self.active = None
        self.target = None
        self.path = []
        self.planned = None
        self.thinking = False
        self.result_box = None
        self.flash = None
        self.step_requested = False
        self.elapsed = 0.0
        self.last_time = time.perf_counter()
        self.banner_until = 0
        self.canvas.itemconfig(self.banner, text="")
        self.canvas.itemconfig(self.overlay, text="")
        self._draw_next()
        self._update_stats()
        self.render()

    def _speed_changed(self):
        v = self.speed.get()
        self.speed_label.config(text="Max (no animation)" if v == len(SPEEDS) else f"{v} / {len(SPEEDS)}")

    def _strategy(self):
        return "quad" if self.quads.get() else "survival"

    def _options_changed(self):
        self.game.solver.lookahead = self.lookahead.get()
        self.game.solver.strategy = self._strategy()
        self.game.use_hold = self.use_hold.get()
        self.render()

    def toggle(self):
        if self.game.over:
            self.seed_text.set("")
            self.reset()
        self.running = not self.running
        self.play_btn.config(text="Pause" if self.running else "Play")
        self.last_time = time.perf_counter()

    def step_once(self):
        if self.running or self.game.over:
            return
        self.step_requested = True

    def _plan_async(self):
        self.thinking = True
        self.result_box = None
        epoch = self.epoch
        game = self.game

        def work():
            self.result_box = (epoch, game.plan())

        threading.Thread(target=work, daemon=True).start()

    def _planned(self, epoch, move):
        if epoch != self.epoch:
            return
        self.thinking = False
        if move is None:
            self._game_over()
            return
        piece = self.piece = self.game.piece_for(move)
        self.planned = move
        self.target = (move.rotation, move.x, move.y)
        if self.animate.get() and SPEEDS[self.speed.get() - 1] > 0:
            self.active = piece.spawn(W)
            self.path = list(move.path)
        else:
            self.active = self.target
            self.path = []
        self.render()

    def _game_over(self):
        self.running = False
        self.play_btn.config(text="New game")
        self.canvas.itemconfig(self.overlay, text="TOPPED OUT\n\nPress Space\nfor a new game")
        self.render()

    def _lock(self):
        move = self.planned
        piece, lines = self.game.commit(move)
        for x, y in piece.cells_at(move.rotation, move.x, move.y):
            self.colors[y][x] = piece.name
        full = [y for y in range(H) if all(self.colors[y])]
        self.planned = self.active = self.target = self.piece = None
        if lines == 4:
            self._show_banner("QUAD")
        if full and self.animate.get() and SPEEDS[self.speed.get() - 1] > 0:
            self.flash = (full, time.perf_counter() + 0.12 + SPEEDS[self.speed.get() - 1] / 400)
        else:
            self._remove_rows(full)
        self._draw_next()
        self._update_stats()

    def _remove_rows(self, rows):
        if rows:
            kept = [r for y, r in enumerate(self.colors) if y not in rows]
            self.colors = [[None] * W for _ in rows] + kept

    def _show_banner(self, text):
        self.canvas.itemconfig(self.banner, text=text, fill=ACCENT)
        self.banner_until = time.perf_counter() + 1.2

    def tick(self):
        now = time.perf_counter()
        if self.running:
            self.elapsed += now - self.last_time
        self.last_time = now
        delay = SPEEDS[self.speed.get() - 1]

        if self.banner_until and now > self.banner_until:
            self.canvas.itemconfig(self.banner, text="")
            self.banner_until = 0

        if self.thinking and self.result_box:
            box, self.result_box = self.result_box, None
            self._planned(*box)

        active = (self.running or self.step_requested) and not self.game.over
        if self.flash:
            if now >= self.flash[1]:
                self._remove_rows(self.flash[0])
                self.flash = None
        elif active and delay == 0 and not self.thinking:
            self._turbo()
        elif active and self.planned is None and not self.thinking:
            self._plan_async()
        elif self.planned is not None and (self.running or self.step_requested):
            if self.path:
                n = 1
                while self.path and self.path[0] == "down" and n < 4 and len(self.path) > 1:
                    self.active = apply_action(self.game.board, self.piece, self.active, self.path.pop(0))
                    n += 1
                self.active = apply_action(self.game.board, self.piece, self.active, self.path.pop(0))
            else:
                self._lock()
                self.step_requested = False

        self.render()
        self.root.after(max(8, delay), self.tick)

    def _turbo(self):
        end = time.perf_counter() + 0.03
        while time.perf_counter() < end and not self.game.over:
            move = self.game.plan()
            if move is None:
                self._game_over()
                return
            self.planned = move
            self._lock()
            if self.step_requested:
                self.step_requested = False
                break

    def _update_stats(self):
        r = self.game.result
        s = self.stats
        s["score"].set(f"{r.score:,}")
        s["lines"].set(str(r.lines))
        s["pieces"].set(str(r.pieces))
        s["tspins"].set(str(r.tspins))
        for n in range(1, 5):
            s[f"c{n}"].set(str(r.clears[n]))
        s["pps"].set(f"{r.pieces / self.elapsed:.1f}" if self.elapsed > 0.5 else "-")
        self.status.set("Space: play/pause   →: step   R: restart")

    def render(self):
        grid = [[("lock", c) if c else None for c in row] for row in self.colors]
        piece = self.piece
        if piece and self.target and self.show_target.get() and self.active != self.target:
            for x, y in piece.cells_at(*self.target):
                if 0 <= y < H and grid[y][x] is None:
                    grid[y][x] = ("ghost", piece.name)
        if piece and self.active:
            for x, y in piece.cells_at(*self.active):
                if 0 <= y < H:
                    grid[y][x] = ("active", piece.name)
        if self.flash:
            for y in self.flash[0]:
                grid[y] = [("flash", None)] * W
        for y in range(H):
            for x in range(W):
                st = grid[y][x]
                if st != self.cell_state[y][x]:
                    self._paint(x, y, st)
                    self.cell_state[y][x] = st

    def _paint(self, x, y, st):
        body, shine = self.cells[y][x]
        if st is None:
            self.canvas.itemconfig(body, fill=WELL, outline=GRID, width=1)
            self.canvas.itemconfig(shine, fill="")
            return
        kind, name = st
        if kind == "flash":
            self.canvas.itemconfig(body, fill="#ffffff", outline="#ffffff", width=1)
            self.canvas.itemconfig(shine, fill="")
        elif kind == "ghost":
            self.canvas.itemconfig(body, fill=shade(COLORS[name], -0.75), outline=COLORS[name], width=1)
            self.canvas.itemconfig(shine, fill="")
        else:
            c = COLORS[name] if kind == "active" else shade(COLORS[name], -0.12)
            self.canvas.itemconfig(body, fill=c, outline=shade(c, -0.35), width=1)
            self.canvas.itemconfig(shine, fill=shade(c, 0.35))

    def _draw_next(self):
        hc = self.hold_canvas
        hc.delete("all")
        if self.game.hold:
            s = self.game.hold.states[0]
            size = 15
            ox = (74 - (s.maxx - s.minx + 1) * size) / 2
            oy = (74 - (s.maxy - s.miny + 1) * size) / 2
            c = COLORS[self.game.hold.name]
            for cx, cy in s.cells:
                x0, y0 = ox + (cx - s.minx) * size, oy + (cy - s.miny) * size
                hc.create_rectangle(x0 + 1, y0 + 1, x0 + size - 1, y0 + size - 1, fill=c, outline=shade(c, -0.35))
        cv = self.next_canvas
        cv.delete("all")
        for i, piece in enumerate(self.game.queue[1:6]):
            size = 15 if i == 0 else 10
            s = piece.states[0]
            w = (s.maxx - s.minx + 1) * size
            h = (s.maxy - s.miny + 1) * size
            slot = 72 if i == 0 else 42
            left = 0 if i == 0 else 72 + (i - 1) * 42
            ox = left + (slot - w) / 2
            oy = (74 - h) / 2
            c = COLORS[piece.name] if i == 0 else shade(COLORS[piece.name], -0.2)
            for cx, cy in s.cells:
                x0 = ox + (cx - s.minx) * size
                y0 = oy + (cy - s.miny) * size
                cv.create_rectangle(x0 + 1, y0 + 1, x0 + size - 1, y0 + size - 1, fill=c,
                                    outline=shade(c, -0.35))


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    root.geometry(f"+{max(0, x)}+{max(0, int(root.winfo_screenheight() * 0.03))}")
    root.mainloop()


if __name__ == "__main__":
    main()
