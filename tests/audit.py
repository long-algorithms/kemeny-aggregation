"""Independent ordered-partition oracle. No subset DP, SCC or C++ scoring."""

import json
import random
import subprocess
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs, state, verify

exe = sys.argv[1] if len(sys.argv) > 1 else None


def run(data, *args):
    return json.loads(subprocess.check_output([exe, *args], input=data, text=True))


def ordered(n, strict):
    if not n:
        yield ()
        return
    for r in ordered(n - 1, strict):
        k = max(r, default=-1) + 1
        if not strict:
            for i in range(k):
                yield r + (i,)
        for i in range(k + 1):
            yield tuple(v + int(v >= i) for v in r) + (i,)


def audit(n, table, strict, options):
    text = str(n) + "\n" + "".join("%d %d %d\n" % tuple(row) for row in table.values())

    def value(r):
        return sum(row[state(r[i], r[j])] for (i, j), row in table.items())

    best = min(map(value, ordered(n, strict)))
    for args in options:
        x = run(text, "--certificate", *(["--strict"] if strict else []), *args)
        lower, upper = verify(table, n, x, strict)
        assert x["lower"] <= best <= upper and lower <= best and x["disjoint"] <= best
        assert x["exact"] == (x["lower"] == upper)
        if not args or "--limit" not in args or "1000000" in args:
            assert x["exact"]
        if x["charges"]:
            x["charges"][0][-1] += 1000
            try:
                verify(table, n, x, strict)
            except ValueError:
                pass
            else:
                raise RuntimeError("corrupted certificate accepted")


def main():
    rng = random.Random(84317)
    for n in (3, 4, 5, 6, 7):
        for _ in range(6):
            table = {
                e: [rng.randrange(8) for _ in range(3)]
                for e in combinations(range(n), 2)
            }
            for strict in (True, False):
                audit(
                    n,
                    table,
                    strict,
                    [
                        [],
                        ["--limit", "0", "--budget", "1000000", "--cache", "0"],
                        ["--limit", "0", "--budget", str(rng.randrange(1, 30))],
                        ["--window", "4", "--restarts", "2"],
                    ],
                )
    rows = [(2, [0, 1, -1]), (1, [1, 1, 0])]
    profile = "3 2\n2 0 1 -1\n1 1 1 0\n"
    a = run(profile, "--profile", "--certificate")
    assert a == run(
        "3 4\n0 1 -1 2\n0 1 0 1\n0 2 1 1\n2 1 -1 1\n", "--pairs", "--certificate"
    )
    verify(costs(rows, 3), 3, a)
    assert run(profile, "--profile", "--bottom") == run(
        profile.replace("-1", "2"), "--profile"
    )
    if len(sys.argv) > 2:
        from native import Solver

        solver = Solver(sys.argv[2])
        for strict in (True, False):
            for budget in (0, 50):
                for n in (2, 8, 15):
                    rs = [[rng.randrange(-1, 6) for _ in range(n)] for _ in range(15)]
                    data = f"{n} 15\n" + "".join(
                        "1 " + " ".join(map(str, r)) + "\n" for r in rs
                    )
                    assert solver.aggregate(
                        rs, strict=strict, limit=9, budget=budget
                    ) == run(
                        data,
                        "--profile",
                        "--limit",
                        "9",
                        "--budget",
                        str(budget),
                        *(["--strict"] if strict else []),
                    )
    print("Ordered partitions, partial searches, certificates and input checks passed")


if __name__ == "__main__":
    main()
