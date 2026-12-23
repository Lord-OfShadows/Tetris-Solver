class Board:
    """Rows stored as int bitmasks; row 0 is the top."""

    def __init__(self, width=10, height=20, rows=None):
        self.width = width
        self.height = height
        self.full = (1 << width) - 1
        self.rows = list(rows) if rows else [0] * height

    def copy(self):
        return Board(self.width, self.height, self.rows)

    @classmethod
    def from_strings(cls, lines, width=None):
        width = width or len(lines[0])
        rows = [sum(1 << x for x, c in enumerate(l) if c in "#X") for l in lines]
        return cls(width, len(rows), rows)

    def filled(self, x, y):
        return bool(self.rows[y] >> x & 1)

    def fits(self, cells, ox, oy):
        for x, y in cells:
            px, py = ox + x, oy + y
            if px < 0 or px >= self.width or py >= self.height:
                return False
            if py >= 0 and self.rows[py] >> px & 1:
                return False
        return True

    def drop_y(self, cells, ox):
        if not self.fits(cells, ox, 0):
            return None
        y = 0
        while self.fits(cells, ox, y + 1):
            y += 1
        return y

    def place(self, cells, ox, oy):
        for x, y in cells:
            self.rows[oy + y] |= 1 << (ox + x)
        return self.clear_lines()

    def clear_lines(self):
        kept = [r for r in self.rows if r != self.full]
        n = self.height - len(kept)
        self.rows = [0] * n + kept
        return n

    def surface(self):
        return [self.height - h for h in self.column_heights()]

    def column_heights(self):
        heights = [0] * self.width
        unseen = self.full
        for y, r in enumerate(self.rows):
            hit = r & unseen
            if hit:
                unseen &= ~hit
                for x in range(self.width):
                    if hit >> x & 1:
                        heights[x] = self.height - y
                if not unseen:
                    break
        return heights

    def __str__(self):
        return "\n".join(
            "|" + "".join("#" if r >> x & 1 else "." for x in range(self.width)) + "|"
            for r in self.rows
        ) + "\n+" + "-" * self.width + "+"
