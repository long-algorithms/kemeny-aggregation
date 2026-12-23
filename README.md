# Kemeny aggregation

Research and original C++20 implementation of exact and certified approximate
rank aggregation, including weak orders, weighted ballots and missing comparisons.

**Status:** experimental research prototype; no external dependencies. Not yet a
production release or a claim of superiority over existing solvers.

## Quick start

```sh
g++ -O3 -std=c++20 src/main.cpp -o kemeny
printf '3 2\n1 0 0 -1\n1 0 1 2\n' | ./kemeny --profile
```

Input ranks are zero or positive (smaller is better); equal ranks are ties;
`-1` is unobserved, not last place. The first line contains item and ballot
counts, then one integer weight and one rank per item on each subsequent line.
Without `--profile`, input is n followed by one triple of nonnegative integer
costs (i before j, i tied with j, j before i) for each i<j in lexicographic order.
Output is JSON: lower bound, feasible upper bound, whether equal, and one
optimal or approximate weak ranking. Costs use integer units (reversal=2,
one-sided tie=1 in the default Kemeny–Snell profile model).

Options: `--strict` forbids output ties; `--limit N` sets maximum exact-DP
component size (default 16, upper cap 24; dense tied instances may become very
expensive); `--budget N` enables additional branch search per oversized component
(default 0, maximum component size for this search 24). A budget is candidate
block expansions, not wall-clock time. Output `exact:false` is not a global
optimality claim. A true flag certifies objective optimality under this model,
not uniqueness or enumeration of all minimizers.

Python: `python/kemeny.py` provides a subprocess wrapper; no compiled Python
extension yet.

## Methods and validation

- Pair-minimum SCC decomposition, connected tie-benefit bucket reduction, singleton separation pruning.
- Exact subset DP; specialized strict/neutral-tie O(n 2^n) solver; general
  O(3^n) transitions and O(2^n) storage, with sparse-bucket filtering.
- Greedy relocation with tie creation, pair and edge-disjoint triple lower
  bounds, and budgeted branch-and-bound.
- Independent enumeration of small rank assignments in the tests; reproducible
  synthetic smoke benchmark.

See [research note](research/exact-algorithms.md) for proofs, caveats and
priority checks; [roadmap](research/roadmap.md) for next steps.

```sh
g++ -O3 -std=c++20 tests/test.cpp -o kemeny_test && ./kemeny_test
python3 benchmarks/bench.py ./kemeny
```

MIT license. Original code; no Numerical Recipes code is incorporated.
