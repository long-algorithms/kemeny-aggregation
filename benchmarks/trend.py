"""A controlled signal added to the same noisy ballots."""

import csv
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs
from dual import certify
from instances import serialize, synthetic
from scale import component_size


def run():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["n", "seed", "shift", "scc", "cpp", "lower", "upper", "nodes", "ms"])
    for shift in (100, 50, 30, 20, 15, 10):
        for seed in range(3):
            n = 100
            rows = [
                (w, [v + shift * i // n if v >= 0 else -1 for i, v in enumerate(r)])
                for w, r in synthetic(n, seed)
            ]
            tab = costs(rows, n)
            t = time.perf_counter()
            x = json.loads(
                subprocess.check_output(
                    ["build/kemeny", "--profile", "--window", "8", "--restarts", "15"],
                    input=serialize(rows),
                    text=True,
                )
            )
            a = certify(tab, n, nodes=31, initial=x["ranks"])
            ms = (time.perf_counter() - t) * 1000
            out.writerow(
                [
                    n,
                    seed,
                    shift,
                    component_size(tab, n),
                    x["upper"],
                    a["lower"],
                    a["upper"],
                    a["nodes"],
                    round(ms, 3),
                ]
            )
            sys.stdout.flush()
            Path(f"build/shift-{shift}-{seed}.json").write_text(
                json.dumps(a, separators=(",", ":"))
            )


if __name__ == "__main__":
    run()
