# Signed SAT coordinates after an entire demand is renamed

All 36 archived shuffled formulas now verify after every variable in one demand is renamed. The previous matcher finished none under the same per-query limits of 2,000,000 logical operations and 200,000 live words. Independent replay recovers all 2,280 hidden signed coordinates and checks 24 UNSAT decisions and 12 SAT models. Choosing a different row, fresh names and signs, and a new clause and literal order gives the same result on 36 recodings of those formulas. [Prior baseline](renamed-coordinates.md) · [Per-query work and storage](../experiments/results/cnf-anonymous-rows/build.json).

| Shuffled panel | In-budget decisions | Maximum query work | Peak live words |
| --- | ---: | ---: | ---: |
| Archived whole-row replacements | 36/36 | 1,973,253 | 187,500 |
| Independently selected and renamed row | 36/36 | 1,940,080 | 187,500 |
| Two renamed rows with a verified exchange symmetry | 36/36 | 1,956,491 | 187,500 |
| Two renamed rows with a distinguishing clause | 36/36 | 1,964,464 | 187,500 |

## Finding the missing row

The solver receives twelve checked templates and a raw target CNF. A surviving demand nominates a template. Every retained demand must contain all the signed variables of one donor row, at the same width, and each donor can be claimed only once. Fresh variables must be distinct across the anonymous demands and disjoint from all donor variables in both polarities. With 69 of 70 owners identified, the last owner is forced. With several unclaimed owners, the solver orders the anonymous demands by their smallest signed literal and pairs them with the unclaimed donors in order. This gives it a reproducible candidate to check.

Binary exclusions against placed rows propose columns for the fresh cells. The solver tries the last pair of columns provisionally, reconstructs the permissions and cross-column exclusions from every original clause, and carries checked row corrections into its stored patch and SAT placement. A separate process decodes that patch, checks the verdict with the older full-source verifier, and compares each recovered coordinate with the withheld generating map. It also checks each SAT placement against both the target and the inverse-renamed source. [Matcher](../experiments/cnf_anonymous_rows.py) · [Protocol](../experiments/results/cnf-anonymous-rows/protocol.json) · [Independent replay](../experiments/results/cnf-anonymous-rows/replay.json).

## What two interchangeable rows tell us

Let a signed renaming preserve literal negation. If a permutation of signed variables exchanges two source rows, fixes the retained names, and preserves every clause with its multiplicity, composing it with the generating renaming gives a second valid correspondence. Both maps give the same target up to clause and literal order. The experiment supplies one target to the solver and checks both generating maps against it. They differ on every renamed name.

On the 36 symmetric pairs the solver recovered the first generating map in 18 cases and the alternate map in the other 18. All 4,560 signed cells agree with a single valid map per formula. Even an observer with the original formula cannot tell which of the two equivalent renamings produced the target.

More generally, fix a source formula, target formula and surviving names. Any two isomorphisms between the formulas that agree on those names differ by a source automorphism fixing the names. Indeed, applying the inverse of the first isomorphism after the second sends the source to itself. Conversely, composing the first isomorphism with any such automorphism gives an admissible isomorphism. This identifies the mathematical limit on recovery of the original labels even with a complete pre-renaming reference.

For a pair whose exchange changes a clause multiplicity, the reference can distinguish the two candidate row orders. Select a clause whose multiplicity differs from that of its row-swapped image in the original CNF. Count both images in the target. When the two candidate maps contain the true one, exactly one candidate gives both original counts in the correct order. The experiment performs this diagnostic only in replay and checks the selected map against the entire clause multiset. The primary solver receives the template bank and raw target throughout. [Control generator and reference check](../experiments/measure_cnf_anonymous_rows.py) · [Tests including repeated clauses](../solver/test_cnf_anonymous_rows.py).

On the 36 asymmetric pairs the solver's bank-only assignment reproduced the generating order on 16 cases (2,024 of 4,560 signed cells). In replay, one binary clause from each exact pre-renaming formula distinguished the two orders. Keeping 16 assignments and reversing 20 recovered all 4,560 signed cells. Applying each recovered map reproduced the complete target clause multiset. Selecting and counting these reference witnesses uses extra information and work outside the per-query budget. The in-budget result on this panel is 36 checked SAT or UNSAT decisions.

## Expansion cost

The twelve-template bank occupies 64,220 words. With it available, the 36 archived queries took 69,041,985 operations. The previous matcher's successful relaxed attempts took 73,547,407, a difference of 4,505,422 operations (6.13%). Its failed first attempts consumed a further 71,974,435. Adding the bank's one-time acquisition of 22,411,513 operations gives 91,453,498 for this panel, compared with 81,736,441 for successful standalone solves. Each new query starts with the same bank and receives no earlier target patches. The 144 measured queries reuse 36 underlying formulas. [Build ledger](../experiments/results/cnf-anonymous-rows/build.json) · [Patches](../experiments/results/cnf-anonymous-rows/patches.json).

Storing the recovered signed coordinates as a patch costs 132 or 134 words for one row and 258 or 262 words for two, depending on row width. Storing the full matrix costs 4,626 or 4,696 words. [Encoding](../experiments/cnf_anonymous_rows.py) · [Patches](../experiments/results/cnf-anonymous-rows/patches.json).

Reproduce all four panels and the independent replay with `python3 -m experiments.measure_cnf_anonymous_rows /tmp/anonymous-rows-run`, using a new destination directory. Two complete runs produced byte-identical result files. [Checkpoint](../experiments/results/cnf-anonymous-rows/checkpoint.json).

The follow-up asks whether a clause from training can identify a row during a bounded query even when the solver has never seen the pre-renaming target. [Training witnesses and held-out edits](training-row-witnesses.md).
