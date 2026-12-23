# Exact algorithms for generalized Kemeny aggregation

Christopher D. Long · December 23, 2026 · AI-assisted research draft

We seek **one** minimum-cost ranking. The reductions below preserve the
optimal value and at least one witness. Some other minimizers may be lost.

## Pair costs

A weak order is a sequence of nonempty, disjoint groups covering the items.
Members of a group tie. A strict order has only singleton groups. For a
pair of items, write $a_{ij}$ for the cost of placing $i$ before $j$ and
$t_{ij}=t_{ji}$ for the cost of tying them. Sum the chosen costs over
unordered pairs. The algorithm accepts arbitrary nonnegative integer costs.

For the weighted Kemeny–Snell convention used here, let $A,B,T$ be the
weights reporting the forward order, reverse order and tie. An unobserved
comparison contributes zero. A reversal costs two units and a tie in
exactly one ranking costs one. Thus

```math
a_{ij}=2B+T,\qquad a_{ji}=2A+T,\qquad t_{ij}=A+B.
```

The [worked example](../docs/usage.md#weighted-ballots) illustrates how
the missing-data convention affects the result.

## Independent components

Let $m_{ij}$ be the cheapest allowed state of the pair, excluding ties in
strict mode. Draw $i\to j$ when $a_{ji}>m_{ij}$. Both arcs can occur,
as can neither. Take the strongly connected components in topological order.

**Proposition 1.** Concatenating an optimal ranking of each component
in that order gives a global optimum.

**Proof.** Every ranking restricts to a feasible ranking on each component
and pays at least the pair minimum across components. If $i$ is in an
earlier component than $j$, there can be no arc $j\to i$. Thus
$a_{ij}=m_{ij}$. Concatenation achieves all crossing minima simultaneously
while retaining the internal scores. This proves the identity

```math
\operatorname{OPT}(V)=\sum_{C}\operatorname{OPT}(C)
+\sum_{\substack{i<j\\ C(i)\ne C(j)}} m_{ij}.
```

Here $C(i)$ denotes the component containing $i$. The same identity lets
us add component bounds and the crossing cost. Building the graph and
computing its components take $O(n^2)$ time for dense input.

## Connected tied blocks

Form an undirected graph $H$ whose edges satisfy

```math
2t_{ij}<a_{ij}+a_{ji}.
```

**Proposition 2.** Some optimal weak order has every tied block connected
in the subgraph of $H$ induced by that block. A singleton counts as connected.

**Proof.** Suppose an optimal ranking contains a disconnected block.
Replace it by its connected components in any order, then consider the
reverse component order. Both refinements preserve every external
comparison and every comparison internal to a component. For a pair in
different components, the average cost of the two refinements is

```math
\frac{a_{ij}+a_{ji}}{2}\le t_{ij}.
```

Thus one refinement costs at most the original. Apply the same argument
to every disconnected block. Each step preserves optimality and increases
the number of blocks, so the process terminates.

For weighted ballots the difference $a_{ij}+a_{ji}-2t_{ij}$ is $2T$.
Consequently, an edge indicates a pair tied on at least one ballot with
positive weight. If there are no such edges, a strict optimum exists even
with missing comparisons. For custom costs, the edge inequality itself
determines whether this shortcut applies.

If every component of $H$ has size at most $k$, there are at most
$\sum_C (2^{|C|}-1)\le n2^k$ candidate groups. On a path, connected
groups are intervals, giving at most $n(n+1)/2$. A prescribed number of
groups would invalidate the refinement argument.

## Singleton separation

**Proposition 3.** Every member $i$ of an optimal tied block $B$ satisfies
both inequalities

```math
\sum_{j\in B\setminus\{i\}}(a_{ij}-t_{ij})\ge 0,
\qquad
\sum_{j\in B\setminus\{i\}}(a_{ji}-t_{ij})\ge 0.
```

**Proof.** These are the changes in cost when $i$ moves into a singleton
immediately before or after the remainder of the block. A negative change
contradicts optimality. External pair costs stay fixed.

The connected optimum from Proposition 2 passes both tests. The solver
maintains the two sums incrementally across subsets. Equality is allowed.

## Dynamic programming

Let $F(S)$ be the minimum cost on $S$, with $F(\varnothing)=0$.
For a proposed first block $B$, let $R=S\setminus B$. Define $w(B)$
as the sum of tie costs within the block and $p(B,R)$ as the cost of
placing it before the remainder. Then

```math
F(S)=\min_{\varnothing\ne B\subseteq S}
\left[F(S\setminus B)+w(B)+p(B,S\setminus B)\right].
```

Every ranking supplies such a first block. Conversely, any allowed block
followed by an optimal residual ranking realizes its candidate value.
The previous two propositions apply to every induced instance, so we may
restrict the minimization to connected blocks passing singleton separation.

### Evaluating transitions

Precompute a correction for internal pairs and maintain outgoing sums

```math
D(B)=\sum_{\substack{i,j\in B\\i<j}}(t_{ij}-a_{ij}-a_{ji}),
\qquad
q_i(S)=\sum_{j\in S\setminus\{i\}}a_{ij}.
```

The transition becomes $F(R)+D(B)+\sum_{i\in B} q_i(S)$.
The correction replaces the two directed costs charged on each internal
pair by its tie cost.

For a component of size $s$ that fits a machine mask, incrementing the
outer mask flips fewer than two bits on average. Updating the outgoing
sums, the separation tests, the correction and connectivity takes
$O(s2^s)$ preprocessing and maintenance time in total. For each fixed
outer mask, counting over its submasks also takes a constant amortized
number of bit changes per transition. The identity

```math
\sum_{S\subseteq V}2^{|S|}=3^s
```

counts these visits when $|V|=s$. The implementation scans the eligible
list instead when its length times the largest eligible block size is
smaller than the submask count. This caps work by the cheaper bound.

| Component | DP time | DP space including costs |
|---|---|---|
| General weak order | $O(3^s)$ | $O(2^s+s^2)$ |
| Strict order or edgeless $H$ | $O(s2^s)$ | $O(2^s+s^2)$ |
| Components of $H$ of size at most $k$ | $O(sk2^{s+k})$ | $O(2^s+s^2)$ |

The exponential work adds across directed components. Only one component
table is live at a time. The full solver also stores dense pair matrices.
The [implementation limits](../docs/usage.md#search-controls) apply.

## Bounds and local search

The sum of pair minima gives a lower bound. For a triple, replace its
three pair minima by the exact minimum over its feasible rankings. Any
global solution restricts to such a ranking. Improvements from triples
sharing no pair can therefore be added. The solver greedily packs improving
triples and skips this step above 128 items in a component.

For an upper bound, start with a ranking by net pairwise cost. Remove each
item in turn and evaluate insertion into every gap and, in weak mode,
every existing group. Accept strict improvements for up to eight sweeps.
The score of any returned ranking bounds the optimum from above.

Optional branch-and-bound enumerates first blocks. The fixed prefix cost
plus the remaining pair minima bounds every completion from below. Prune
when that bound reaches the incumbent. Exhaustion proves optimality.
When the expansion budget runs out, the original lower bound remains
valid. The additive gap is specific to the instance.

## Validation and related work

[Exhaustive tests](../tests/test.cpp) check random small instances against
an independent enumeration of rank assignments. [Synthetic benchmarks](../benchmarks/README.md)
illustrate the effect of input structure. Independent review and comparisons
with other solvers remain open. The propositions document the reasoning
behind this implementation. Priority has not been established.

- [Emond and Mason (2002)](https://doi.org/10.1002/mcda.313) develop a rank correlation approach for weighted, incomplete rankings with ties.
- [Press (2012)](https://numerical.recipes/whp/ky/kemenyyoung.html) describes randomized greedy search for partial rankings.
- [Brancotte et al. (2015)](https://www.vldb.org/pvldb/vol8/p1202-brancotte.pdf) study exact integer programming and experiments with ties.
- [Escobedo and Yoo (2020)](https://optimization-online.org/2020/08/7958/) give a binary programming formulation for generalized Kemeny aggregation.
- [Akbari and Escobedo (2023)](https://asu.elsevierpure.com/en/publications/approximate-condorcet-partitioning-solving-large-scale-rank-aggre/) study Condorcet partitions for rankings with ties.
- [Beyond Kemeny rank aggregation (2023)](https://www.sciencedirect.com/science/article/abs/pii/S0305048323000579) studies parameterized penalties for ties.
