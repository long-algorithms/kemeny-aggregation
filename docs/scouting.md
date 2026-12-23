# Reading a consensus board

Run from the repository root. Use one row per scout. A nonnegative integer describes an ordered grade, with smaller values better. Use the same grade for an explicit tie and `None` or −1 for a missing evaluation. The model assumes every pair of graded players in the same row was compared.

```python
from python.board import board

rows = [[0, 1, 2, 3, None], [0, 1, 2, 3, None], [1, 0, None, None, None]]
per_pair = board(rows, weighting="comparison")
per_scout = board(rows, weighting="scout")
assert per_pair["players"][0]["tier"] == 1
assert per_scout["players"][1]["tier"] == 1
assert per_scout["players"][4]["status"] == "unevaluated"
```

A report with k evaluated players contributes k(k−1)/2 pairs. The default gives each pair the report's weight. Scout mode splits that weight equally among its pairs. For the two long reports above, each A–B judgment carries 1/6. The short report contributes 1 in the opposite direction. With one row per scout, each informative scout has equal total influence before optional reliability weights. Multiple rows per person count as separate reports.

Use nonnegative integer `weights`. Zero-weight rows are ignored. A singleton observation adds coverage and supplies no ordering. Report counts are unweighted. The implementation clears denominators using their least common multiple. Divide `lower` and `upper` by `denominator` for original units. Scores across different weighting schemes are on different scales.

## What is certain?

Each player has a zero-based ID and, when ranked, a one-based tier in one feasible board. `reports` counts sightings, `opponents` counts distinct co-evaluated players, and `comparisons` counts repeated observations too. The total pair coverage counts distinct pairs among all submitted IDs. A player with no sightings is `unevaluated`. A player seen only alone is `uncompared`. Both receive null placements. Disconnected sets with internal comparisons can interleave arbitrarily across sets.

A tied group occupying slots 4–6 allows each member positions 4 through 6. The interval endpoints describe uncertainty in the mathematical optimum. They do not quantify sampling noise, bias in who was seen or the probability a player will succeed.

- **outer** encloses every position in every optimal consensus, even during an incomplete solve.
- **attained** gives the extreme positions actually witnessed among optimal boards. It is null while a gap remains. Intermediate positions need not all be attainable.
- **endpoints_exact** says whether the two endpoint pairs agree. An exact score alone says nothing about uniqueness.

For up to ten active players, `auto` follows every minimizing transition of the full subset recurrence. The first block of a reachable residual set occupies the next consecutive positions. Collecting those positions over every minimizing edge proves both endpoints. We deliberately retain tied optima that a one-answer solver may discard.

For larger boards, the optional LP method checks each branch's integer dual. Fix a pair state and replace its independent minimum by the cost of that state. If this lower bound exceeds the incumbent, the state is impossible on this branch. Take the union of survivors over leaves, then propagate forced relations by transitivity. Counting forced strict predecessors and successors gives the outer limits. For inner limits, move each item through every existing group and gap, retaining equal-cost moves from an optimum. C++ modes use the same argument with zero multipliers, which can give wider bounds.

## Run the simulation

```sh
python3 -m pip install numpy highspy==1.16.1
python3 examples/scouts.py
python3 -m python.board --weighting scout < examples/scouts.txt
python3 -m python.board --weighting comparison < examples/unequal.txt
python3 -m python.board --method fast < examples/scouts.txt
```

The [generator](../examples/scouts.py) fixes a simulated ability order, adds noise and rounds grades. Each of 60 scouts sees seven players from a league of 25 and eight from the remaining 75. The [reports](../examples/scouts.txt) contain 6,300 observed pair occurrences. Of 4,950 possible pairs, 1,781 have no common scout. The simulated ability order is never passed to the solver.

`--strict` disallows output ties. `--method dual` forces LP, with `--nodes` defaulting to 31. The LP accepts 2–256 active items and may stop with a gap. The optional `cpp`, `fast` and `polish` methods use the compiled CLI and its integer range limits. For many different list lengths, the common denominator can exceed those limits. The Python LP path rescales proposals and checks bounds in full integer units. Very large denominators can weaken a rounded certificate.
