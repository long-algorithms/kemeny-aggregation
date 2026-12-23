# Which solver should I use?

For a quick ranking try `--fast`. For small components try the default C++ search. To certify a larger result, try the [LP-assisted solver](../python/dual.py). A remaining gap bounds the improvement still possible. The experiments below use the same 0/1/2 loss throughout. A missing comparison costs zero in every state.

## 19 matched cases

Three repetitions per case with rotating method order. Each entry is the median across the 19 within-case medians. [Raw times, witnesses, scores and bounds](results/runs.csv).

| Implementation | Median time |
|---|---:|
| Current C++ hybrid | 4.81 ms |
| Current C++ with the search probe disabled | 7.06 ms |
| Earlier C++ at [ca60cc0](https://github.com/long-algorithms/kemeny-aggregation/tree/ca60cc0dadd679a9d248d4be6aabca3d3d0be948) | 12.05 ms |
| SciPy / HiGHS full binary model | 26.12 ms |
| CoRankCo 7.2.0 / PuLP / CBC | 463.57 ms |

Every returned order was rescored. All five methods agreed on every objective. Current C++ beat the old median in 16 cases and the full MIP in 18. On random-16-0, C++ took 217 ms versus 23 ms for the MIP. The LP relaxation attained the integer value on all 19. Total shortfall of the disjoint lower bound was 835 units versus 109 for overlapping packing. Adding six-item windows and three restarts reduced aggregate incumbent error from 51 to 5 on this set.

[Inputs](instances.py) include 12 random profiles, three with many ties, Press's small example and three [PrefLib files](https://github.com/PrefLib/PrefLib-Data). These are Dublin West 2002 and two encodings of APA 2000. The original APA file ignores omitted comparisons. The archive's separate bottom-completed variant places all omitted items in a shared last group. Their optima are respectively 5 ≻ 2 ≻ 1 ≻ 3 ≻ 4 and 5 ≻ (1 = 2 = 3) ≻ 4. They represent different data assumptions. Only the original omission convention is used for scouting.

The C++ time includes serialization and subprocess launch. Python times exclude imports and one warmup but include model and dataset construction. CoRankCo uses the induced scoring scheme with penalty 0.5, multiplied by two when scoring. It expands frequencies into individual reports. CBC is invoked through PuLP. These are application-level measurements and include very different setup costs.

## Larger exact problems

[Matched inputs](results/certified.csv) use 25 independent reports, seeds 0–2 and 10% independent omission. Each observed grade is uniform among half as many levels as there are items, rounded down. The solver first builds a feasible ranking and then uses HiGHS to propose dual bounds and branches. The LP limit was 401 nodes. All 33 intervals closed. For n below 48 we used three restarts and width six for the incumbent. For the rest we used 200 restarts and width eight.

| Items | Proven optima, seeds 0 / 1 / 2 | End-to-end seconds in the same order |
|---:|---|---|
| 48 | 19,159 / 19,000 / 19,120 | 0.47 / 0.84 / 0.69 |
| 56 | 26,300 / 26,565 / 26,907 | 0.58 / 5.36 / 4.12 |
| 63 | 34,131 / 33,817 / 35,780 | 2.93 / 4.09 / 64.49 |

The largest component sizes were 62, 63 and 63 for the last row. The [full MIP](results/full_mip.csv) completed 22 of 33 with a 10-second solver limit plus setup. The hybrid completed 32 within 10 seconds of measured total time, one later. This is a post hoc comparison, with different stopping rules and HiGHS versions. It does not establish a fastest implementation. The [C++ search alone](results/scale.csv), limited to 250,000 visits, closed 9 of 33. The [LP alone](results/dual.csv) uses one node without a tuned initial order.

**What happens at 100?** In the [trend series](results/trend.csv) we add the floor of shift × item ID / 100 to every observed grade. The noise realizations are shared across shifts within a seed. At shifts 100, 50, 30, 20 and 15, all 15 instances closed. At 10 the gaps were 26, 68 and 13. These runs used 15 restarts, width eight and 31 LP nodes. Times include C++ search and LP certification after cost preparation. The shift-30 seed-1 case has one component and optimum 63,735. We also tested three unshifted 100-item root LPs, all inconclusive. The [scouting example](../docs/scouting.md) is a separate simulation.

## Approximation and Numerical Recipes

[Kernel benchmark](results/speed.csv) in microseconds, from precomputed pair costs. The fast, relocation, polished and Press-style routines run respectively 101, 31, 11 and 3 timed trials after warmup. Data generation, initial mean-rank sorting for the Press comparator, process launch and scoring for verification are excluded. A fixed seed repeats the same randomized choices for timing.

| Strict case | Fast, time / loss | Polished, time / loss | Press-style, time / loss |
|---|---:|---:|---:|
| 13, Press example | 0.71 µs / 0 | 1.01 µs / 0 | 5.14 ms / 0 |
| 16 | 2.02 µs / 5,584 | 264 µs / 5,584 | 10.81 ms / 5,584 |
| 50 | 17.27 µs / 5,096 | 1.11 ms / 5,090 | 41.86 ms / 5,092 |
| 100 | 62.36 µs / 4,392 | 2.63 ms / 4,342 | 186.37 ms / 4,320 |

[William Press's 2012 description](https://numerical.recipes/whp/ky/kemenyyoung.html) uses randomized best insertions followed by exhaustive permutation windows. We wrote a [separate implementation](speed.cpp) using four trials, windows of seven, mean observed rank initialization, random insertion tie breaks and lexicographic window tie breaks. It recomputes window scores directly. Our polished method uses strict subset DP on overlapping windows of eight. The work budgets differ. We did not run the original Numerical Recipes executable or dependencies. No speed multiplier against the original code follows. All methods satisfy all 35 preferences in the published small example. Strict loss is twice the number of reversals. The 50- and 100-item strict optima are unknown here.

For the six 56/63 weak-order profiles, fast mode took 49–105.4 µs and was 10–42 units above optimum. On the sparse scouting data it took 255 µs and missed by 19. Simple weak relocations took 1.47 ms and missed by 15, beating polished mode's 18. No one heuristic dominated.

## Reproduction

Linux x86-64, AMD EPYC 9V74, GCC 14.2, Python 3.12. SciPy used HiGHS 1.8.0. The separate LP engine used highspy 1.16.1 with one solver thread. Shared-host timings include contention. Independent test runs sometimes overlapped. These are development seeds used for tuning. Repeat on isolated hardware and fresh data before generalizing.

```sh
python3 -m pip install -r benchmarks/requirements.txt
mkdir -p build/base-src
git archive ca60cc0dadd679a9d248d4be6aabca3d3d0be948 src | tar -x -C build/base-src
g++ -O3 -std=c++20 build/base-src/src/main.cpp -o build/base
g++ -O3 -std=c++20 src/main.cpp -o build/kemeny
g++ -O3 -std=c++20 benchmarks/speed.cpp -o build/speed
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python3 benchmarks/compare.py > build/runs.csv
python3 benchmarks/speed.py > build/speed.csv
python3 benchmarks/scale.py > build/scale.csv
python3 benchmarks/full_mip.py > build/full_mip.csv
python3 benchmarks/dual_scale.py > build/dual.csv
python3 benchmarks/certified.py > build/certified.csv
python3 benchmarks/trend.py > build/trend.csv
python3 tests/series.py
python3 benchmarks/figures.py
```

The first comparison fetches three SHA-256-checked PrefLib files into build/data. The series checker compares generated proofs to recorded intervals, so a different open bound may require review. Only selected proofs are committed. The [original smoke test](bench.py) and [historical results](smoke.csv) are retained separately.
