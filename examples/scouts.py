"""Synthetic cross-checking reports. No real players or scouting data."""

import random
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs


def scouts():
    rng = random.Random(47)
    ability = list(range(100))
    rng.shuffle(ability)
    reports = []
    for _ in range(60):
        # Seven players in a well-covered league and eight elsewhere.
        seen = rng.sample(range(25), 7) + rng.sample(range(25, 100), 8)
        r = [-1] * 100
        for i in seen:
            r[i] = (ability[i] + rng.randrange(-9, 10) + 9) // 6
        reports.append((1, r))
    return reports, ability


if __name__ == "__main__":
    reports, ability = scouts()
    if "--profile" in sys.argv:
        print(100, len(reports))
        for w, r in reports:
            print(w, *r)
        sys.exit()
    from collections import Counter

    from dual import certify

    counts = Counter(i for w, r in reports for i, x in enumerate(r) if x >= 0)
    coverage = Counter(
        e
        for w, r in reports
        for e in combinations([i for i, x in enumerate(r) if x >= 0], 2)
    )
    print("distinct pairs", len(coverage), "unseen pairs", 4950 - len(coverage))
    ans = certify(costs(reports, 100), 100, nodes=31)
    ranks = ans["ranks"]
    print("bounds", ans["lower"], ans["upper"], "nodes", ans["nodes"])
    print("player, tier (zero-based), reports, simulated ability rank (zero-based)")
    for i in sorted(range(100), key=ranks.__getitem__)[:10]:
        print(i, ranks[i], counts[i], ability[i])
    for i, j in combinations(range(100), 2):
        if (
            not coverage[i, j]
            and abs(ranks[i] - ranks[j]) == 1
            and ranks.count(ranks[i]) == ranks.count(ranks[j]) == 1
        ):
            print("adjacent players interchangeable at no cost", i, j)
    if "--save" in sys.argv:
        import json

        Path("build").mkdir(exist_ok=True)
        Path("build/scouts.json").write_text(json.dumps(ans, separators=(",", ":")))
