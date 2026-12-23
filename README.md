# Tetris Solver

A Tetris-playing AI in pure Python (no dependencies). It evaluates every hard-drop placement of the
current piece with a weighted feature heuristic (Dellacherie / El-Tetris features) and optionally
looks one piece ahead.

## Usage

```sh
python -m tetris_solver --pieces 2000 --seed 1        # run headless, print stats
python -m tetris_solver --show --delay 0.05            # watch it play in the terminal
python -m tetris_solver --lookahead --pieces 300       # use the next-piece preview (slower)
python -m tetris_solver --weights=-4.5,3.4,-3.2,-9.3,-7.9,-3.4
python -m tetris_solver.tune --generations 10          # tune weights with the cross-entropy method
python -m pytest                                       # tests
```

## How it works

- `board.py`: 10x20 board, rows stored as bitmasks; line clears, column heights.
- `pieces.py`: the 7 tetrominoes and their distinct rotations, with per-column bottom profiles.
- `moves.py`: enumerates every (rotation, column) hard drop using the board's surface profile.
- `evaluate.py`: features — landing height, rows cleared, row/column transitions, holes, well sums.
- `solver.py`: picks the highest-scoring placement (optionally summed with the best follow-up).
- `game.py`: game loop with a 7-bag randomizer and scoring.
- `tune.py`: cross-entropy weight search on a short board so games end quickly.

## Assumptions

- Hard drops only (no soft-drop tucks or spins), no hold piece.
- Pieces spawn above the board; the game ends when no placement fits.
- Scoring: 100/300/500/800 for 1–4 lines.

With the default weights it plays 2000+ pieces without topping out at ~200 pieces/s.
