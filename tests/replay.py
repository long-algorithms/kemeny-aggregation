"""Standalone verifier. No solver, project modules or numerical dependencies."""

import gzip
import json
import random
import sys
from itertools import combinations
from pathlib import Path


def replay(n, seed, file, shift=0):
    rng = random.Random(seed)
    ballots = [
        [-1 if rng.random() < 0.1 else rng.randrange(n // 2) for _ in range(n)]
        for _ in range(25)
    ]
    ballots = [
        [v + shift * i // n if v >= 0 else -1 for i, v in enumerate(r)] for r in ballots
    ]
    return check(ballots, n, file)


def check(ballots, n, file):
    raw = Path(file).read_bytes()
    ans = json.loads(gzip.decompress(raw) if str(file).endswith(".gz") else raw)
    r = ans["ranks"]
    if len(r) != n or any(type(v) is not int for v in r):
        raise ValueError("ranks")
    # Explicit costs indexed by the pair of truth values i<=j and j<=i.
    values = {}
    score = 0
    for i, j in combinations(range(n), 2):
        profile = [(b[i], b[j]) for b in ballots if min(b[i], b[j]) >= 0]
        costs = {
            (a, b): sum(((x <= y) != a) + ((y <= x) != b) for x, y in profile)
            for a, b in [(0, 1), (1, 1), (1, 0)]
        }
        values[i, j] = costs
        score += costs[r[i] <= r[j], r[j] <= r[i]]

    def visit(tree, fixed):
        if "split" in tree:
            i, j = tree["split"]
            if (
                type(i) != int
                or type(j) != int
                or not 0 <= i < n
                or not 0 <= j < n
                or i == j
                or (i, j) in fixed
            ):
                raise ValueError("split")
            a, b = tree["children"]
            return min(visit(a, {**fixed, (i, j): 0}), visit(b, {**fixed, (i, j): 1}))
        scale = tree["scale"]
        if type(scale) != int or scale <= 0:
            raise ValueError("scale")
        prices = {
            e: {s: scale * v for s, v in row.items()} for e, row in values.items()
        }
        total = 0
        for i, j, k, w in tree["multipliers"]:
            if any(type(x) != int for x in [i, j, k, w]) or len({i, j, k}) < 3 or w < 0:
                raise ValueError("multiplier")
            total -= w
            for u, v, d in [(i, k, -w), (i, j, w), (j, k, w)]:
                row = prices[min(u, v), max(u, v)]
                for s in row:
                    row[s] += d * s[int(u > v)]
        for (i, j), row in prices.items():
            total += min(
                v
                for (a, b), v in row.items()
                if fixed.get((i, j), a) == a and fixed.get((j, i), b) == b
            )
        return divmod(total, scale)[0] + int(total % scale != 0)

    bound = visit(ans["proof"], {})
    if (
        bound != ans["lower"]
        or score != ans["upper"]
        or bound > score
        or ans["exact"] != (score == bound)
    ):
        raise ValueError("proof does not support reported result")
    return bound, score


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(
            replay(
                int(sys.argv[1]),
                int(sys.argv[2]),
                sys.argv[3],
                int(sys.argv[4]) if len(sys.argv) > 4 else 0,
            )
        )
    else:
        examples = Path(__file__).resolve().parents[1] / "examples"
        raw = (examples / "scouts.txt").read_text().splitlines()
        reports = [list(map(int, line.split())) for line in raw[1:]]
        if (
            raw[0] != "100 60"
            or len(reports) != 60
            or any(
                w != 1 or len(row) != 100 or sum(x >= 0 for x in row) != 15
                for w, *row in reports
            )
        ):
            raise ValueError("scout profile")
        ballots = [r[1:] for r in reports]
        if check(ballots, 100, examples / "proofs/scouts.json") != (613, 613):
            raise ValueError("scouting score")
        print("Verified scouting example, optimum=613")
        for n, seed, opt in [
            (40, 2, 13153),
            (56, 0, 26300),
            (56, 1, 26565),
            (56, 2, 26907),
            (63, 0, 34131),
            (63, 1, 33817),
            (63, 2, 35780),
            (100, 1, 63735),
        ]:
            name = (
                f"{n}-{seed}.json.gz"
                if n in (56, 63)
                else ("40-2.json" if n == 40 else "100-1-30.json")
            )
            file = Path(__file__).resolve().parents[1] / "examples/proofs" / name
            if replay(n, seed, file, 30 if n == 100 else 0) != (opt, opt):
                raise ValueError("wrong optimum")
            print(f"Verified n={n}, seed={seed}, optimum={opt}")
