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
\mathrm{OPT}(V)=\sum_{C}\mathrm{OPT}(C)
+\sum_{i < j,\, C(i)\ne C(j)} m_{ij}.
```

Here $C(i)$ denotes the component containing $i$. The same identity lets
us add component bounds and the crossing cost. Building the graph and
computing its components take $O(n^2)$ time for dense input.

## Connected tied blocks

Form an undirected graph $H$ whose edges satisfy

```math
a_{ij}+a_{ji} > 2t_{ij}.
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
maintains the two sums incrementally across subsets. For one optimum, select a maximally refined order. Both inequalities are then strict on nonsingleton groups, as proved below.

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
D(B)=\sum_{i,j\in B,\,i < j}(t_{ij}-a_{ij}-a_{ji}),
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

### Spending penalties on overlapping triples

Subtract the minimum on each pair. The remaining three nonnegative costs are its excess penalties. For each triple, let g be its minimum possible excess under the current penalties. Charge g to the lower bound and subtract the smaller of g and the current penalty from **every state** of each of its three pairs.

**Proof.** For any feasible ranking, its three selected penalties sum to at least g. If one reaches g, clipping that term to g already covers the charge. Otherwise all three terms survive clipping intact. Thus the amount deducted from this ranking is at least g. Iterate this argument. The initial pair bound plus all charges plus the remaining penalties of any ranking is a lower bound on its cost. Triples can reuse a pair because they spend only the balance left on each state. Greedy packing is order dependent. We also retain the independent disjoint bound.

**Conditional contraction.** Let U be an incumbent score and L the packed bound. A state with remaining penalty at least U − L cannot occur in a strict improvement. If both strict states fail this test, tie the pair in the improving search. Close these ties transitively, sum costs between groups and add their internal tie costs as a constant. Every improving solution survives, and every reduced witness lifts to a feasible original ranking. Take the minimum of U and the restricted optimum, since U itself may violate these ties. A restricted lower bound must likewise be capped at U.

### Connected search with an unfinished first block

Choose an optimum having as many groups as possible. Every nontrivial ordered bipartition of any tied block must strictly increase its internal cost. A decrease contradicts optimality and equality contradicts maximal refinement. This strengthens the singleton tests above, and the averaging proof forces connectivity. These filters are for finding **one** solution. They can discard other optimizers.

In the residual set S, fix the earliest member of a prospective block in a deterministic enumeration order. Grow a connected set B from that root. Branch on frontier vertices, excluding previously skipped frontier vertices from later siblings. Each connected superset either already equals B or has a first frontier member in it. This partitions the descendants without duplication. A failed singleton test stops us accepting B as a finished group, but cannot discard its supersets.

For nonnegative penalties z, charge all ties inside B. For each outsider j, charge the smaller of the sum of costs of tying j to B and the sum of costs of placing B ahead of j. An excluded outsider must pay the latter. This is valid since j joins the entire group or comes later. The minimum is taken **after summing over B**. Independently choosing a different relation for each member would weaken the bound.

Add the exact excess cost of the prefix. Use the larger of two remaining bounds, one from unspent original excesses before packing and one from the final residual penalties plus all packed gains on triples wholly in S. Restricting the packing to these triples is safe. Their individual deductions still cover their charges and dropping other deductions only frees capacity. Never add the two bounds together.

A completed search with a cheaper prefix on the same remaining set dominates the new prefix. Future internal costs depend only on that set. Cache only completed states and stop inserting when the cache fills. When interrupted, account for every unvisited subtree using its ancestor bound. Take the minimum over these and the incumbent, then the maximum with the initial valid bounds. A stopped run may retain only the initial guarantee.

For dense DP components of size at least nine, a short search first tries to close the gap in at most the smaller of 250,000 and two to the power s−2 block visits. Failing that, DP finishes the proof. With a bounded cache the search can revisit residual sets, so the DP complexity table does not describe unrestricted search.

## A second exact method with replayable proofs

Let x(i,j) mean that i is at least as good as j. For each pair the allowed Boolean patterns are (1,0), (1,1), (0,1). Strict mode excludes (1,1). Transitivity requires

```math
x_{ij}+x_{jk}-x_{ik}\le 1.
```

These conditions describe total preorders. Reflexivity is implicit. Pair costs f, t, r have the linear representation

```math
f+r-t+(t-r)x_{ij}+(t-f)x_{ji}.
```

The [LP engine](../python/dual.py) begins with pair constraints. It adds violated transitivity rows in batches, drops slack rows at the root, and branches on a fractional comparison. Selection favors uncertainty, high cost and a wide difference in fractional ranks. Column sums and a best tie partition provide feasible incumbents. Keeping or dropping a valid row affects performance, never the validity of an independently verified bound.

**Integer certificate.** For a positive integer scale D, multiply the score by D. Choose any nonnegative integer weights w for directed triples. Add

```math
\sum_{i,j,k} w_{ijk}(x_{ij}+x_{jk}-x_{ik}-1).
```

This can only decrease the value at a feasible order. Collect coefficients by pair and minimize each adjusted pair independently over its allowed states and branch fixings. Include the constant term. Divide by D and round up since the original loss is integral. This is a lower bound even when LP proposals have rounding errors. The two children fixing a comparison to zero and one exhaust the parent, so their minimum is valid. Unexplored children inherit a valid parent certificate. The upper bound is always computed from a ranking.

[Replay](../tests/replay.py) reconstructs costs as mismatches of two Boolean comparisons directly from the reports. It evaluates the proof without HiGHS, solver code or floating point. This checker handles the bundled weak-order examples. The general [certificate module](../python/certificate.py) also handles strict mode. See [position bounds](../docs/scouting.md) for the related pair exclusion test.

## Fast approximation

Fix a permutation. The cost of merging an interval into one tied group differs from the strict score by the sum of tie cost minus forward cost over internal pairs. For each right endpoint, scan left and maintain the increment contributed by the new endpoint for every possible interval start. The cheapest partition of the prefix minimizes previous partition cost plus the final interval's correction. Every interval is visited once. This gives quadratic time and linear working memory beyond the pair costs.

[Fast mode](../src/fast.hpp) tries this segmentation after net ordering and after each strict relocation sweep. It then tries weak relocations by bucket totals. For fixed sweep counts the total time is quadratic. Polished mode also tries shuffled starts and overlapping strict windows. The chosen ranking is always feasible. The only general quality claim here is the per-instance additive gap.

[Audit and literature](audit.md) · [Experimental protocol](../benchmarks/README.md)
