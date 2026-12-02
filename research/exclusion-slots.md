# Checking signed exclusions with a shared row-pair address table

On the 66-row ring, 60 columns each have 2,145 possible pairs of rows. The checker now builds one table that gives both orders of a pair the same address. Every column uses that table. With coordinates supplied, reconstructing the permissions and cross-column links takes **1,434,047 logical operations**, down from 1,787,970. Both reconstructions return exactly 30 permitted pairs across the columns and 135 cross-column links. [Paired binding measurements](../experiments/results/cnf-exclusion-slots/replay.json).

| Order of the same ring contradiction | Discovery | Full check | Total work |
| --- | ---: | ---: | ---: |
| Shuffled | 483,893 | 1,493,618 | 1,977,511 |
| Links first | 485,398 | 1,493,975 | 1,979,373 |
| Grouped by column | 111,324 | 1,493,135 | 1,604,459 |

All three totals fit the two-million-operation limit. The previous checkpoint verified only the grouped order. In the shuffled order, the first sample yields 61 components covering more than half the rows, although the matrix needs 60 columns. The two smallest of those components contain 41 and 36 cells. The new proposal ranks components covering at least a third of the rows by size and passes the largest 60 candidates to a second sample for correction. The full check reconstructs the constraints from every original clause. [Discovery and checking](../experiments/cnf_exclusion_slots.py) · [Earlier coordinate experiment](column-ballots.md).

## Where the savings come from

Each column starts with one permitted byte for each possible pair. A same-column exclusion clears a byte. A reversed or repeated exclusion clears the same byte. The verifier then reads eight bytes per 64-bit word and decodes each remaining permission. A separate position detects a repeated literal in a binary exclusion. Cross-column exclusions between distinct rows are retained individually. Wide clauses must recover every signed demand of the matrix, with ordinary duplicate and tautology handling.

This shifts work from each raw exclusion to one row-pair table shared by all columns. It also uses more storage. On the links-first ring, the binding phase peaks at 110,654 logical words, compared with 66,276 for triangular masks. The full run peaks at 114,818 words under the 200,000-word limit. The paired comparison uses the same source and matrix and checks equality of every permission mask and signed link. [Binder and equivalence tests](../solver/test_cnf_exclusion_slots.py).

## Different palette sizes in one connected component

Each owner is a pair of rows that may share a private column. Different owners can have different sets of choices. The checker assigns each owner's real choices distinct color names, using conflicts with a large-palette owner to propose an alignment. The search needs as many internal color names as the largest local palette. For example, the staggered controls draw from four planted colors but give each owner at most three choices, so three internal names suffice. Each color gets the set of owners for which that choice actually exists. A bit represents one specific owner and color. Selecting it excludes that owner's other choices and every choice prohibited by an original link.

For each color, the algorithm enumerates compatible owner groups, including the empty group. It then selects one group per color while checking their combined exclusions. Every feasible partial sharing assignment decomposes into such groups, and each compatible collection selects at most one available choice per owner. The largest collection therefore gives the exact minimum number of owners who must forgo sharing. SAT additionally requires a successful singleton placement. The present search targets dense conflict graphs with 6–64 owners and at most six choices per owner. It returns control to the earlier exact methods if a color would require more than 512 groups. Group enumeration can grow exponentially. [Partial-palette search](../experiments/cnf_partial_palettes.py).

On a shuffled 66-row ring with staggered palettes, four of ten owners must forgo sharing and only three may do so. The contradiction verifies in 1,935,374 operations. Deleting one neutral exclusion still requires four omissions. Deleting a different exclusion reduces the minimum to three and yields a verified SAT model in 1,939,234 operations. Both edits remove exactly one signed clause. An independent enumerator reconstructs the conflicts from the input, searches over omitted owners, and checks its own SAT assignment. [Independent references and ablations](../experiments/results/cnf-exclusion-slots/replay.json).

## Coverage under the fixed budget

| Constructed inputs | Previous portfolio | Shared slots and partial palettes |
| --- | ---: | ---: |
| 1,841 archived inputs | 1,808 | **1,841** |
| 144 new mixed-palette controls | 0 | **125** |
| All 1,985 inputs | 1,808 | **1,966** |

The 33 newly verified archived inputs comprise 18 models and 15 refutations. The new controls contribute 41 models and 84 refutations. On those 125 cases, a cold comparison supplies the identical matrix and keeps the new byte-slot checker. Turning off partial-palette group search leaves 10 verified SAT cases and 115 work stops. All 72 fresh 66-row controls verify. At 70 rows, the grouped order verifies all 18 cases, while the same 18 signed clause sets in shuffled order exceed the work limit. Those 18 verify at twice the work and storage limits. The remaining shuffled 64-row repair still exhausts the larger work limit. Supplying the construction coordinates allows all 19 baseline stops to verify under the original limits. These counts include multiple orders of the same constructed formula. [Build ledger](../experiments/results/cnf-exclusion-slots/build.json) · [Checkpoint](../experiments/results/cnf-exclusion-slots/checkpoint.json).

## A remaining coordinate error

The shuffled 64-row two/four-choice repair at seed 26123040 isolates a failure in discovery. Each of its 57 proposed columns has a different dominant planted column, but two cells occupy each other's positions. Binding the proposed matrix produces 156 permitted pairs and 235 cross-column links. The construction matrix gives 30 and 109 respectively, and the same checker validates SAT in 1,328,808 operations when given those coordinates.

A next experiment is to test row-local swaps using the permissions and links already bound from source. Swapping two cells in one row changes the classification of their incident exclusions. All other exclusions can retain their addresses. A checker would need to account for every affected pair and compare the transformed relation with an independent full rebuild. This would test whether a nearly correct proposal can be repaired within the budget for one raw-source scan. [Control generator and replay](../experiments/measure_cnf_exclusion_slots.py).

Reproduce in an empty destination with `python3 -m experiments.measure_cnf_exclusion_slots /tmp/exclusion-slots-run`. The process-cold replay disables coordinate discovery, evaluates every new SAT placement on its raw source, and compares each retained verdict and checking cost with the build ledger. [Protocol](../experiments/results/cnf-exclusion-slots/protocol.json) · [Measurement program](../experiments/measure_cnf_exclusion_slots.py).
