import itertools
import json
import random
import subprocess
import sys

sys.path.insert(0, "python")
from certificate import verify
from dual import certify

rng = random.Random(17)
calls = 0
for n in range(3, 12):
    for seed in range(32):
        tab = {
            e: [rng.randrange(17) for _ in range(3)]
            for e in itertools.combinations(range(n), 2)
        }
        data = (
            str(n) + "\n" + "".join("%d %d %d\n" % tuple(row) for row in tab.values())
        )
        for strict in [False, True]:
            flag = ["--strict"] if strict else []

            def solve(*args):
                return json.loads(
                    subprocess.check_output(
                        ["build/kemeny", "--certificate", *flag, *args],
                        input=data,
                        text=True,
                    )
                )

            opt = solve("--no-probe")
            verify(tab, n, opt, strict)
            assert opt["exact"]
            for budget in [rng.randrange(1, 600), 1000000]:
                x = solve(
                    "--limit",
                    "0",
                    "--budget",
                    str(budget),
                    "--cache",
                    str(rng.randrange(30)),
                )
                assert x["lower"] <= opt["upper"] <= x["upper"] and (
                    budget < 1000000 or x["exact"]
                )
                verify(tab, n, x, strict)
            y = certify(tab, n, strict, nodes=7)
            assert y["lower"] <= opt["upper"] <= y["upper"]
            calls += 1
print(calls, "strict/weak matched profiles")
