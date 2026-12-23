"""After benchmarks/certified.py and trend.py, replay all generated proofs."""

from pathlib import Path
import csv
from replay import replay

for name in ("certified", "trend"):
    with Path(f"benchmarks/results/{name}.csv").open() as handle:
        for row in csv.DictReader(handle):
            n, s = int(row["n"]), int(row["seed"])
            shift = int(row.get("shift", 0))
            path = (
                f"build/shift-{shift}-{s}.json" if shift else f"build/cert-{n}-{s}.json"
            )
            lo, hi = replay(n, s, path, shift)
            if (lo, hi) != (int(row["lower"]), int(row["upper"])):
                raise ValueError(f"{path} now has a different interval: {(lo, hi)}")
    print(name, "certificates checked")
