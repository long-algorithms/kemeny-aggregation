# Research roadmap

| Priority | Initial implementation | Next research |
|---|---|---|
| Exact solvers | Weak and strict subset DP, budgeted branch search | sparse DP, connected-subset transitions, dominance, anytime lower-frontier certificate |
| General inputs | Three costs per pair, weighted tied partial ballots | per-comparison confidence, top-k censoring and rational/float API |
| Structural reduction | Pair-minimum SCCs, tie-benefit connectivity | stronger persistency / forced precedence, modular reductions, exact cut bounds |
| Bounds | Pair minima, disjoint exact triples | weighted triangle packing, LP relaxations, dual certificates, memoized search |
| Dynamic programming | First-block recurrence, incremental subset sums | meet-in-middle, bounded-width and separator DPs |
| Heuristics | Greedy relocation and certified gaps | randomized multi-start, window exact optimization, block moves |
| Engineering | C++20 CLI/header, Python subprocess wrapper, quick CI | pybind11 or C ABI, sparse representation, memory budget, cancellation |
| Benchmarks | Seeded synthetic smoke suite, exhaustive oracle | compare Press for strict inputs, ConsRank, CoRankCo, independent MILP, PrefLib, sparse/dense ties, consensus and noisy regimes |

Especially promising: parameterize by largest pair-minimum SCC and size of
connected tie-benefit candidate blocks, then develop sparse block enumeration
and stronger precedence reductions. Compare exact objective values before
comparing timings. Standardize missingness and tie penalties across solvers.
