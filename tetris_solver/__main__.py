import argparse
import sys
import time

from .evaluate import Weights
from .game import play
from .solver import Solver


def main(argv=None):
    p = argparse.ArgumentParser(prog="tetris_solver", description="Watch the AI play Tetris.")
    p.add_argument("--headless", action="store_true", help="run without the window and print stats")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--pieces", type=int, default=1000)
    p.add_argument("--no-lookahead", dest="lookahead", action="store_false", help="ignore the next piece")
    p.add_argument("--strategy", choices=["quad", "survival"], default="quad")
    p.add_argument("--no-hold", dest="hold", action="store_false", help="never use the hold slot")
    p.add_argument("--show", action="store_true", help="render each step in the terminal")
    p.add_argument("--weights", type=str, default=None, help="6 comma-separated floats")
    p.add_argument("--delay", type=float, default=0.03)
    a = p.parse_args(argv)
    if not (a.headless or a.show):
        from .gui import main as gui
        return gui()

    def step(board, piece, move, r):
        sys.stdout.write("\x1b[H\x1b[J")
        print(board)
        print(f"piece {piece.name}  pieces {r.pieces}  lines {r.lines}  score {r.score}")
        time.sleep(a.delay)

    t = time.perf_counter()
    weights = Weights.from_list(map(float, a.weights.split(","))) if a.weights else None
    r = play(Solver(weights, lookahead=a.lookahead, strategy=a.strategy), seed=a.seed, max_pieces=a.pieces,
             on_step=step if a.show else None, use_hold=a.hold)
    dt = time.perf_counter() - t
    print(f"pieces={r.pieces} lines={r.lines} score={r.score} clears={r.clears} tspins={r.tspins} "
          f"time={dt:.1f}s ({r.pieces / dt:.0f} pieces/s)")


if __name__ == "__main__":
    main()
