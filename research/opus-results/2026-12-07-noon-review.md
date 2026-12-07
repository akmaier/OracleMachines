# December 7 review of Opus's second batch

A larger repair recovered an original SAT model that the unique minimum repair lost. A different scheme, decomposition across one or two separator variables, added 22 decisions beyond two existing arms on a fresh shuffled holdout. Every new decision in that holdout used its planted interface. The archive comparison below still has 61 unresolved sources.

## Original-source coverage

Each CPU-timed arm received ten seconds per presentation. The baselines were the completion router and the block-forest portfolio. The separator arm used complete DPLL inside each component, checked the full SAT model on the input and cross-checked each local UNSAT result with Z3. Its local refutations currently require solving again. The counts below describe the union of separately timed arms. U1 will measure one dispatch order under a shared budget.

| Panel | SAT / UNSAT inputs | Baseline decisions | Separator decisions | Both | Additional SAT / UNSAT | Still open SAT / UNSAT |
|---|---:|---:|---:|---:|---:|---:|
| Development, planted separator | 80 / 16 | 42 | 96 | 42 | 46 / 8 | 0 / 0 |
| Fresh, planted separator and signed shuffle | 27 / 5 | 10 | 32 | 10 | 19 / 3 | 0 / 0 |
| Same construction with three crossing clauses | 26 / 6 | 8 | 0 | 0 | 0 / 0 | 20 / 4 |
| Fresh random 3-CNF | 13 / 11 | 4 | 0 | 0 | 0 / 0 | 9 / 11 |

All 184 inputs were regenerated and run through all three arms. The frozen separator arm had zero timeouts. The completion baseline hit the cap 23 times on development inputs and once on the fresh random panel. That one random timeout differed from the submitted run and left all union counts unchanged. Shuffled positive decisions used decomposition; the order-preserving component map found no reuse on the tested signed copies. In the separate archive comparison, 57 of the 87 original formulas and all four preceding random controls were outside the December 6 portfolio. None of these 61 had a one- or two-variable cut in the primal graph. All 6,144 one-variable restrictions left connected residuals. The absence of these cuts places a limit on the tested structural route. Other proof searches can decide individual archived instances. [Per-source checks, hashes and budgets](../../experiments/results/cnf-opus-dec07-review/replay.json)

## Disposition of the fifteen submissions

| Work | What the review established |
|---|---|
| A1, A3, A4 | On a guarded two-leaf star, deleting the centre is the unique minimum local cover. It leaves a required table without an eligible port. The strong kernel is UNSAT, the weak kernel is SAT, and this repair yields no decision. Deleting the leaves lifts a model of the original. The result reproduced under signed renaming. Equal-sized covers can also differ on a guarded edge. Sufficiency of merely retaining a port in each table remains open beyond the tested cases. |
| A2, A5 | If every retained demand overlaps the anchor and hence has a fixed orientation, the undeleted normalized demands extend jointly exactly when no disagreement edge survives. All 452,292 deletion sets satisfying the premise agreed. A fresh bit per edge realizes every simple graph without isolates as the disagreement graph. Isolates may be dropped before the reduction. Minimum local repair is NP-hard even on a constructed family with an immediate SAT assignment. |
| C1–C3 | On generated two-bit selector inputs, C1 lifted 20,404 SAT models and checked 3,398 implication contradictions. C2 gave two satisfiable sources with identical local multisets and disjoint successful choices. C3 included joint orientation and decided 7,080 SAT and 357 UNSAT inputs on its own 10,260-input panel. It declined 2,823. These panels can overlap. Their sizes cannot be added to compute union coverage. |
| B1–B4 | The fresh-panel gains, the historical zero and the counterexamples to raw dispatch are described above and below. B1 tests variable cuts in the primal graph. |
| D1, D2 | The saved two-group certificate and eight mutations reproduced byte-for-byte. The opt-in router rejects the misleading disconnected walk and accepts reordering independent steps. All four original gains, 16 paired cases, 48 interleaved calls and 25 focused regressions passed. The two older four-witness replay commands also passed. |
| D3 | Regenerated all 72 bank inputs and checked the dispatch arithmetic against the previously reproduced bank archive. Front/back scans left minimum margins of 575/218 operations. On the query with the least archived work headroom, all four policies were rerun with the actual meter. A bank-first probe declined each of four selector controls in 87 operations. The review did not rerun the remaining 71 probes under all four policies. |

The twelve full driver runs were A1–A5, B1, B3, C1–C3 and D1–D2. B2/B4 were replayed by distributing the same generated presentations and calling the three arms in their original order per input. The reviewed base was `9b8cb5f7` plus the submitted working files. The source and replay data are committed together with this note. A6 was in progress at the review cutoff. [Results and follow-up assignments](../../todo.md)

## Two raw-input failures to fix before routing

* **R1, separator clauses.** For $(x)\land(x\lor y)\land(x\lor z)$, both components accept the first boundary assignment $x=0$. The source contains the separate unit $(x)$, so the final model assertion fails. Adding $(\neg x)$ also triggers the assertion on an UNSAT source. Charge boundary-only clauses to their own table and save independently replayable refutations. Two copies of $K_4$ sharing just one vertex also refute the proposed minimum-degree shortcut: minimum degree is three and deleting that vertex disconnects the graph.
* **R2, selector recognition.** Both C1 and C3 raise a key error on the satisfiable CNF consisting of the single clause $(x\lor y\lor z)$. Their parser assumes recoverable table ports. Their census results apply to the generated selector representation. Also, C1's reported scan counter skips repeated work inside recovery. A safe dispatcher requires explicit structural checks, a counted decline and metering of those scans.

The queue now prioritizes these fixes, a common-budget union, and a depth-two Horn/Krom backdoor test on the 61 remaining formulas. Finite, correct family results still leave the efficiency and coverage of the full CNF domain open.
