"""Compare a fixed search budget with an integer-checked LP dual."""

import csv
import json
import subprocess
import sys
import time
from pathlib import Path

from instances import serialize, synthetic

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs, state


def component_size(table, n):
    # Reachability by bitsets, independent of the solver's DFS.
    a = [1 << i for i in range(n)]
    for (i, j), (f, t, r) in table.items():
        if r > min(f, t):
            a[i] |= 1 << j
        if f > min(t, r):
            a[j] |= 1 << i
    for k in range(n):
        for i in range(n):
            if a[i] >> k & 1:
                a[i] |= a[k]
    return max(
        sum(bool(a[i] >> j & 1 and a[j] >> i & 1) for j in range(n)) for i in range(n)
    )


def run():
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["n", "seed", "scc", "lower", "upper", "ms", "ranks"])
    for n in [16, 18, 20, 22, 24, 28, 32, 40, 48, 56, 63]:
        for seed in range(3):
            rows = synthetic(n, seed)
            table = costs(rows, n)
            size = component_size(table, n)
            start = time.perf_counter_ns()
            x = json.loads(
                subprocess.check_output(
                    [
                        "build/kemeny",
                        "--profile",
                        "--limit",
                        "0",
                        "--budget",
                        "250000",
                        "--window",
                        "6",
                        "--restarts",
                        "3",
                    ],
                    input=serialize(rows),
                    text=True,
                )
            )
            ms = (time.perf_counter_ns() - start) / 1e6
            r = x["ranks"]
            assert (
                sum(v[state(r[i], r[j])] for (i, j), v in table.items()) == x["upper"]
            )
            w.writerow(
                [
                    n,
                    seed,
                    size,
                    x["lower"],
                    x["upper"],
                    round(ms, 3),
                    " ".join(map(str, r)),
                ]
            )
            sys.stdout.flush()


if __name__ == "__main__":
    run()
