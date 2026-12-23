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
| `--strict` | Require distinct output ranks. Ballots may still contain ties. |
| `--limit N` | Use subset dynamic programming for unresolved components of size at most N. Default 16, range 0–24. |
| `--budget N` | Allow up to N candidate block expansions per unresolved component above the DP limit, up to size 24. Default 0. |

A budget counts expansions, independent of elapsed time. It does not cap
dynamic programming. Dense tied components near size 24 may take a very
long time and hundreds of MiB. Components above 24 use bounds and local
search only. The CLI accepts up to 2,000 items and stores dense matrices.
The sum over pairs of their largest cost must be at most
`1152921504606846975`. Each ballot weight is at most `576460752303423487`.

The JSON field `upper` is the score of the returned ranking and `lower`
is a lower bound on the optimum. Their difference bounds possible
improvement. The solver reports `exact: true` when they coincide.
It returns one solution and makes no uniqueness claim.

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
