"""Optional transitivity cuts. HiGHS proposes, integer arithmetic verifies."""

from itertools import combinations

import highspy as hs
import numpy as np

if __package__:
    from .certificate import dual_bound, state
else:
    from certificate import dual_bound, state


def certify(table, n, strict=False, rounds=60, nodes=1, initial=None):
    """Return a feasible order, exact lower bound and replayable multipliers."""
    if not 2 <= n <= 256 or rounds <= 0 or nodes < 1:
        raise ValueError("requires 2..256 items and positive rounds")
    pairs = list(combinations(range(n), 2))
    if set(table) != set(pairs) or any(
        len(v) != 3 or any(type(x) is not int or x < 0 for x in v)
        for v in table.values()
    ):
        raise ValueError("invalid costs")
    h = hs.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("solver", "simplex")
    idx = np.arange(n * n, dtype=np.int32).reshape(n, n)
    obj = np.zeros((n, n))
    # Normalize very large common denominators for floating LP proposals.
    # Restore their units in every integer-checked certificate.
    total = sum(max(v) for v in table.values())
    unit = max(1, (total + 10**10 - 1) // 10**10)
    for (i, j), (f, t, r) in table.items():
        obj[i, j] = (t - r) / unit
        obj[j, i] = (t - f) / unit

    def ok(status):
        if status == hs.HighsStatus.kError:
            raise RuntimeError("HiGHS model failure")

    ok(h.addVars(n * n, np.zeros(n * n), np.ones(n * n)))
    ok(h.changeColsCost(n * n, idx.ravel(), obj.ravel()))

    def add(cols, signs, lower):
        count = len(cols)
        size = len(signs)
        ok(
            h.addRows(
                count,
                np.full(count, lower),
                np.ones(count) if size == 3 or strict else np.full(count, 2.0),
                count * size,
                np.arange(count, dtype=np.int32) * size,
                cols.ravel(),
                np.tile(signs, count),
            )
        )

    i, j = np.triu_indices(n, 1)
    add(np.column_stack((idx[i, j], idx[j, i])), [1.0, 1.0], 1.0)
    triangles = []
    best = None

    def consider(r):
        nonlocal best
        if (
            len(r) != n
            or not all(type(i) is int for i in r)
            or (strict and len(set(r)) != n)
        ):
            raise ValueError("invalid incumbent")
        cost = sum(row[state(r[i], r[j])] for (i, j), row in table.items())
        if best is None or cost < best[0]:
            best = cost, r

    if initial is not None:
        consider(initial)
    visits = solves = 0

    def rounded(values):
        # Minimum cost partition of a fixed order. Each merge replaces
        # the forward cost by its tie cost, once per internal pair.
        perm = np.argsort(values, kind="stable")
        d = delta[perm, :][:, perm]
        suffix = np.triu(d, 1)[::-1, :].cumsum(axis=0)[::-1, :].cumsum(axis=1)
        dp = np.zeros(n + 1, dtype=object if unit > 1 else np.int64)
        first = np.zeros(n + 1, dtype=np.int32)
        for k in range(1, n + 1):
            v = dp[:k] + suffix[:k, k - 1]
            first[k] = v.argmin()
            dp[k] = v[first[k]]
        groups = np.empty(n, dtype=int)
        k = n
        while k:
            j = first[k]
            groups[perm[j:k]] = k
            k = j
        return np.unique(groups, return_inverse=True)[1].tolist()

    delta = np.zeros((n, n), dtype=object if unit > 1 else np.int64)
    for (i, j), (f, t, r) in table.items():
        delta[i, j] = t - f
        delta[j, i] = t - r

    def branch(fixed):
        nonlocal visits, solves
        visits += 1
        leaf = None
        for iteration in range(rounds):
            ok(h.run())
            solves += 1
            if h.getModelStatus() != hs.HighsModelStatus.kOptimal:
                # Even an infeasibility report needs proof. Retain a safe leaf.
                return leaf if leaf else {"scale": 1, "multipliers": []}
            sol = h.getSolution()
            x = np.array(sol.col_value).reshape(n, n)
            np.fill_diagonal(x, 1)
            sums = x.sum(axis=0)
            for labels in (sums.round(6),):
                r = (
                    np.unique(labels, return_inverse=True)[1].tolist()
                    if not strict
                    else np.argsort(np.argsort(labels)).tolist()
                )
                consider(r)
            if not strict and iteration == 0:
                consider(rounded(sums - x.sum(axis=1)))
            scale = 1000000
            proof = {
                "scale": scale,
                "multipliers": [
                    [*e, w]
                    for e, y in zip(triangles, sol.row_dual[len(pairs) :])
                    if (w := round(-y * scale) * unit) > 0
                ],
            }
            bound = dual_bound(table, n, proof, strict, fixed)
            if leaf is None or bound > strongest:
                leaf, strongest = proof, bound
            if strongest >= best[0] or iteration + 1 == rounds:
                return leaf
            cuts = []
            for j in range(n):
                i, k = np.where(x[:, j, None] + x[None, j, :] - x > 1.000001)
                cuts.extend((int(a), j, int(b)) for a, b in zip(i, k))
            if not fixed and len(triangles) > n * n:
                # Drop slack rows only. All recorded bounds remain valid.
                slack = np.array(sol.row_value[len(pairs) :]) < 0.999999
                drop = np.flatnonzero(slack)
                if len(drop) > len(triangles) // 5:
                    ok(h.deleteRows(len(drop), np.int32(drop + len(pairs))))
                    triangles[:] = [e for e, flag in zip(triangles, slack) if not flag]
            if not cuts:
                break
            if len(cuts) > n * n // 2:
                # Work first on comparisons that are expensive to change.
                a, b, c = np.array(cuts).T
                severity = x[a, b] + x[b, c] - x[a, c] - 1
                weight = np.minimum(
                    np.minimum(abs(obj[a, b]), abs(obj[b, c])), abs(obj[a, c])
                )
                keep = np.argsort(-severity * (weight + 1), kind="stable")[: n * n // 2]
                cuts = [cuts[l] for l in keep]
            i, j, k = np.array(cuts).T
            add(
                np.column_stack((idx[i, j], idx[j, k], idx[i, k])),
                [1.0, 1.0, -1.0],
                -hs.kHighsInf,
            )
            triangles.extend(cuts)
        if visits + 2 > nodes or len(fixed) >= 100:
            return leaf
        frac = np.minimum(x, 1 - x)
        gap = np.abs(sums[:, None] - sums[None, :])
        quality = frac * (1 + gap) * (1 + np.abs(obj)) ** 0.5
        i, j = map(int, np.unravel_index(quality.argmax(), frac.shape))
        if frac[i, j] < 1e-6 or (i, j) in fixed:
            return leaf
        # Both children cover all discrete solutions. Reuse the basis and
        # all cuts, which hold independently of the current variable fixing.
        children = [leaf, leaf]
        preferred = int(best[1][i] <= best[1][j])
        for v in (preferred, 1 - preferred):
            if visits >= nodes:
                break
            ok(h.changeColBounds(int(idx[i, j]), v, v))
            children[v] = branch({**fixed, (i, j): v})
            ok(h.changeColBounds(int(idx[i, j]), 0, 1))
        tree = {"split": [i, j], "children": children}
        return tree if dual_bound(table, n, tree, strict, fixed) > strongest else leaf

    proof = branch({})
    if best is None:
        raise RuntimeError("initial LP failed")
    bound = dual_bound(table, n, proof, strict)
    if bound > best[0]:
        raise ArithmeticError("inconsistent bounds")
    return dict(
        lower=bound,
        upper=best[0],
        ranks=best[1],
        exact=bound == best[0],
        proof=proof,
        rounds=solves,
        cuts=len(triangles),
        nodes=visits,
    )
