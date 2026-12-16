# AH3: Three of AG1's six offline-only UNSAT sources now have RUP refutations that two independent checkers accept: complete_q5_11, its renamed twin and random_200_2. For both complete_q5 sources, discovery plus AG4's array check fits a 10 s clock (9.07 / 9.66 s), while the reference checker alone takes 12.5–13.0 s. random_200_2 needs 49.7 s of discovery and 51.2 s of checking. random_250_1, random_250_2 and rand5_50 stay unrefuted after 600 s of V89 CDCL, though z3 called them UNSAT in 2–10 s

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH3.

## Method (`experiments/claude_ah3_checked_refutations.py`)

**Sources.** AG1's six UNSAT sources that only z3 decided (unchecked): 02186, 02188, 02189, 02235, 03201 and 03231. Each sha256 was checked against AG1's ledger.

**Per source,** in its own process with a 600 s CPU cap:
1. V89 CDCL on the parsed clauses, recording discovery CPU and proof lines;
2. the proof checked by `verify_certificate.check_rup` (reference) and by `verifier/verify_rup_array.check_rup` (AG4), each timed.

Proofs are saved gzip'd. The CNFs are W6 sources and are referenced by id and hash, not committed.

**Host.** Load 3.6–6.1.

**Results files:** `run.jsonl` `5079fbe2…`, `run.json` `c431ea32…`.

| W6 id | source | z3 (AG1, wall) | V89 discovery | proof lines | reference check | array check | discovery + array check | fits 10 s |
|---|---|---|---|---|---|---|---|---|
| 03201 | complete_q5_11 | 0.8 s | 5.93 s | 2,539 | **accept**, 12.49 s | **accept**, 3.74 s | **9.66 s** | **yes** |
| 03231 | complete_q5_renamed_11 | 0.8 s | 5.80 s | 2,725 | **accept**, 12.99 s | **accept**, 3.27 s | **9.07 s** | **yes** |
| 02186 | random_200_2 | 1.2 s | 49.74 s | 44,130 | **accept**, 96.79 s | **accept**, 51.23 s | 100.97 s | no |
| 02188 | random_250_1 | 9.5 s | timeout (600 s) | — | — | — | — | — |
| 02189 | random_250_2 | 6.3 s | timeout (600 s) | — | — | — | — | — |
| 02235 | rand5_50 | 2.1 s | timeout (600 s) | — | — | — | — | — |

**Proof files (sha256).** `03201.rup.gz` `2b720aaba13d…`, `03231.rup.gz` `55db4d43fc71…`, `02186.rup.gz` `7c9be54fa3d1…`.

## Reading

* **Three of z3's unchecked UNSAT labels are now checked refutations.** Two independent RUP checkers agree on each, and AG1's ledger can carry them as checked offline decisions.
* **The complete_q5 pair is a near-miss for the portfolio.** Discovery plus the array check is 9.1–9.7 s at load ≈ 5. With the reference checker, or the worker's double check (AG3), it is 18–30 s, which is why the portfolio times out.

  The combination AG3 and AG4 point to would plausibly decide both under one clock on a quieter host: discovery as parsed, then a single array check. That is AH5's paired test, which is not run here.
* **The three remaining sources are where z3 and V89 diverge most:** z3 2–10 s against V89 > 600 s. A C++ CDCL with modern heuristics refutes them quickly, while our Python CDCL does not. Without drat-trim or a proof-producing external solver (no package downloads), they stay offline-unchecked.

## Files

* Code: `experiments/claude_ah3_checked_refutations.py`
* Results: `experiments/results/ah3-checked-refutations/run.jsonl`, `run.json`, and the three `*.rup.gz` proofs
