"""In-process kernel timings. Verify scores independently from ballot signs."""

import csv
import random
import subprocess
import sys

from instances import press, serialize, synthetic

sys.path[:0] = ["examples", "python"]
from certificate import costs, state
from scouts import scouts


def strict_scouts(n):
    rng = random.Random(42)
    rows = []
    for _ in range(60):
        seen = rng.sample(range(n), min(15, n))
        rng.shuffle(seen)
        rows.append((1, [seen.index(i) if i in seen else -1 for i in range(n)]))
    return rows


def cases():
    yield "scouts", scouts()[0], False, 613
    for n, opts in [(56, [26300, 26565, 26907]), (63, [34131, 33817, 35780])]:
        for seed, v in enumerate(opts):
            yield f"random-{n}-{seed}", synthetic(n, seed), False, v
    yield (
        "trend-30-1",
        [
            (w, [v + 30 * i // 100 if v >= 0 else -1 for i, v in enumerate(r)])
            for w, r in synthetic(100, 1)
        ],
        False,
        63735,
    )
    yield "press", press(), True, 0
    for n in (16, 50, 100):
        rows = strict_scouts(n)
        yield (
            f"strict-{n}",
            rows,
            True,
            (
                ""
                if n > 16
                else __import__("json").loads(
                    subprocess.check_output(
                        ["build/kemeny", "--profile", "--strict"],
                        input=serialize(rows),
                        text=True,
                    )
                )["upper"]
            ),
        )


w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["case", "n", "mode", "method", "median_us", "score", "optimum", "ranks"])
for name, rows, strict, opt in cases():
    n = len(rows[0][1])
    tab = costs(rows, n)
    result = subprocess.check_output(
        ["build/speed"] + (["strict"] if strict else []),
        input=serialize(rows),
        text=True,
    )
    for line in result.splitlines():
        method, us, val, ranks = line.split(",")
        r = list(map(int, ranks.split()))
        assert len(r) == n and (not strict or len(set(r)) == n)
        assert sum(v[state(r[i], r[j])] for (i, j), v in tab.items()) == int(val)
        if opt != "":
            assert int(val) >= opt
        w.writerow(
            [name, n, "strict" if strict else "weak", method, us, val, opt, ranks]
        )
        sys.stdout.flush()
