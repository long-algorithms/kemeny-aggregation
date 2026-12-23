"""Keep the worked example, Python interface and documented CLI output in sync."""

import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "python"))
from kemeny import aggregate

exe = sys.argv[1]
profile = (root / "examples/committee.txt").read_text()
rows = [list(map(int, row.split())) for row in profile.splitlines()[1:]]
ballots = [[None if x == -1 else x for x in row[1:]] for row in rows]
expected = json.loads(
    (root / "README.md").read_text().split("```json\n")[1].split("```")[0]
)
actual = subprocess.check_output([exe, "--profile"], input=profile, text=True)
assert json.loads(actual) == expected
for strict, optimum in [(False, 9), (True, 11)]:
    result = aggregate(ballots, [row[0] for row in rows], strict=strict, executable=exe)
    assert result["exact"] and result["lower"] == result["upper"] == optimum
    assert len(set(result["ranks"])) == (5 if strict else 4)
