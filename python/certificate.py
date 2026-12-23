"""Replay a triangle certificate using only Python integer arithmetic."""

from itertools import combinations, product


def require(condition):
    if not condition:
        raise ValueError("invalid certificate")


def costs(ballots, n):
    """A ballot is a (weight, ranks) pair. Skip omissions."""
    result = {}
    for i, j in combinations(range(n), 2):
        row = [0] * 3
        for w, r in ballots:
            if r[i] < 0 or r[j] < 0:
                continue
            observed = (r[i] > r[j]) - (r[i] < r[j])
            for k in range(3):
                row[k] += w * abs((k - 1) - observed)
        result[i, j] = row
    return result


def state(a, b):
    return 1 + (a > b) - (a < b)


def verify(table, n, answer, strict=False):
    """Certifies packed <= optimum <= upper only. No trust in search flags."""
    ranks = answer["ranks"]
    require(len(ranks) == n and all(type(v) is int and 0 <= v < n for v in ranks))
    require(not strict or len(set(ranks)) == n)
    edges = list(combinations(range(n), 2))
    require(set(table) == set(edges))
    require(
        all(
            len(row) == 3 and all(type(x) is int and x >= 0 for x in row)
            for row in table.values()
        )
    )
    upper = sum(table[i, j][state(ranks[i], ranks[j])] for i, j in edges)
    require(upper == answer["upper"])
    slack = {}
    lower = 0
    for e, row in table.items():
        m = min(row[::2] if strict else row)
        slack[e] = [x - m for x in row]
        lower += m
    require(lower == answer["pair"])
    for i, j, k, g in answer["charges"]:
        require(
            all(type(x) is int for x in (i, j, k, g)) and 0 <= i < j < k < n and g > 0
        )
        triangle = [(i, j), (i, k), (j, k)]
        for a, b, c in product(range(3), repeat=3):
            if strict and len({a, b, c}) < 3:
                continue
            idx = [state(a, b), state(a, c), state(b, c)]
            require(sum(min(g, slack[e][s]) for e, s in zip(triangle, idx)) >= g)
        for e in triangle:
            slack[e] = [max(0, x - g) for x in slack[e]]
        lower += g
    require(lower == answer["packed"] and lower <= upper)
    return lower, upper


def dual_bound(table, n, proof, strict=False, fixed=None):
    """Check a transitivity dual. No floating point, LP package or search."""
    fixed = {} if fixed is None else fixed
    if "split" in proof:
        i, j = proof["split"]
        require(
            type(i) is int
            and type(j) is int
            and 0 <= i < n
            and 0 <= j < n
            and i != j
            and (i, j) not in fixed
        )
        require(len(proof["children"]) == 2)
        return min(
            dual_bound(table, n, child, strict, {**fixed, (i, j): v})
            for v, child in enumerate(proof["children"])
        )
    scale = proof["scale"]
    require(type(scale) is int and scale > 0)
    change = [[0] * n for _ in range(n)]
    value = 0
    for i, j, k, w in proof["multipliers"]:
        require(all(type(x) is int for x in (i, j, k, w)) and w >= 0)
        require(len({i, j, k}) == 3 and min(i, j, k) >= 0 and max(i, j, k) < n)
        change[i][j] += w
        change[j][k] += w
        change[i][k] -= w
        value -= w
    for i, j in combinations(range(n), 2):
        f, t, r = table[i, j]
        a, b = change[i][j], change[j][i]
        options = []
        if fixed.get((i, j), 1) == 1 and fixed.get((j, i), 0) == 0:
            options.append(scale * f + a)
        if fixed.get((j, i), 1) == 1 and fixed.get((i, j), 0) == 0:
            options.append(scale * r + b)
        if not strict and fixed.get((i, j), 1) == fixed.get((j, i), 1) == 1:
            options.append(scale * t + a + b)
        require(options)
        value += min(options)
    return -((-value) // scale)
