"""Cross-entropy search over heuristic weights (and quad settings) maximising average game score."""
import argparse
import random
import statistics
from concurrent.futures import ProcessPoolExecutor
from dataclasses import astuple, fields

from .evaluate import QuadParams, Weights
from .game import play
from .solver import Solver

QUAD_FIELDS = ("quad_bonus", "small_clear_penalty", "well_cell_penalty")


def split(vec, strategy):
    n = len(fields(Weights))
    weights = Weights.from_list(vec[:n])
    quad = QuadParams(**dict(zip(QUAD_FIELDS, vec[n:]))) if strategy == "quad" else None
    return weights, quad


def initial(strategy):
    vec = list(astuple(Weights()))
    if strategy == "quad":
        vec += [getattr(QuadParams(), f) for f in QUAD_FIELDS]
    return vec


def fitness(job):
    vec, cfg, seeds = job
    weights, quad = split(vec, cfg["strategy"])
    solver = Solver(weights, lookahead=cfg["lookahead"], strategy=cfg["strategy"], quad=quad)
    return statistics.mean(
        play(solver, seed=s, max_pieces=cfg["pieces"], use_hold=cfg["hold"]).score for s in seeds
    )


def tune(generations=6, population=16, elite=0.25, games=2, pieces=300, strategy="quad",
         lookahead=True, hold=True, seed=0, jobs=None, log=print):
    rng = random.Random(seed)
    cfg = dict(strategy=strategy, lookahead=lookahead, hold=hold, pieces=pieces)
    mean = initial(strategy)
    std = [max(abs(v) * 0.3, 1.0) for v in mean]
    n_elite = max(2, int(population * elite))
    with ProcessPoolExecutor(jobs) as ex:
        for gen in range(generations):
            seeds = [seed * 10_000 + gen * 100 + g for g in range(games)]
            samples = [mean] + [[rng.gauss(m, s) for m, s in zip(mean, std)] for _ in range(population - 1)]
            scores = list(ex.map(fitness, [(v, cfg, seeds) for v in samples]))
            ranked = sorted(zip(scores, samples), key=lambda t: t[0], reverse=True)
            top = [v for _, v in ranked[:n_elite]]
            mean = [statistics.mean(c) for c in zip(*top)]
            std = [statistics.pstdev(c) + 0.05 * abs(m) for c, m in zip(zip(*top), mean)]
            log(f"gen {gen}: best {ranked[0][0]:,.0f}  current mean {scores[0]:,.0f}  "
                f"elite avg {statistics.mean(f for f, _ in ranked[:n_elite]):,.0f}")
    return split(mean, strategy)


def main(argv=None):
    p = argparse.ArgumentParser(prog="tetris_solver.tune", description=__doc__)
    p.add_argument("--generations", type=int, default=6)
    p.add_argument("--population", type=int, default=16)
    p.add_argument("--games", type=int, default=2)
    p.add_argument("--pieces", type=int, default=300)
    p.add_argument("--strategy", choices=["quad", "survival"], default="quad")
    p.add_argument("--no-hold", dest="hold", action="store_false")
    p.add_argument("--no-lookahead", dest="lookahead", action="store_false")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--jobs", type=int, default=None)
    a = p.parse_args(argv)
    weights, quad = tune(a.generations, a.population, games=a.games, pieces=a.pieces, strategy=a.strategy,
                         lookahead=a.lookahead, hold=a.hold, seed=a.seed, jobs=a.jobs)
    print(weights)
    if quad:
        print(quad)
    print("--weights=" + ",".join(f"{v:.4f}" for v in astuple(weights)))


if __name__ == "__main__":
    main()
