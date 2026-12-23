# Kemeny aggregation

**Can 60 baseball scouts build a draft board for 100 prospects when each scout has seen only 15?** And if two players finish one place apart, does the evidence actually separate them?

This project studies how to combine incomplete rankings, how quickly we can find a good consensus, and how to prove when it is optimal. Choose a strict **Kemeny–Young** order or a **generalized Kemeny–Snell** order that allows ties. The C++20 solver runs without external libraries. An optional Python solver produces proofs you can check with the standard library.

[Quick start](#try-it) · [Scouting guide](docs/scouting.md) · [Algorithms](research/exact-algorithms.md) · [Benchmarks](benchmarks/README.md) · [Research questions](research/roadmap.md)

## What the scouts actually saw

In our [simulated scouting reports](examples/scouts.txt), each scout grades players from two leagues. One league gets more coverage. **An unseen player is unevaluated.** A scout contributes to a comparison only when they saw both players. A reported tie is a judgment and counts as one.

![Of 4,950 prospect pairs, 3,169 were seen together. A second plot shows how the number of scouts affects the number of distinct opponents.](docs/figures/scouting.png)

The reports cover 3,169 of 4,950 possible pairs. Shared opponents connect the entire board. The minimum disagreement is **613**, and one optimal board has **56 tiers**. You can [check the proof](examples/proofs/scouts.json) locally with `python3 tests/replay.py`.

| Player | Reports | Opponents seen together | Tier in one optimum | Positions witnessed | Outer bounds |
|---|---:|---:|---:|---:|---:|
| #78 | 7 | 60 | 1 | 1 | 1–2 |
| #13 | 16 | 85 | 44 | 81–82 | 78–87 |
| #42 | 4 | 46 | 45 | 81–82 | 76–83 |

Players #13 and #42 occupy consecutive positions and never appear together. Swapping them changes no scored comparison. Both boards are optimal. **An exact score can coexist with uncertain placements.** Tiers count groups. Positions count players, allowing any order within a tie. The outer bounds cover every optimum and can be loose. These ranges describe ambiguity in the supplied reports. They carry no statistical confidence level.

### How much influence should a scout have?

- **Equal weight per comparison** gives a scout who sees 30 players 435 pair judgments, compared with 45 for a scout who sees 10.
- **Equal total weight per scout** divides each report's weight by its number of observed pairs. A short report can then carry more weight on a particular pair.

Both give the same ranking here because each scout contributes 105 pairs. In the [unequal example](examples/unequal.txt), two scouts rank A above B in four-player lists. A third ranks only B above A. Counting pairs puts A first, while normalizing each report puts B first.

```sh
python3 -m pip install highspy==1.16.1 numpy
python3 -m python.board --weighting comparison < examples/scouts.txt
python3 -m python.board --weighting scout < examples/scouts.txt
```

The [board report](docs/scouting.md) includes coverage and placement bounds. Players with no observed opponent stay off the board.

## Speed or proof?

For time-sensitive work, `--fast` moves players through a provisional order and finds the best grouping of ties for each order it tries. `--polish` adds randomized starts and overlapping windows solved exactly. Both return a feasible result and a lower bound. For an optimality proof, the exact methods search groups or branch on unresolved comparisons.

| On the simulated scouting board | Score ↓ | Above optimum | Median solver time |
|---|---:|---:|---:|
| Fast | 632 | 19 | 0.255 ms |
| Polished | 631 | 18 | 2.98 ms |
| Exact with checked proof | 613 | 0 | [Reproduce](examples/scouts.py) |

These timings start from pair costs in memory. [Same-machine comparisons](benchmarks/README.md) include CoRankCo/CBC, HiGHS, the earlier C++ implementation and a reconstruction of William Press’s strict-order heuristic. Press’s procedure won on solution quality in our 100-item strict test.

![Time to certify three random profiles at each tested size. The 63-item instances took about 3, 4 and 64 seconds.](docs/figures/exact.png)

We certified **33 of 33** random profiles at the tested sizes from 16 through 63. At 100 items, we proved **15 of 18** optima in a separate experiment with varying amounts of shared preference. All three weakest-signal cases remain open at the tested budget. Instance structure matters as much as size. See [results and limits](benchmarks/README.md) and the [audit](research/audit.md).

## A tie and a cycle

Four reviewers rank five proposals. Three put A and B together at the top.
The fourth prefers A to B and leaves the other proposals unranked.
Among C, D and E, the majority prefers C over D, D over E and E over C.

![A and B form a tie with cost 1. Ranking them before C, D and E costs zero across all six pairs. The cycle among C, D and E has minimum cost 8.](docs/figures/components.png)

These two groups can be solved independently. One optimal consensus is
**A = B ≻ E ≻ C ≻ D**. It costs **9**. Requiring a strict ranking raises
the minimum to **11**.

## Try it

From the repository root, use a C++20 compiler and the [four ballots](examples/committee.txt).

```sh
mkdir -p build
g++ -O3 -std=c++20 src/main.cpp -o build/kemeny
./build/kemeny --profile < examples/committee.txt
```

```json
{"lower":9,"upper":9,"exact":true,"ranks":[0,0,2,3,1]}
```

Ranks follow the input columns A through E. Smaller ranks come first.
Equal ranks are ties. A missing input rank (`-1`) contributes no comparisons.
Matching bounds prove optimality. Several rankings can attain the same score.

## What are we trying to improve?

**Can we avoid enumerating every tie group?** We separate independent components and grow connected groups only where ties can help. Bounds on unfinished groups let the solver prune several alternatives at once.

**Which proof is cheaper?** Subset dynamic programming gives predictable work for small components. On larger ones, the LP solver adds transitivity constraints as they become necessary. A separate checker verifies the resulting bounds with integer arithmetic.

**When should we stop?** A smaller gap can take orders of magnitude longer to certify. Our [eight research priorities](research/roadmap.md) cover structural reductions, exact and approximate algorithms, incomplete data, implementations and fair comparisons.

This is research software. Always inspect `exact`, `lower` and `upper`. The [CLI and Python guide](docs/usage.md) explains limits, weights and proof formats. [MIT license](LICENSE).
