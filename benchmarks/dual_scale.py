"""Score and verify both ends of every LP interval from the raw profile."""

import csv
import sys
import time
from pathlib import Path

from instances import synthetic

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs, dual_bound, state
from dual import certify


def run():
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        ["n", "seed", "lower", "upper", "ms", "rounds", "cuts", "multipliers", "ranks"]
    )
    for n in [16, 18, 20, 22, 24, 28, 32, 40, 48, 56, 63, 80, 100]:
        for seed in range(3):
            rows = synthetic(n, seed)
            start = time.perf_counter_ns()
            table = costs(rows, n)
            x = certify(table, n)
            ms = (time.perf_counter_ns() - start) / 1e6
            r = x["ranks"]
            assert (
                sum(v[state(r[i], r[j])] for (i, j), v in table.items()) == x["upper"]
            )
            assert dual_bound(table, n, x["proof"]) == x["lower"]
            w.writerow(
                [
                    n,
                    seed,
                    x["lower"],
                    x["upper"],
                    round(ms, 3),
                    x["rounds"],
                    x["cuts"],
                    len(x["proof"]["multipliers"]),
                    " ".join(map(str, r)),
                ]
            )
            sys.stdout.flush()


if __name__ == "__main__":
    run()
