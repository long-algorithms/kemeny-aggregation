# Kemeny aggregation

Combine incomplete, weighted rankings into one consensus. This C++20 research
solver supports **Kemeny–Young** rankings with a strict order and
**Kemeny–Snell** rankings that can preserve ties. It returns a ranking and
bounds on the best possible score.

Our goal is to solve larger problems exactly by isolating the small groups
where preferences conflict. When the search stops early, the gap between
the bounds tells you how much improvement is still possible.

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

## How it works

The solver splits a directed preference graph into strongly connected
components. Within each component, it searches for the best first group,
then reuses the solution for the remaining items. A second graph identifies
which items can profitably tie, trimming the candidate groups.

For a component of size $s$, the worst-case dynamic programming time is
$O(3^s)$ with ties and $O(s 2^s)$ for strict rankings. If no ballot
reports a tie, the faster algorithm also finds a weak-order optimum.

**Research prototype.** The default dynamic programming limit is 16 items
per component. Larger components use a heuristic with bounds and optional
branch-and-bound. Check `exact` before treating a result as optimal.

[CLI and Python guide](docs/usage.md) · [Algorithms and proofs](research/exact-algorithms.md) · [Benchmarks](benchmarks/README.md) · [Research goals](research/roadmap.md) · [MIT license](LICENSE)
