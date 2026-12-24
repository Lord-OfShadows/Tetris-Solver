"""Play several seeded games in parallel and report survival, quad share, score and speed."""
import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tetris_solver.game import play  # noqa: E402
from tetris_solver.solver import Solver  # noqa: E402


def run(args):
    seed, a = args
    t = time.perf_counter()
    r = play(Solver(lookahead=a.lookahead, strategy=a.strategy), seed=seed, max_pieces=a.pieces,
             use_hold=a.hold)
    return r, time.perf_counter() - t


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--games", type=int, default=6)
    p.add_argument("--pieces", type=int, default=1000)
    p.add_argument("--seed", type=int, default=0, help="first seed; games use seed, seed+1, ...")
    p.add_argument("--strategy", choices=["quad", "survival"], default="quad")
    p.add_argument("--no-hold", dest="hold", action="store_false")
    p.add_argument("--no-lookahead", dest="lookahead", action="store_false")
    p.add_argument("--jobs", type=int, default=None)
    a = p.parse_args(argv)

    with ProcessPoolExecutor(a.jobs) as ex:
        results = list(ex.map(run, [(a.seed + g, a) for g in range(a.games)]))
    for g, (r, dt) in enumerate(results):
        share = 400 * r.clears[4] / r.lines if r.lines else 0
        print(f"seed {a.seed + g:>4}: pieces {r.pieces:>5}  lines {r.lines:>5}  quads {share:5.1f}%  "
              f"score {r.score:>8,}  {r.pieces / dt:6.1f} pieces/s")
    lines = sum(r.lines for r, _ in results)
    quads = sum(r.clears[4] for r, _ in results)
    print(f"total: topped out {sum(r.pieces < a.pieces for r, _ in results)}/{a.games}  lines {lines}  "
          f"quads {400 * quads / max(1, lines):.1f}% of lines  score {sum(r.score for r, _ in results):,}  "
          f"avg {sum(r.pieces for r, _ in results) / sum(dt for _, dt in results):.1f} pieces/s per game")


if __name__ == "__main__":
    main()
