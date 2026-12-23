"""Cross-entropy method weight tuning. Uses a short board so games end quickly."""
import argparse
import random
import statistics

from .evaluate import Weights
from .game import play
from .solver import Solver


def fitness(weights, games, max_pieces, height, seed):
    s = Solver(Weights.from_list(weights))
    return statistics.mean(
        play(s, seed=seed + g, max_pieces=max_pieces, height=height).lines for g in range(games)
    )


def tune(generations=10, population=30, elite=0.2, games=3, max_pieces=500, height=12, seed=0, log=print):
    rng = random.Random(seed)
    n = len(Weights().as_list())
    mean = [0.0] * n
    std = [10.0] * n
    n_elite = max(2, int(population * elite))
    best = (float("-inf"), None)
    for gen in range(generations):
        samples = [[rng.gauss(m, s) for m, s in zip(mean, std)] for _ in range(population)]
        scored = sorted(((fitness(w, games, max_pieces, height, seed + gen * 1000), w) for w in samples),
                        key=lambda t: t[0], reverse=True)
        top = [w for _, w in scored[:n_elite]]
        mean = [statistics.mean(c) for c in zip(*top)]
        std = [statistics.pstdev(c) + max(0.0, 4.0 - gen) for c in zip(*top)]
        if scored[0][0] > best[0]:
            best = scored[0]
        log(f"gen {gen}: best {scored[0][0]:.1f} elite-mean "
            f"{statistics.mean(f for f, _ in scored[:n_elite]):.1f}")
    return Weights.from_list(best[1]), best[0]


def main(argv=None):
    p = argparse.ArgumentParser(prog="tetris_solver.tune")
    p.add_argument("--generations", type=int, default=10)
    p.add_argument("--population", type=int, default=30)
    p.add_argument("--games", type=int, default=3)
    p.add_argument("--max-pieces", type=int, default=500)
    p.add_argument("--height", type=int, default=12)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    w, f = tune(a.generations, a.population, games=a.games, max_pieces=a.max_pieces, height=a.height, seed=a.seed)
    print(f"best fitness {f:.1f}")
    print(w)


if __name__ == "__main__":
    main()
