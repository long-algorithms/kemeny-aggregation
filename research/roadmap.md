# Eight research priorities

Our aim is to identify the least expensive method that gives a useful answer for the available evidence. We measure the quality of a proposed board separately from the cost of proving it optimal.

| Question | Implemented and tested | Outstanding work |
|---|---|---|
| 1. How fast can exact search run? | [Connected branch-and-bound](../src/search.hpp), residual cache, open-branch bounds and [LP branching](../python/dual.py). All six 56/63 profiles closed. | Close the weak-signal 100-item gaps. Compare branching rules on held-out seeds. |
| 2. Which relations are forced? | Conditional tie contraction from residual penalties. Pair-state exclusions and transitive closure for position bounds. | Separate requirements of every optimum from reductions preserving one witness. Tighten outer ranges via constrained re-solves. |
| 3. Can we avoid listing all groups? | Connected frontier generation in search, strict singleton tests for maximally refined optima and a dense DP fallback. Full DP for all-optimum ranges on small boards. | Benchmark direct generation inside dense DP, including its crossover on dense tie graphs. |
| 4. How do we prove a lower bound? | Disjoint and overlapping triples, transitivity relaxation, integer-checked branch proofs and a [standalone checker](../tests/replay.py). | Stronger inequalities and smaller proof files for fractional instances. |
| 5. What do omissions mean? | Observed pairs, explicit top-list completion, individual comparison weights, pair versus report normalization and [scouting coverage](../docs/scouting.md). | Model selection bias in who gets scouted. Measure statistical stability separately from optimizer ambiguity. |
| 6. How good is a quick answer? | Relocations, best contiguous tie partitions, seeded restarts, overlapping DP windows, [timed quality comparisons](../benchmarks/results/speed.csv). | Test whole-block exchanges and derive approximation guarantees for well-specified profile families. |
| 7. What does the implementation cost? | Sparse observations at input, capped cache, cooperative C++ cancellation, optional [native binding](../python/native.py). | Sparse end-to-end storage, byte-level memory caps and interruption inside DP. |
| 8. What is the right baseline? | CoRankCo/CBC, full HiGHS MIP, earlier C++, Press-style greedy search, PrefLib and controlled simulations. | Run ConsRank and optimized commercial backends. Repeat on isolated hardware with common time limits and unseen data. |

[Experiments](../benchmarks/README.md) · [Proofs](exact-algorithms.md) · [Audit and priority](audit.md)
