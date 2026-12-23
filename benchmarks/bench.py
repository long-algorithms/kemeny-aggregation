"""Small reproducible smoke benchmarks; not a competitive performance claim."""

import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "python"))
from kemeny import aggregate

exe = sys.argv[1] if len(sys.argv) > 1 else "./build/kemeny"
rng = random.Random(20261223)
print("n,regime,seconds,lower,upper,exact")
for n in (8, 12, 14, 16, 100):
    for regime in ("independent", "clustered"):
        if n == 100 and regime == "independent":
            continue
        rows = []
        for _ in range(25):
            if regime == "independent":
                row = [rng.randrange(max(2, n // 2)) for _ in range(n)]
            else:
                row = [4 * (i // 4) + rng.randrange(3) for i in range(n)]
            row = [None if rng.random() < 0.1 else x for x in row]
            rows.append(row)
        t = time.perf_counter()
        r = aggregate(rows, executable=exe)
        elapsed = time.perf_counter() - t
        print(f"{n},{regime},{elapsed:.6f},{r['lower']},{r['upper']},{r['exact']}")

# Fully strict observed rankings, missing entries but no reported ties.
for n in (16, 20, 22):
    rows = []
    for _ in range(25):
        r = list(range(n))
        rng.shuffle(r)
        rows.append([None if rng.random() < 0.1 else x for x in r])
    t = time.perf_counter()
    r = aggregate(rows, limit=n, executable=exe)
    print(
        f"{n},tie-free-partial,{time.perf_counter() - t:.6f},{r['lower']},{r['upper']},{r['exact']}"
    )
