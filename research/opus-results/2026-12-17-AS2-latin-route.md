# AS2 — a Latin-square route from blinded clauses: Futoshiki n = 9, 10 (SAT) decided in 1.6–5.6 s with checked models

Task (todo.md AS2, SAT recovery): a Latin-square route from blinded clauses that decodes AR4's exactly-one groups and
inequality binaries, solves with AR4's propagating search, and returns a checked model. Futoshiki n = 9, 10 (seeded as
AR4, SAT members) should be decided within 10 s.

**Verdict: confirmed.**

| Futoshiki SAT member | Search nodes | Time |
|---|---|---|
| n = 9 (two boards) | 49 / 13 | 2.75 / 1.58 s |
| n = 10 (two boards) | 33 / 35 | 5.54 / 5.55 s |

- Each model is checked on every clause.
- The same route decides the n = 4, 6 and 8 boards in under 1 s.

## Route (`experiments/claude_as2_latin_route.py`)

1. **Decoding.**
   - The groups are the 3k² clauses of width k, each literal lying in exactly three of them.
   - The nogoods are all binary clauses over group literals: the groups' at-most-one clauses plus the inequality clues.
2. **Search.** One exactly-one search over all 3k² groups. Cells, row-values and column-values are treated alike, so the three families never have to be told apart.
   - Choosing a literal falsifies the rest of its three groups and its nogood partners.
   - A group left with one candidate forces it; an empty group fails.
   - Branching is on the open group with the fewest candidates.
3. **Arc consistency** at every node: a literal is false when all remaining candidates of some open group are its nogood partners. This carries AR4's inequality-bound reasoning over to clauses.
4. **Model.** The true literals true, every other group literal false, then checked on every clause.

**Two versions failed before this result.**

| Version | What happened |
|---|---|
| A family 3-colouring started from one triangle | It never propagated, because no literal has two coloured groups, so the route declined everything. |
| Forward checking only, without arc consistency | n = 8 k = 0, n = 9 k = 1 and both n = 10 boards timed out at 10 s. |

## Results

Sources: AR4's generator with seeds `ar4:<n>:<k>` (SAT member: all true clues), blinded with seed `as2:<n>:<k>`, one 10 s slice each. Results are in `experiments/results/as2-latin-route/run.json`. Load average was about 23.

| n | clues (k = 0 / 1) | clauses | nodes | CPU |
|---|---|---|---|---|
| 4 | 15 / 13 | 466–486 | 4 / 1 | ≤ 0.005 s |
| 6 | 25 / 34 | 2,253–2,442 | 9 / 6 | 0.11 / 0.08 s |
| 8 | 63 / 52 | 7,440–7,836 | 13 / 22 | 0.51 / 0.95 s |
| **9** | 72 / 70 | 12,141–12,231 | 49 / 13 | **2.75 / 1.58 s** |
| **10** | 87 / 93 | 18,585–18,915 | 33 / 35 | **5.54 / 5.55 s** |

## Conclusion

AS2 is **confirmed**. An exactly-one search with arc consistency over the blinded clauses' groups and binary nogoods decides Futoshiki SAT members up to n = 10 within the 10 s clock, with a few dozen nodes.

The cost per node, a full arc-consistency pass over all literals, dominates at n = 10. An incremental, queue-based arc consistency would be the next step towards n = 11, 12.
