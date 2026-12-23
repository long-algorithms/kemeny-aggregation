# Reproducing the smoke benchmarks

Build the [solver](../README.md#try-it) and run the following from the repository root.

```sh
python3 benchmarks/bench.py ./build/kemeny
```

The [generator](bench.py) uses seed 20261223 and 25 unit-weight ballots per
instance. Each item is independently omitted with probability 0.1.

| Regime | How ranks are generated | What it exercises |
|---|---|---|
| Independent | Each item draws a random rank, allowing ties. | Conflicting preferences and tied groups |
| Clustered | Items in groups of four draw from disjoint, ordered rank ranges. | Decomposition into small components |
| Tie-free partial | Each ballot starts as a shuffled permutation. | The strict-order shortcut with missing data |

The [sample run](smoke.csv) records one elapsed time per instance, including
Python subprocess startup and input/output. It used GCC 14.2 with `-O3`.
The first two regimes use the default DP limit of 16. The tie-free cases
set the limit to the full item count.

Compare the bounds and exactness flag before comparing elapsed times.
The clustered 100-item case is deliberately easy to split. A dense case of
the same size may be much harder. These timings do not establish performance
against another solver.

The [research plan](../research/roadmap.md) describes the intended
cross-solver comparisons.
