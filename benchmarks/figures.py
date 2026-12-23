"""Regenerate the figures from checked scores and the fixed scouting reports."""

import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

out = Path("docs/figures")
blue, teal, ink, light, orange = "#205385", "#007d72", "#172e49", "#ebf0f5", "#ab491d"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
    }
)
r = np.loadtxt("examples/scouts.txt", skiprows=1, dtype=int)[:, 1:]
observed = (r >= 0).astype(int)
counts = observed.T @ observed
rank = np.array(json.loads(Path("examples/proofs/scouts.json").read_text())["ranks"])
order = np.argsort(rank, kind="stable")
grid = counts[order, :][:, order]
np.fill_diagonal(grid, -1)
fig = plt.figure(figsize=(10.4, 4.9), layout="constrained")
left, right = fig.subplots(1, 2, width_ratios=[1, 1.08])
left.imshow(
    np.where(grid < 0, 3, np.minimum(grid, 2)),
    cmap=ListedColormap([light, "#66bfb4", blue, ink]),
    interpolation="nearest",
)
left.set_title(
    "Which players did scouts see together?",
    loc="left",
    weight="bold",
    fontsize=12,
    pad=10,
)
left.set_xticks([0, 24, 49, 74, 99], [1, 25, 50, 75, 100])
left.set_yticks([0, 24, 49, 74, 99], [1, 25, 50, 75, 100])
left.set_xlabel("Players in one optimal order")
left.legend(
    handles=[
        Patch(color=c, label=l)
        for c, l in [(light, "Unseen pair"), ("#66bfb4", "Once"), (blue, "2+ times")]
    ],
    ncol=3,
    frameon=False,
    fontsize=9,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.14),
)
right.set_title(
    "How much evidence supports each player?",
    loc="left",
    weight="bold",
    fontsize=12,
    pad=10,
)
x = observed.sum(axis=0)
y = (counts > 0).sum(axis=0) - 1
right.scatter(x, y, s=34, color=teal, alpha=0.64, edgecolor="white", linewidth=0.5)
for player, offset in [(13, (-64, 10)), (42, (15, -16)), (78, (29, -8))]:
    right.scatter(x[player], y[player], color=orange, zorder=4, s=46)
    right.annotate(
        f"#{player}",
        (x[player], y[player]),
        xytext=offset,
        textcoords="offset points",
        weight="bold",
        color=orange,
        arrowprops=dict(arrowstyle="-", color=orange),
    )
right.set_ylim(0, 104)
right.set_xlim(0, 27)
right.grid(axis="y", color=light)
right.set_axisbelow(True)
right.set_xlabel("Scouts who saw the player")
right.set_ylabel("Distinct opponents compared")
for ax in [left, right]:
    for s in ax.spines.values():
        s.set_visible(False)
fig.savefig(out / "scouting.png", dpi=150, bbox_inches="tight")
plt.close(fig)

rows = list(csv.DictReader(open("benchmarks/results/certified.csv")))
fig, ax = plt.subplots(figsize=(9.3, 3.65), layout="constrained")
sizes = sorted(set(int(r["n"]) for r in rows))
for j, n in enumerate(sizes):
    times = [float(r["ms"]) / 1000 for r in rows if int(r["n"]) == n]
    ax.vlines(j, min(times), max(times), color="#9cbbc6", lw=2)
    ax.scatter(
        [j] * 3, times, s=55, color=blue, edgecolor="white", linewidth=0.7, zorder=4
    )
ax.set_yscale("log")
ax.set_xticks(range(len(sizes)), sizes)
ax.set_yticks([0.01, 0.1, 1, 10, 100], ["10 ms", "100 ms", "1 s", "10 s", "100 s"])
ax.set_xlabel("Number of candidates")
ax.set_title(
    "Time to prove an optimum in 33 simulated profiles",
    loc="left",
    weight="bold",
    pad=10,
)
ax.grid(axis="y", color=light)
ax.annotate(
    "64.5 s",
    (10, 64.48),
    xytext=(-52, -4),
    textcoords="offset points",
    color=orange,
    weight="bold",
)
for s in ax.spines.values():
    s.set_visible(False)
fig.savefig(out / "exact.png", dpi=150, bbox_inches="tight")
