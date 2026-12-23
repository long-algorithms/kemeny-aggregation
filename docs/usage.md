# Using the solver

Follow the [quick start](../README.md#try-it) to build the command-line
program. The solver uses the C++20 standard library. Python is optional.

## Weighted ballots

```sh
./build/kemeny --profile < examples/committee.txt
./build/kemeny --profile --strict < examples/committee.txt
```

The [example](../examples/committee.txt) starts with the number of items
and the number of ballots. Each following row starts with a nonnegative
integer weight, then gives ranks in the same item order.

| Weight | A | B | C | D | E |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 1 | 2 | 3 |
| 1 | 0 | 0 | 3 | 1 | 2 |
| 1 | 0 | 0 | 2 | 3 | 1 |
| 1 | 0 | 1 | −1 | −1 | −1 |

Smaller nonnegative ranks are better. Tied items share a rank.
A missing item (`-1`) creates no comparisons on that ballot. If your
application places all omitted items last, give them an explicit shared
bottom rank instead.

For each observed pair, agreement costs 0, a tie on only one side costs 1,
and a reversal costs 2. Multiply each cost by the ballot weight.
For strict input and output, divide the result by two to count weighted
reversals.

In the example, tying A and B costs 1 for the fourth ballot. Ranking A
ahead of B costs 3 for the first three ballots. Each pair in the cycle
costs at least 2, and any strict order must go against at least one
majority, adding 2. A strict optimum exists on these three items by the
[connected block argument](../research/exact-algorithms.md#connected-tied-blocks).
The total is therefore 9 with ties allowed or 11 in strict mode.

## Custom costs

Without `--profile`, enter the item count, followed by a triple for each
unordered pair in lexicographic order, with the smaller item index first.
The three entries give the costs of first before second, a tie, and second
before first. All costs must be nonnegative integers.

```sh
printf '2\n3 1 5\n' | ./build/kemeny
```

This returns ranks `[0,0]` and cost 1. For an entirely unobserved pair
use `0 0 0`. To use rational costs, scale all pairs by the same denominator
and divide both reported bounds by that factor.

## Search controls

| Option | Effect |
|---|---|
| `--strict` | Require distinct output ranks. Explicit input ties still count. |
| `--fast` | Three strict insertion sweeps at most, optimal segmentation, then up to three weak relocation sweeps. |
| `--polish` | Start with fast mode and keep the best result across four starts with width-eight strict DP windows. |
| `--limit N` | Use dense subset DP as a fallback up to N items per unresolved component. Default 16, range 0–24. |
| `--no-probe` | Skip the short connected search that normally precedes DP for sizes 9 and up. |
| `--budget N` | Above the DP limit, allow N connected block visits per component up to 63 items. Default 0. |
| `--cache N` | Cap stored residual sets in the connected search. Default 65,536 entries. |
| `--window N` | Reoptimize windows containing at most N items without bisecting any tie. Default 0, maximum 12. |
| `--restarts N` | Add N seeded random starts to the initial heuristic. Default 0, maximum 10,000. |
| `--certificate` | Emit a whole-instance triangle packing for up to 128 items. Only the `packed` bound and feasible score are checked by `python/certificate.py::verify`. |
| `--profile --bottom` | Explicitly encode a shared last rank when omissions really mean a bottom tie. Leave this off for unevaluated items. |

Fast and polished modes bypass DP search and use the sum of pair minima for the lower bound. Use one mode at a time and omit search budgets, extra windows and restarts. All modes use dense input matrices. For sparse input, `--pairs` reads an item count and observation count followed by rows `i j relation weight`. Zero-based distinct IDs are required. Relation −1 means i before j, 0 means an observed tie and 1 means j before i. Repeated rows add weight. Omit unobserved pairs.

```sh
printf '3 2\n0 1 -1 5\n1 2 0 3\n' | ./build/kemeny --pairs
./build/kemeny --profile --fast < examples/scouts.txt
./build/kemeny --profile --limit 0 --budget 250000 < examples/scouts.txt
```

A search budget is independent of elapsed time. It does not cap DP. A 24-item dense DP can take hundreds of MiB and very long run times. Use `--limit 0` to disable it. Components above 63 items can still close by bounds or contract to smaller instances. Beyond 128, the C++ solver relies on pair bounds and heuristic search after decomposition. C++ callers can pass a `std::stop_token` in `Controls` for cooperative stopping between restarts, windows and search nodes. Already-running DP tables finish.

The CLI accepts up to 2,000 items. The sum over pairs of their largest cost must be at most `1152921504606846975`. Each ballot weight is at most `576460752303423487`. The returned `upper` is a feasible score and `lower` is a lower bound on the optimum. Matching bounds certify optimality. The low-level solver places every input ID, even an isolated one. Use the [board interface](scouting.md) to suppress unsupported placements.

## Python

Run from the repository root after compiling the CLI. The standard-library
wrapper launches a subprocess and accepts either `None` or `-1` for omissions.

```python
from python.kemeny import aggregate

ballots = [
    [0, 0, 1, 2, 3],
    [0, 0, 3, 1, 2],
    [0, 0, 2, 3, 1],
    [0, 1, None, None, None],
]
result = aggregate(ballots, weights=[1, 1, 1, 1], executable="./build/kemeny")
assert result["exact"] and result["upper"] == 9
```

## Build and test with CMake

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
ctest --test-dir build --output-on-failure
```

The [test suite](../tests/test.cpp) checks small instances against exhaustive
rank assignments. See [benchmarks](../benchmarks/README.md) for larger examples.

## Optional in-process calls

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DKEMENY_NATIVE=ON
cmake --build build -j2
```

```python
from python.native import Solver
solver = Solver("./build/libkemeny_native.so")  # Linux
print(solver.aggregate([[0, 1, None], [1, 0, 0]], weights=[2, 1]))
```

The shared library avoids subprocess startup. The optional [LP engine](../python/dual.py) is independent of this native wrapper. See the [scouting report](scouting.md) for its interface.
