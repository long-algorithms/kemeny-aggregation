# Exact generalized rank aggregation: first research note

Christopher D. Long — 2026-12-23 (AI-assisted research draft)

## 1. Model and normalization

For every unordered pair use arbitrary nonnegative integer costs a(i,j) for i
strictly before j, a(j,i) for the reverse, and t(i,j)=t(j,i) for a tie.
A weak order is an ordered partition into nonempty blocks. Its score is the sum
of the selected pair costs. A strict order has singleton blocks. Subtracting
the minimum allowed pair cost gives nonnegative residual costs and adds a
constant to the objective.

For weighted partially observed ballots, let A,B,T denote total weights
reporting i ahead, j ahead and tied. Using Kemeny–Snell reversal cost 2 and
one-sided tie cost 1 gives a(i,j)=2B+T, a(j,i)=2A+T, t(i,j)=A+B.
A missing comparison contributes zero to all three costs. This is a specific
missing-data convention, not the only possible extension of the metric.
The input cost API permits alternative conventions. Rational costs may be
scaled to integers if their total fits the checked integer range.

## 2. Exact pair-minimum decomposition (one optimum)

Let m(i,j) be the minimum allowed cost for i,j (two states if strict, three
otherwise). Form a digraph with an arc i->j precisely when a(j,i)>m(i,j).
Compute its strongly connected components (SCCs), in topological order.

**Proposition.** The optimum is the sum of the induced component optima and
the sum of m(i,j) over crossing pairs. Concatenating arbitrary optimal
component rankings in topological order attains that value.

Proof: Any full weak order restricts to a feasible order in each component and
must pay at least each cross-pair minimum. If i lies in an earlier SCC than j,
there cannot be an arc j->i; hence a(i,j)=m(i,j). Concatenation realizes every
cross minimum and all component optima. This also lifts valid component
lower and upper bounds. QED.

This preserves existence and objective value, not all optima: a crossing
tie may also be optimal. Use O(n^2) directed graph construction plus a
linear-time SCC algorithm on that graph. The approach is closely related to
extended Condorcet/XCC partitioning; novelty is not asserted.

## 3. Connected tie-benefit blocks

On the items construct an undirected graph H, with edge ij if
2t(i,j)<a(i,j)+a(j,i).

**Proposition.** There exists an optimal weak order in which every bucket
induces a connected graph in H (singletons included).

Proof: Take a bucket B of an optimal weak order. Let its induced H-components
be B1,...,Br. Replace B by these blocks in uniformly random component order,
leaving every other bucket unchanged. Costs within each Bi and costs to
items outside B are unchanged. For each crossing pair (i,j), the expected
new cost is (a(i,j)+a(j,i))/2 <= t(i,j), because it is not an H-edge.
Therefore some component ordering has cost at most the original. Repeating
for every bucket yields the assertion. QED.

Consequences:
- If H has no edges, an optimal strict consensus exists even when weak
  solutions are allowed; run the strict DP.
- For the default weighted KS model, H consists exactly of pairs for which
  positive weight reports a tie, since a(i,j)+a(j,i)-2t(i,j)=2T.
  In particular missing data alone never requires a tied optimum.
- If the maximum H-component size is k, there are at most
  sum_C (2^|C|-1) <= n 2^k candidate buckets. Searching only connected
  subsets may reduce this further (on a path there are O(n^2)).
- Existence only; disconnected or neutral tied optimal buckets are not listed.
  This reduction is not safe with a prescribed count of buckets.

A constructive variant avoids random permutations: choose any component
ordering and compare with its reverse; their mean cost is no worse than
the original tied bucket, so at least one suffices.

### Singleton separation test

Every non-singleton bucket B in any optimal ranking satisfies, for every i in B,

    sum_{j in B except i} (a(i,j)-t(i,j)) >= 0,
    sum_{j in B except i} (a(j,i)-t(i,j)) >= 0.

Otherwise splitting i into an adjacent singleton before or after the rest of B
strictly reduces cost, while every external pair cost is unchanged. This
necessary condition can be combined with the connected-block reduction:
an optimum whose buckets are connected exists and every one of its buckets
passes the test. Maintaining both delta vectors while advancing integer
masks adds O(n 2^n) preprocessing. This test discards strictly improvable
buckets, including many with genuine tie-benefit edges.

## 4. Exact subset dynamic programming

Write F(S) for minimum score restricted to S. For first bucket B (nonempty
subset of S) and remaining items R=S\\B, the recurrence is

    F(S) = min_B { F(R) + sum_{i<j in B} t(i,j)
                         + sum_{i in B,j in R} a(i,j) },
    F(empty)=0.

Proof by considering the first bucket of any ranking, and conversely
concatenating B with an optimal residual order. Section 3 permits restricting
B to H-connected sets; restrictions of optimal subproblems admit this property
as well. No assumption on the signs of margins or on ballot completeness.

For constant amortized transition overhead precompute

    D(B)=sum_{i<j in B} [t(i,j)-a(i,j)-a(j,i)],
    q_i(S)=sum_{j in S,j!=i} a(i,j).

Then transition cost is F(S\\B)+D(B)+sum_{i in B} q_i(S).
Increasing integer masks S changes fewer than two bits on average, so the
vector q can be maintained in O(n 2^n) total operations. Within a fixed S,
ascending submask enumeration changes fewer than two bits per transition on
average, giving O(3^n) transition work across S. Precomputing D and connected
subset flags costs O(n 2^n) word operations using bit masks and adjacency.
Memory O(2^n+n^2); machine-word model with n fitting in a bit mask. Current
implementation chooses scanning a precomputed eligible list or enumerating
all submasks by comparing the candidate-list size times maximum bucket size
with the submask count. Thus both routes together cost O(3^n+n2^n), or
O(n k 2^(n+k)) when H-components have size <=k.
For strict or H-empty, singleton recurrence and incremental q give
O(n 2^n) time, O(2^n+n^2) memory, byte backpointers.

With SCC sizes s_1,...,s_l, the exponential DP cost is additive over sizes
rather than determined by n. The implementation keeps one component DP at a
time. This is a parameterized exact approach to structured large instances,
not a polynomial-time algorithm on arbitrary input.

## 5. Lower bounds and approximate algorithm

Pair bound: sum of independent pair minima.
Triple packing: for any triple U enumerate all feasible weak orders on U
(or all permutations in strict mode), and replace its three pair minima
with the exact triple optimum. Repeat on an edge-disjoint family of triples.
Every restriction of a global solution to a triple is feasible, and each
pair is charged at most once, proving the packed lower bound. The current
algorithm greedily packs positive-improvement triples; it does not claim
maximum packing. For >128 items per SCC it skips triples to cap setup work.

A deterministic heuristic starts with net pairwise cost order. Relocate
one item at a time to any gap or existing bucket (unless strict), computing
all its new costs by a linear scan of bucket sums. Strictly improving
moves ensure descent; a sweep limit makes runtime predictable. This lacks a
universal approximation-factor guarantee for arbitrary costs.

The optional branch search enumerates first buckets, prunes with prefix
cost plus remaining pair minima, and records a feasible incumbent. If all
branches are explored or pruned, incumbent is optimal. If interrupted by its
expansion budget, the initial triple lower bound remains valid (not
necessarily tight). A bound match also proves optimality. This is a
deliberately simple prototype, not yet a state-of-the-art branch engine.

## 6. Audit and scope

Tests use independent exhaustive enumeration of every small rank assignment,
not the subset recurrence. Random arbitrary costs, weighted profiles with
ties/missingness, and structured directional pairs are included. The tests
compare exact DP, decomposition, complete branch search and budgeted bounds,
and rescore returned ranks. No floating-point arithmetic is used in objective
calculations. Conservative cost-range checking protects intermediate sums.
No claim of uniqueness, all-optima reconstruction, or fixed bucket counts.

The prototype has dense O(n^2) input storage, a capped mask dimension, and
no native Python binding, parallelism or MILP backend yet. Synthetic timing
is not a head-to-head comparison. A fresh external audit and more extensive
benchmarks are needed before publication or release.

## 7. Prior art / priority status

- Emond & Mason (2002), generalized Kemeny–Snell correlation and branch
  search: https://doi.org/10.1002/mcda.313
- Press (2012), randomized strict-rank heuristic for incomplete inputs:
  https://numerical.recipes/whp/ky/kemenyyoung.html
- Brancotte et al. (2015), exact ILP and benchmarking with ties:
  https://www.vldb.org/pvldb/vol8/p1202-brancotte.pdf
- Escobedo & Yoo (2020 preprint), generalized binary formulation:
  https://optimization-online.org/2020/08/7958/
- Akbari & Escobedo (2023), finest Condorcet partition and approximate
  partitioning: https://asu.elsevierpure.com/en/publications/approximate-condorcet-partitioning-solving-large-scale-rank-aggre/
- Beyond Kemeny rank aggregation, penalty framework (2023):
  https://www.sciencedirect.com/science/article/abs/pii/S0305048323000579

These establish relevant prior art. The connected tie-benefit lemma and
combination with subset DP merit a focused priority check; no claim of
originality until that is completed.
