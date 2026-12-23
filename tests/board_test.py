"""Check against all weak orders with a direct report-by-report loss."""

import random
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import ordered

from python.board import board


def reference(ballots, weights, scheme, strict):
    reported = []
    active = set()
    for weight, r in zip(weights, ballots):
        pairs = list(
            combinations([i for i, v in enumerate(r) if v is not None and v >= 0], 2)
        )
        for i, j in pairs:
            if not weight:
                continue
            active.update([i, j])
            w = Fraction(weight, len(pairs) if scheme == "scout" else 1)
            reported.append((i, j, w, r[i] <= r[j], r[j] <= r[i]))
    active = sorted(active)
    best = None
    winners = []
    for rank in ordered(len(active), strict):
        x = dict(zip(active, rank))
        score = sum(
            w * (((x[i] <= x[j]) != a) + ((x[j] <= x[i]) != b))
            for i, j, w, a, b in reported
        )
        if best is None or score < best:
            best = score
            winners = []
        if score == best:
            winners.append(rank)
    spans = []
    for i in range(len(active)):
        spans.append(
            [
                min(1 + sum(t < r[i] for t in r) for r in winners),
                max(sum(t <= r[i] for t in r) for r in winners),
            ]
        )
    return best, spans, active


def main():
    rng = random.Random(433)
    count = 0
    for n in range(1, 6):
        for _ in range(8):
            ballots = [
                [rng.choice([None, -1, 0, 1, 2]) for _ in range(n)] for _ in range(6)
            ]
            weights = [rng.randrange(4) for r in ballots]
            for scheme in ("comparison", "scout"):
                for strict in (False, True):
                    opt, spans, active = reference(ballots, weights, scheme, strict)
                    x = board(ballots, weights, weighting=scheme, strict=strict)
                    assert x["lower"] == x["upper"] == opt * x["denominator"]
                    assert spans == [x["players"][i]["outer"] for i in active]
                    assert all(
                        p["tier"] is None
                        for i, p in enumerate(x["players"])
                        if i not in active
                    )
                    if "--lp" in sys.argv and active:
                        y = board(
                            ballots,
                            weights,
                            weighting=scheme,
                            strict=strict,
                            method="dual",
                        )
                        assert y["lower"] <= opt * y["denominator"] <= y["upper"]
                        for i, (a, b) in zip(active, spans):
                            p = y["players"][i]
                            assert p["outer"][0] <= a <= b <= p["outer"][1]
                            if p["attained"]:
                                assert a <= p["attained"][0] <= p["attained"][1] <= b
                    count += 1
    a = [[0, 1, 2, 3], [0, 1, 2, 3], [1, 0, None, None]]
    assert board(a)["players"][0]["tier"] == 1
    assert board(a, weighting="scout")["players"][1]["tier"] == 1
    x = board([[None, None, 0], [None, None, None]])
    assert [p["status"] for p in x["players"]] == [
        "unevaluated",
        "unevaluated",
        "uncompared",
    ]
    # Disconnected groups can interleave, though each group has a fixed order.
    assert [p["outer"] for p in board([[0, 1, -1, -1], [-1, -1, 0, 1]])["players"]] == [
        [1, 3],
        [2, 4],
        [1, 3],
        [2, 4],
    ]
    print(count, "weighted profile checks passed")


if __name__ == "__main__":
    main()
