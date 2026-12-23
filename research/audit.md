# Correctness and priority review

December 23, 2026. This is an internal audit using independently written calculations and external solvers. It has not undergone independent human peer review.

## Claims and how to challenge them

- **Exact score.** [C++ differential tests](../tests/test.cpp) search all rank assignments on 1,128 small cases, including custom triples, incomplete reports and strict outputs. They check dense DP, the combined solver, branching and partial bounds. Fast and polished scores are recomputed. A separate [Python oracle](../tests/audit.py) builds ordered partitions by insertion, tests interrupted and uncached search, verifies triangle charges and rejects corrupted charges. The native interface is checked against the CLI.
- **External model.** [CoRankCo and a direct integer program](../benchmarks/compare.py) agreed on all 19 matched scores after independent rescoring. The LP and MIP share a formulation. Only the MIP enforces integrality up front. On the 33-profile scale test, all 22 completed MIP results matched. Timeouts supply no check.
- **Integer proofs.** [The standalone verifier](../tests/replay.py) imports no solver code. It computes the disagreement as two Boolean mismatches, reconstructs both children of every binary split, validates multipliers, minimizes each adjusted pair using Python integers, and scores the witness. Nine proofs ship in [examples/proofs](../examples/proofs), including all six 56/63 instances. Some came from earlier runs with different search orders. The proof establishes the score on the specified data, independent of a particular search trace. All 33 random and 18 trend intervals were also replayed from the benchmark runs. [Series replay](../tests/series.py) requires those local generated files.
- **Weighting and uncertainty.** [160 small trials](../tests/board_test.py) directly evaluate rational report losses on every weak or strict order. They check both endpoints against all optima, test exclusions against actual optima, and include zero weights, isolated players, uneven coverage and disconnected components. Run with `--lp` to check the LP outer bounds and attained positions. Positions measure ambiguity under a fixed objective. Changing the observations or their weights can change the answer.
- **Adversarial costs.** [576 strict and weak cases](../tests/stress.py) compare independent LP bounds, bounded search, complete search and the dense fallback on arbitrary integer costs up to eleven items. The C++ suite passed GCC address and undefined-behavior sanitizers. Leak detection was disabled because the execution environment prevents LeakSanitizer from running.

### Failure modes examined

A singleton with a zero split penalty can be split from a tied block without changing the score. Requiring strict positivity is safe when looking for a maximally refined optimum. It is unsafe for enumerating all optima. Likewise, a conditional contraction applies only to improvements. The solver retains the original incumbent and caps the contracted bound. A tie in the data contributes to the cost of either strict orientation, unlike an unknown pair. These distinctions are essential to the [proofs](exact-algorithms.md).

One subtlety is that an LP's floating status is insufficient for our integer certificates. All retained multipliers are rounded to nonnegative integers at a declared scale. The verifier checks the resulting inequality even when the LP is interrupted. On failure to produce a useful dual, the trivial pair bound remains valid. The standalone checker is a research tool for trusted repository inputs, not a hardened parser for hostile compressed files.

## Priority check

We looked for prior work on generalized Kemeny, weak and incomplete rankings, connected components, tie suppression, lower bounds, optimal buckets, exact search and local improvements. We also inspected CoRankCo 7.2.0's PuLP implementation. The following overlaps rule out broad priority claims.

| Earlier work | Relevance |
|---|---|
| [Emond and Mason (2002)](https://doi.org/10.1002/mcda.313), [ConsRank](https://cran.r-project.org/package=ConsRank) | Non-strict consensus, incomplete rankings, branch-and-bound and heuristics. |
| [Conitzer, Davenport and Kalagnanam (2006)](https://aaai-24.aaai.org/Papers/AAAI/2006/AAAI06-099.pdf), [Akbari and Escobedo](https://par.nsf.gov/servlets/purl/10315499) | Pair and cycle lower bounds and their non-strict extensions. Our clipping routine allocates budget to individual pair states. |
| [Press (2012)](https://numerical.recipes/whp/ky/kemenyyoung.html) | Strict partial lists, randomized insertion and exhaustive sliding windows. |
| [Brancotte et al. (2015)](https://www.vldb.org/pvldb/vol8/p1202-brancotte.pdf), [Yoo, Escobedo and Skolfield (2020)](https://www.sciencedirect.com/science/article/abs/pii/S0377221720301454) | Tie-aware optimization and neutral treatment of missing comparisons. |
| [Andrieu et al.](https://www.sciencedirect.com/science/article/pii/S0167739X21002089), [CoRankCo](https://github.com/pierreandrieu/corankco), [Akbari and Escobedo (2023)](https://www.sciencedirect.com/science/article/abs/pii/S030505482300028X) | Component partitioning and practical reductions. CoRankCo already checks whether any pair in a component benefits from tying relative to the mean strict cost. |
| [Rico, Vela and Díaz (2023)](https://doi.org/10.1016/j.ejor.2022.07.031) | Necessary winner conditions and exact branch-and-bound. |
| [Kemeny median rankings with ties under constraints on the buckets (2026 preprint)](https://arxiv.org/abs/2611.28925) | BOLT explicitly optimizes a tie partition for a fixed order. Prescribed bucket sizes can invalidate our unconstrained refinements. |

The narrower questions are whether similar work already combines the induced connected-block restriction with unfinished-block bounds, and whether it uses the same per-state packing, conditional contraction and replayable leaf bounds. We found no basis to claim priority for that combination. The current contribution is an implementation with proofs, measurements and reproducible tests. No speed record, new general complexity class or worst-case approximation ratio is claimed.
