# Research goals

The central question is how far exact rank aggregation can scale when
comparisons are missing and the consensus may contain ties.

## Reduce the exact search

1. **Exact search.** Reuse solved residual instances across branches and
   keep a valid lower bound on every unexplored branch.
2. **Structural reductions.** Identify forced comparisons and groups
   that can be contracted while preserving an optimal ranking.
3. **Dynamic programming.** Generate connected candidate blocks directly.
   Measure how performance depends on the largest strongly connected
   component and the structure of reported ties.
4. **Lower bounds.** Compare disjoint triples with weighted packings
   and linear programming relaxations. Develop independently checkable
   certificates.

## Improve practical coverage

5. **Input models.** Distinguish missing judgments from top-k truncation
   and support confidence weights on individual comparisons.
6. **Heuristics.** Test block moves, randomized restarts and exact
   optimization of sliding windows. Report the remaining gap.
7. **Implementation.** Investigate sparse storage, memory budgets,
   cancellation and a native Python interface.
8. **Benchmarks.** Compare with Press on strict rankings, ConsRank,
   CoRankCo and an independent integer program where the objectives
   coincide. Include real PrefLib profiles alongside synthetic instances.
   Match tie penalties, missing-data conventions and output constraints
   before comparing scores and run times.

[Current algorithms and proofs](exact-algorithms.md) · [Benchmark protocol](../benchmarks/README.md)
