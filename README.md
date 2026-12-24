# Tetris Solver

<p align="center"><img src="docs/demo.gif" alt="The solver playing, including a T-spin" width="540"></p>

A Tetris-playing AI in pure Python (no dependencies). It searches every placement the current piece
can reach (shifts, soft drops and SRS rotations with wall kicks, so tucks and T-spins included),
scores each with a weighted feature heuristic (Dellacherie / El-Tetris features), and optionally
looks one piece ahead. It plays for quads (4-line clears): it keeps the rightmost column open as a
well, builds the other nine columns flat, and saves the well for an I piece, using the hold slot to
keep an I in reserve. A desktop window shows
it playing.

## Usage

```sh
pip install .                                          # optional: adds a `tetris-solver` command
pip install -e ".[dev]"                                # for development: pytest and Pillow
python -m tetris_solver                                # open the window (or double-click "Tetris Solver.pyw")
python -m tetris_solver --headless --pieces 2000       # run without a window, print stats
python -m tetris_solver --headless --strategy survival # just stay low, take any clear
python -m tetris_solver --headless --no-lookahead      # ignore the next piece (faster, fewer quads)
python -m tetris_solver --headless --no-hold           # never use the hold slot (faster)
python -m tetris_solver --headless --weights=-4.5,3.4,-3.2,-9.3,-7.9,-3.4
python -m tetris_solver.tune --generations 8           # tune weights and quad settings for score
python -m pytest                                       # tests
python tools/make_demo.py                              # re-render docs/demo.gif (needs Pillow)
python tools/bench.py --games 6 --pieces 1000          # seeded games in parallel: survival, quad share, speed
```

In the window: Space plays/pauses, → steps one piece, R restarts. The speed slider's last notch
turns animation off and runs as fast as possible. "Show target" outlines where the piece will land.

"You play (AI hints)" hands you the controls: ←/→/↓ move, ↑ or X and Z rotate, Space hard drops,
C holds, P pauses, Esc gives control back to the AI. The outline then shows where the solver would put
your piece (and tells you when it would hold first).

## How it works

- `board.py`: 10x20 board, rows stored as bitmasks; line clears, column heights.
- `pieces.py`: the 7 tetrominoes, their 4 SRS rotation states and wall-kick tables.
- `moves.py`: breadth-first search over (rotation, x, y) reachable from spawn; records the key path
  to each placement and flags T-spins (3-corner rule).
- `evaluate.py`: features — landing height, rows cleared, row/column transitions, holes, well sums.
- `solver.py`: picks the highest-scoring placement for the current piece or the held one, summed with
  the best follow-up for whichever piece comes next (or is then in hold).
  Quad strategy scores the stack as if the well column were a wall, rewards 4-line clears, penalises
  smaller clears (less as the stack grows) and anything left in the well. Above height 14 it falls
  back to plain survival scoring.
- `game.py`: game loop with a 7-bag randomizer, a hold slot and scoring.
- `gui.py`: tkinter window that animates each placement along its key path.
- `tune.py`: cross-entropy search over the weights and quad settings, maximising average score
  with the default setup (quad strategy, look-ahead, hold), games run in parallel. An 8-generation
  run matched but did not beat the current defaults on unseen seeds, so they were kept.

## Assumptions

- One hold per piece; no 180° rotation. The search starts just above the stack instead of at spawn.
- Look-ahead re-scores only the 3 best placements against the next piece (wider made no difference).
- Pieces spawn above the board; the game ends when no placement fits.
- Scoring: 100/300/500/800 for 1–4 lines; T-spins 400/800/1200/1600 for 0–3 lines.

Over five 1000-piece games (`tools/bench.py`) the default (quad strategy, look-ahead and hold on) never topped out and
99% of its lines came from quads (71% without hold). It runs at roughly 50 pieces/s;
`--no-hold` or `--no-lookahead` are faster.
