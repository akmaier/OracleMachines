# Pairing one singleton across interacting chords

All four previously open two-chord inputs now have checked answers, two
SAT and two UNSAT. The solver also decides all 28 new controls under the
existing budget. Three repairs require the pairing to use both chords.
On twelve linked four-cycles, one odd-component certificate covers all
4,096 choices of alternating pairings.
[Build ledger](../experiments/results/cnf-singleton-partner-tree/build.json) ·
[Prior one-chord experiment](singleton-chord.md).

## One unmatched demand

A rectangle with $2w-1$ demand rows and $w$ resource columns has exactly
one singleton after selecting one true cell per row, provided each column
can accommodate at most two rows. The solver checks that last condition
by looking for triangles separately within each column's allowed pairs.
In the union of those pairs, each odd connected component needs an
unmatched row. A feasible pairing therefore has exactly one odd component.

The solver adds a virtual partner adjacent to every vertex in that odd
component. Matching the virtual partner selects the singleton. At each
step the solver chooses a vertex with the fewest remaining partners and
branches over those partners. The real pairs must match distinct columns.
A change log restores previous column assignments at a fork. When the
matching is complete, the singleton takes the remaining column and the
solver checks the assignment against the original signed clauses. This
covers arbitrary sharing graphs satisfying the occupancy and dimension
conditions. The number of branches can grow exponentially.

If an augmentation fails, the reached pairs have too few available
columns. The solver records their column union $U$. On another branch,
*any* selection of more than $|U|$ pairs confined to $U$ is impossible,
even if every pair has changed. For a proof containing several such
pools, the cold verifier reconstructs each pair's support from the signed
source. It deletes each eligible singleton in turn and checks that every
complete pairing would overload at least one pool.
[Solver and verifier](../experiments/cnf_singleton_partner_tree.py).

## Checking a pool once for every pairing

Let $G$ have an edge for each pair with at least one permitted column
outside $U$. For any row set $S$, write $o(G-S)$ for the number of
odd connected components after deleting $S$. A matching in $G$ leaves
at least $o(G-S)-|S|$ vertices unmatched. Each odd component leaves a
vertex unmatched internally, and at most $|S|$ components can match one
of those vertices to a deleted row. This is the lower-bound direction
of the classical Tutte–Berge formula.
[Bauer et al., Theorem 1.2](https://ris.utwente.nl/ws/portalfiles/portal/6873528/BauerBroersma-etc.pdf#page=2).

At most $2|U|$ rows can be paired inside $U$, and there is one singleton.
Consequently $o(G-S)-|S|>2|U|+1$ rules out the entire formula. Discovery
first tries the empty set, then the common neighbors of two or more
degree-one vertices in $G$. The second choice is a heuristic. The proof
stores $U$ and $S$ and the verifier checks the strict inequality directly.

The linked control has 49 rows and an 11-column pool. Outside the pool,
linking the centers of the four-cycles leaves only 13 odd components.
Removing the 12 centers leaves 37 isolated vertices, so at least 25 rows
are unmatched outside the pool. The pool and singleton can account for
only 23. Giving a single pair another column restores SAT. On this input
the method uses 898,424 logical operations, including 296,202 for checking,
and peaks at 26,509 storage words. Trying the empty separator alone
exhausts the two-million-operation budget.

## Coverage and cost

Each case has two million operations and 200,000 storage words for
discovery plus verification. The figures include stopped attempts.
The inherited two-chord cases are included in the inherited panel.

| Cases | Prior → current decisions | Prior → current work | Cold work |
| --- | ---: | ---: | ---: |
| Inherited panel | 667 → 671 of 695 | 285,923,254 → 285,069,976 | 62,737,556 |
| Inherited two-chord cases | 2 → 6 of 6 | 4,892,738 → 4,039,460 | 1,162,033 |
| New disjoint and shared-endpoint chords | 4 → 12 of 12 | 11,677,901 → 8,315,365 | 2,501,515 |
| New independent four-cycles | 3 → 8 of 8 | 7,534,044 → 3,667,262 | 1,054,911 |
| New linked four-cycles | 2 → 8 of 8 | 6,417,158 → 3,663,287 | 1,054,833 |

Across all 34 targeted comparisons, keeping the partial matching reduced
augmentations from 3,397 to 618 for the same 712 visited partner choices.
With the global odd-component test disabled, 32 comparisons finished both
with and without pool reuse. Reusing pools saved 2,423 augmentations
and 877,004 operations. In 2,412 of those skips, the original set of
conflicting pairs was absent. The two twelve-cycle shortages still exceeded
budget in both settings. The global test verified both.

The checkpoint contains 384 SAT models and 315 UNSAT proofs across 723
inputs. All 667 earlier decisions on the inherited panel were preserved.
It references 665 parent payloads and stores 34 payloads in 654,860 bytes.
Two runs reproduced the compressed sources, evidence bytes and logical
ledgers. Cold replay checked all 699 answers with discovery disabled.
Independent pairing and resource enumeration checked every new label
and all 17 new-format refutations. Tests cover two resource assignments
on every simple graph of five rows, every separator on those graphs,
a one-column repair, and row indices above 63.
[Controls](../experiments/measure_cnf_singleton_partner_tree.py) ·
[Protocol](../experiments/results/cnf-singleton-partner-tree/protocol.json) ·
[Replay](../experiments/results/cnf-singleton-partner-tree/replay.json) ·
[Regression tests](../solver/test_cnf_singleton_partner_tree.py).

## Remaining gap

Five of the 24 open inputs have $2w-1$ rows and a genuine three-row
sharing permission in one column. The next experiment can split on actual
use of that triple while retaining the other column assignments. If the
triple is used, removing its three rows and its column leaves $2(w-1)-2$
rows on $w-1$ columns. Provided all remaining columns have capacity two,
the residual either has two singletons or one empty column and all pairs.
Both possibilities need coverage, along with a control whose only model
uses the triple.
