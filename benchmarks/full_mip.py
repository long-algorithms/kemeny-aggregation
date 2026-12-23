"""Full transitivity MIP on the scale series, with a per-solve time limit."""

import csv
import sys
import time

from certificate import costs, state
from compare import model
from instances import synthetic

w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["n", "seed", "status", "score", "ms"])
model(synthetic(6, 33))
for n in (16, 18, 20, 22, 24, 28, 32, 40, 48, 56, 63):
    for seed in range(3):
        rows = synthetic(n, seed)
        start = time.perf_counter_ns()
        try:
            x = model(rows, seconds=10)
            ms = (time.perf_counter_ns() - start) / 1e6
            r = x["ranks"]
            assert x["upper"] == sum(
                v[state(r[i], r[j])] for (i, j), v in costs(rows, n).items()
            )
            w.writerow([n, seed, "optimal", x["upper"], round(ms, 3)])
        except RuntimeError as exc:
            if "Time limit" not in str(exc):
                raise
            w.writerow(
                [
                    n,
                    seed,
                    "timeout",
                    "",
                    round((time.perf_counter_ns() - start) / 1e6, 3),
                ]
            )
        sys.stdout.flush()
