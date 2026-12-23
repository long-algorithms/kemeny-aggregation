"""Thin, dependency-free Python interface to the original C++ CLI."""

import json
import subprocess


def aggregate(
    ballots,
    weights=None,
    *,
    n=None,
    strict=False,
    limit=16,
    budget=0,
    executable="kemeny",
):
    """Input: integer ranks (0 best), ties allowed, None/-1 means missing.
    Returns lower/upper bounds, exact certificate flag, and zero-based ranks.
    """
    ballots = [list(row) for row in ballots]
    if n is None:
        n = len(ballots[0]) if ballots else 0
    weights = list(weights) if weights is not None else [1] * len(ballots)
    if len(weights) != len(ballots) or any(len(row) != n for row in ballots):
        raise ValueError("inconsistent ballot dimensions")
    if any(type(w) is not int or w < 0 for w in weights):
        raise ValueError("weights must be nonnegative integers")
    lines = [f"{n} {len(ballots)}"]
    for w, row in zip(weights, ballots):
        if any(x is not None and (type(x) is not int or x < -1) for x in row):
            raise ValueError("rank must be integer >= -1 or None")
        lines.append(
            " ".join(str(x) for x in [w] + [-1 if x is None else x for x in row])
        )
    args = [
        str(executable),
        "--profile",
        "--limit",
        str(limit),
        "--budget",
        str(budget),
    ]
    if strict:
        args.append("--strict")
    return json.loads(
        subprocess.run(
            args,
            input="\n".join(lines) + "\n",
            text=True,
            check=True,
            capture_output=True,
        ).stdout
    )
