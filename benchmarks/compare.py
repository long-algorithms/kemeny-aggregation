"""End-to-end API timings, with imports and one warmup excluded."""

import csv
import json
import subprocess
import sys
import time
from itertools import permutations
from pathlib import Path

import numpy as np
from corankco import Dataset, Ranking, ScoringScheme
from corankco.algorithms.exact.exactalgorithmpulp import ExactAlgorithmPulp
from instances import profiles, serialize, synthetic
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs, state, verify


def program(exe, rows, flags):
    return json.loads(
        subprocess.check_output(
            [exe, "--profile", *flags], input=serialize(rows), text=True
        )
    )


def corank(rows):
    ballots = []
    for w, r in rows:
        groups = [
            {i for i, v in enumerate(r) if v == level}
            for level in sorted(set(r) - {-1})
        ]
        if groups:
            ballots.extend([Ranking(groups)] * w)
    sol = ExactAlgorithmPulp().compute_consensus_rankings(
        Dataset(ballots), ScoringScheme.get_induced_measure_scoring_scheme_p(0.5), True
    )
    r = [-1] * len(rows[0][1])
    for b, group in enumerate(sol.consensus_rankings[0]):
        for item in group:
            r[item.value] = b
    assert -1 not in r
    return dict(ranks=r, upper=2 * sol.kemeny_score)


def model(rows, relax=False, strict=False, seconds=None):
    # x[i,j]=1 iff i ranks at least as high as j.
    n = len(rows[0][1])
    idx = {e: k for k, e in enumerate(permutations(range(n), 2))}
    v = np.zeros(len(idx))
    offset = 0
    ii = []
    jj = []
    vv = []
    lo = []
    hi = []

    def add(row, l, u):
        for e, a in row:
            ii.append(len(lo))
            jj.append(idx[e])
            vv.append(a)
        lo.append(l)
        hi.append(u)

    for (i, j), (f, t, r) in costs(rows, n).items():
        offset += f + r - t
        v[idx[i, j]] = t - r
        v[idx[j, i]] = t - f
        add([((i, j), 1), ((j, i), 1)], 1, 1 if strict else 2)
    for i, j, k in permutations(range(n), 3):
        add([((i, j), 1), ((j, k), 1), ((i, k), -1)], -np.inf, 1)
    mat = coo_matrix((vv, (ii, jj)), shape=(len(lo), len(idx))).tocsc()
    out = milp(
        v,
        integrality=int(not relax),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(mat, lo, hi),
        options={"mip_rel_gap": 0, **({"time_limit": seconds} if seconds else {})},
    )
    if not out.success:
        raise RuntimeError(out.message)
    value = out.fun + offset
    if relax:
        return round(value, 6)
    r = [sum(round(out.x[idx[j, i]]) for j in range(n) if i != j) for i in range(n)]
    assert abs(value - round(value)) < 1e-5
    return dict(upper=round(value), ranks=r)


def bench():
    methods = {
        "old": lambda r: program("build/base", r, []),
        "hybrid": lambda r: program("build/kemeny", r, []),
        "no_probe": lambda r: program("build/kemeny", r, ["--no-probe"]),
        "highs": model,
        "corankco": corank,
    }
    for fn in methods.values():
        fn(synthetic(6, 33))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "case",
            "n",
            "rep",
            "method",
            "ms",
            "score",
            "pair",
            "disjoint",
            "packed",
            "lp",
            "greedy",
            "windows",
            "ranks",
        ]
    )
    for name, rows in profiles():
        n = len(rows[0][1])
        table = costs(rows, n)
        cert = program("build/kemeny", rows, ["--certificate"])
        verify(table, n, cert)
        opt = cert["upper"]
        assert cert["exact"]
        lp = model(rows, True)
        assert max(cert["packed"], cert["disjoint"]) <= lp + 1e-5 <= opt + 2e-5
        greedy = program("build/kemeny", rows, ["--limit", "0"])["upper"]
        windows = program(
            "build/kemeny", rows, ["--limit", "0", "--window", "6", "--restarts", "3"]
        )["upper"]
        assert opt <= windows <= greedy
        for rep in range(3):
            keys = list(methods)
            for key in keys[rep:] + keys[:rep]:
                start = time.perf_counter_ns()
                a = methods[key](rows)
                ms = (time.perf_counter_ns() - start) / 1e6
                r = a["ranks"]
                val = sum(row[state(r[i], r[j])] for (i, j), row in table.items())
                assert val == a["upper"] == opt and a.get("exact", True), (
                    key,
                    name,
                    val,
                    a,
                    opt,
                )
                writer.writerow(
                    [
                        name,
                        n,
                        rep,
                        key,
                        round(ms, 4),
                        val,
                        cert["pair"],
                        cert["disjoint"],
                        cert["packed"],
                        lp,
                        greedy,
                        windows,
                        " ".join(map(str, r)),
                    ]
                )
                sys.stdout.flush()
        print(name, opt, file=sys.stderr)


if __name__ == "__main__":
    bench()
