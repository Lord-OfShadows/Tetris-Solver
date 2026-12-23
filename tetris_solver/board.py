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
        if x < 0 or x >= self.width or y >= self.height:
            return True
        return y >= 0 and bool(self.rows[y] >> x & 1)

    def fits(self, piece, r, x, y):
        s = piece.states[r]
        if x + s.minx < 0 or x + s.maxx >= self.width or y + s.maxy >= self.height:
            return False
        sh = x + s.minx
        rows = self.rows
        for dy, bits in s.rows:
            yy = y + dy
            if yy >= 0 and rows[yy] & (bits << sh):
                return False
        return True

    def place(self, piece, r, x, y):
        s = piece.states[r]
        sh = x + s.minx
        for dy, bits in s.rows:
            self.rows[y + dy] |= bits << sh
        return self.clear_lines()

    def clear_lines(self):
        kept = [r for r in self.rows if r != self.full]
        n = self.height - len(kept)
        self.rows = [0] * n + kept
        return n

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
