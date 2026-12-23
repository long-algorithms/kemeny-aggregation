"""End-to-end improved exact method on the random series."""

import csv
import json
import subprocess
import sys
import time
from pathlib import Path

from instances import serialize, synthetic

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from certificate import costs
from dual import certify
from scale import component_size


def run():
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        ["n", "seed", "scc", "initial", "lower", "upper", "nodes", "ms", "ranks"]
    )
    for n in (16, 18, 20, 22, 24, 28, 32, 40, 48, 56, 63):
        for seed in range(3):
            rows = synthetic(n, seed)
            t = time.perf_counter_ns()
            table = costs(rows, n)
            x = json.loads(
                subprocess.check_output(
                    [
                        "build/kemeny",
                        "--profile",
                        "--limit",
                        "0",
                        "--restarts",
                        "200" if n >= 48 else "3",
                        "--window",
                        "8" if n >= 48 else "6",
                    ],
                    input=serialize(rows),
                    text=True,
                )
            )
            a = certify(table, n, nodes=401, initial=x["ranks"])
            ms = (time.perf_counter_ns() - t) / 1e6
            w.writerow(
                [
                    n,
                    seed,
                    component_size(table, n),
                    x["upper"],
                    a["lower"],
                    a["upper"],
                    a["nodes"],
                    round(ms, 3),
                    " ".join(map(str, a["ranks"])),
                ]
            )
            sys.stdout.flush()
            Path(f"build/cert-{n}-{seed}.json").write_text(
                json.dumps(a, separators=(",", ":"))
            )


if __name__ == "__main__":
    run()
