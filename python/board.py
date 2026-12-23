"""Incomplete reports, exact rational weights and optimal-position uncertainty.

Each row is one report. Only reported pairs enter the objective.
"""

import argparse
import json
import math
import subprocess
from fractions import Fraction
from itertools import combinations

from .certificate import costs, dual_bound, state


def prepare(ballots, weights=None, weighting="comparison"):
    if weighting not in ("comparison", "scout"):
        raise ValueError("unknown weighting")
    rows = [list(r) for r in ballots]
    n = len(rows[0]) if rows else 0
    w = list(weights) if weights is not None else [1] * len(rows)
    if len(w) != len(rows) or any(type(a) != int or a < 0 for a in w):
        raise ValueError("invalid weights")
    seen = [0] * n
    count = [[0] * n for _ in range(n)]
    used = []
    for a, r in zip(w, rows):
        if len(r) != n or any(x is not None and (type(x) != int or x < -1) for x in r):
            raise ValueError("invalid ballot")
        if not a:
            continue
        items = [i for i, v in enumerate(r) if v not in (None, -1)]
        for i in items:
            seen[i] += 1
        if len(items) < 2:
            continue
        for i, j in combinations(items, 2):
            count[i][j] += 1
            count[j][i] += 1
        used.append(
            (Fraction(a, math.comb(len(items), 2) if weighting == "scout" else 1), r)
        )
    active = [i for i in range(n) if any(count[i])]
    scale = math.lcm(*(a.denominator for a, r in used))
    profile = [
        (int(scale * a), [-1 if r[i] is None else r[i] for i in active])
        for a, r in used
    ]
    return active, seen, count, scale, costs(profile, len(active))


def optimal_slots(table, n, strict):
    """Trace every optimal edge of the full subset DAG, including tied optima."""
    size = 1 << n
    dp = [0] * size
    nexts = [[] for _ in range(size)]

    def bits(s):
        while s:
            bit = s & -s
            yield bit.bit_length() - 1
            s ^= bit

    for s in range(1, size):
        b = s
        while b:
            if not strict or b.bit_count() == 1:
                r = s ^ b
                cost = dp[r] + sum(table[i, j][1] for i, j in combinations(bits(b), 2))
                for i in bits(b):
                    for j in bits(r):
                        cost += table[i, j][0] if i < j else table[j, i][2]
                if not nexts[s] or cost < dp[s]:
                    dp[s] = cost
                    nexts[s] = []
                if cost == dp[s]:
                    nexts[s].append(b)
            b = (b - 1) & s
    reach = {size - 1}
    span = [[n, 1] for _ in range(n)]
    rank = [0] * n
    cursor = size - 1
    tier = 0
    for s in range(size - 1, 0, -1):
        if s not in reach:
            continue
        start = n - s.bit_count() + 1
        for b in nexts[s]:
            reach.add(s ^ b)
            for i in bits(b):
                span[i][0] = min(span[i][0], start)
                span[i][1] = max(span[i][1], start + b.bit_count() - 1)
        if s == cursor:
            b = nexts[s][0]
            for i in bits(b):
                rank[i] = tier
            cursor ^= b
            tier += 1
    return dp[-1], rank, span


def possible_slots(table, n, strict, upper, proof):
    """Conservative outer range from pair-state exclusion in each dual leaf."""
    possible = {e: set() for e in table}

    def visit(tree, fixed):
        if "split" in tree:
            for v, child in enumerate(tree["children"]):
                visit(child, {**fixed, tuple(tree["split"]): v})
            return
        scale = tree["scale"]
        z = [[0] * n for _ in range(n)]
        value = 0
        for i, j, k, w in tree["multipliers"]:
            z[i][j] += w
            z[j][k] += w
            z[i][k] -= w
            value -= w
        options = {}
        for (i, j), row in table.items():
            opts = {
                s: row[s] * scale + a * z[i][j] + b * z[j][i]
                for s, (a, b) in enumerate(((1, 0), (1, 1), (0, 1)))
                if (not strict or s != 1)
                and fixed.get((i, j), a) == a
                and fixed.get((j, i), b) == b
            }
            value += min(opts.values())
            options[i, j] = opts
        for e, opts in options.items():
            possible[e].update(
                s
                for s, v in opts.items()
                if value + v - min(opts.values()) <= scale * upper
            )

    visit(proof, {})
    # A forced chain remains strict if any one of its links is strict.
    weak = [1 << i for i in range(n)]
    ahead = [0] * n
    for (i, j), allowed in possible.items():
        if not allowed:
            raise ArithmeticError("empty relation domain")
        for a, b, opposite in ((i, j, 2), (j, i, 0)):
            if opposite not in allowed:
                weak[a] |= 1 << b
                if 1 not in allowed:
                    ahead[a] |= 1 << b
    for k in range(n):
        for i in range(n):
            if weak[i] >> k & 1:
                ahead[i] |= weak[k] if ahead[i] >> k & 1 else ahead[k]
                weak[i] |= weak[k]
    return [
        [1 + sum((m >> i) & 1 for m in ahead), n - ahead[i].bit_count()]
        for i in range(n)
    ]


def witnesses(table, r, strict):
    """Attained slots from all equal-cost single-player reinsertions."""
    n = len(r)

    def pair(i, j):
        return table[i, j] if i < j else table[j, i][::-1]

    out = []
    for i in range(n):
        others = [j for j in range(n) if i != j]
        levels = {v: b for b, v in enumerate(sorted({r[j] for j in others}))}
        k = len(levels)
        groups = [[0] * 4 for _ in levels]
        old = 0
        for j in others:
            row = pair(i, j)
            old += row[state(r[i], r[j])]
            g = groups[levels[r[j]]]
            for a in range(3):
                g[a] += row[a]
            g[3] += 1
        val = sum(g[0] for g in groups)
        lo, hi, pos = n, 1, 1
        for a, t, b, m in groups + [[0] * 4]:
            if val == old:
                lo = min(lo, pos)
                hi = max(hi, pos)
            if not strict and m and val - a + t == old:
                lo = min(lo, pos)
                hi = max(hi, pos + m)
            pos += m
            val += b - a
        out.append([lo, hi])
    return out


def board(
    ballots,
    weights=None,
    *,
    weighting="comparison",
    strict=False,
    method="auto",
    executable="./build/kemeny",
    nodes=31,
):
    active, seen, count, scale, table = prepare(ballots, weights, weighting)
    n = len(active)
    if method not in ("auto", "dual", "fast", "polish", "cpp"):
        raise ValueError("unknown method")
    proof = {"scale": 1, "multipliers": []}
    if not n or (method == "auto" and n <= 10):
        upper, r, span = optimal_slots(table, n, strict)
        lower = upper
        inner = span
    else:
        if method in ("dual", "auto"):
            from .dual import certify

            x = certify(table, n, strict, nodes=nodes)
            proof = x["proof"]
            if dual_bound(table, n, proof, strict) != x["lower"]:
                raise ArithmeticError("proof")
        else:
            data = (
                str(n)
                + "\n"
                + "".join("%d %d %d\n" % tuple(row) for row in table.values())
            )
            args = (
                [executable]
                + (["--strict"] if strict else [])
                + ([] if method == "cpp" else ["--" + method])
            )
            x = json.loads(subprocess.check_output(args, text=True, input=data))
        lower, upper, r = x["lower"], x["upper"], x["ranks"]
        span = possible_slots(table, n, strict, upper, proof)
        inner = witnesses(table, r, strict) if lower == upper else [None] * n
    if sum(row[state(r[i], r[j])] for (i, j), row in table.items()) != upper:
        raise ArithmeticError("witness score")
    idx = {i: j for j, i in enumerate(active)}
    players = []
    for i, c in enumerate(count):
        j = idx.get(i)
        players.append(
            dict(
                id=i,
                reports=seen[i],
                opponents=sum(v > 0 for v in c),
                comparisons=sum(c),
                status="ranked"
                if j is not None
                else ("uncompared" if seen[i] else "unevaluated"),
                tier=r[j] + 1 if j is not None else None,
                outer=span[j] if j is not None else None,
                attained=inner[j] if j is not None else None,
                endpoints_exact=j is not None and inner[j] == span[j],
            )
        )
    return dict(
        weighting=weighting,
        strict=strict,
        denominator=scale,
        lower=lower,
        upper=upper,
        exact=lower == upper,
        pairs_observed=sum(x > 0 for row in count for x in row) // 2,
        pairs_total=math.comb(len(count), 2),
        players=players,
    )


if __name__ == "__main__":
    import sys

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--weighting", choices=["comparison", "scout"], default="comparison"
    )
    parser.add_argument(
        "--method", choices=["auto", "dual", "cpp", "fast", "polish"], default="auto"
    )
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--nodes", type=int, default=31)
    args = parser.parse_args()
    n, m = map(int, sys.stdin.readline().split())
    rows = [list(map(int, line.split())) for line in sys.stdin if line.strip()]
    if n < 0 or m < 1 or len(rows) != m or any(len(r) != n + 1 for r in rows):
        parser.error("bad profile dimensions")
    print(
        json.dumps(
            board([r[1:] for r in rows], [r[0] for r in rows], **vars(args)), indent=2
        )
    )
