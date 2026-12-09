# V75: forgeries on satisfiable sources

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V75.

* **Code:** [`experiments/claude_v75_sat_forgeries.py`](../../experiments/claude_v75_sat_forgeries.py).
* **Output:** [`run.json`](../../experiments/results/claude-v75-sat-forgeries/run.json).
* **Replay:** `python3 -m experiments.claude_v75_sat_forgeries`, about
  30 min. The forged certificate files are git-ignored.

## Why satisfiable sources

V71 showed that a mutated certificate on an **UNSAT** source can still be
valid. Worse, on an UNSAT source every claim is implied, so a mutation's
claim cannot be "false" at all. That makes the original V75 spec ill-posed,
and I re-scoped it in todo.md. On a **SAT** source any accepted certificate
is a soundness failure, so the ground truth is clean.

**Process note.** The first run hung for more than 25 min on an uncapped
CDCL call: weak PHP is hard for resolution. That call is now capped at
10 s.

## Forgeries

Each SAT control is paired with an UNSAT sibling: the same construction
with one more pigeon, or with the planted deficiency.

| kind | SAT sources | forgery modes |
|---|---|---|
| `capacity_hall` | V62 weak PHP (Sinz / totalizer / subset, k = 2–3, n = 8–16), V72 (bubble / order / commander / adder, k = 2, n = 8), V74 scheduling | **transplant**: the sibling's V74 certificate; **lowered**: the SAT source's own proved holes with every capacity lowered by 1, proofs kept; **honest**: the SAT source's own holes at their proved capacities, against all pigeons |
| `hall` | V52 balanced tilings, V54 SAT controls (a ≤ 100) | **transplant**: the sibling's Hall certificate; **shrunk**: all pigeons against greedy exclusion cliques with one clique dropped |
| `rup` | all of the above | **transplant**: the sibling's CDCL refutation, found within 10 s |

## Results: **0 of 93 accepted**

| mode | forgeries | rejected | rejection reason (as reported by the verifier) |
|---|---|---|---|
| capacity_hall / transplant | 17 | 17 | pigeon not a source clause (the sibling's extra pigeon), or literal outside every hole |
| capacity_hall / lowered | 17 | 17 | the hole's justification fails: the refutation is for c, not c − 1 |
| capacity_hall / honest | 17 | 17 | capacities not below #pigeons (15); justification (2) |
| hall / transplant | 10 | 10 | pigeon not a source clause, or a missing exclusion |
| hall / shrunk | 14 | 14 | pigeon literal outside every hole |
| rup / transplant | 18 | 18 | lemma not RUP against the SAT source |

* **The "honest" forgeries are the meaningful check.** They use the SAT
  source's own correctly proved holes. The only thing wrong with them is
  that they claim a contradiction where none exists, and the counting rule
  catches every one.
* Verification took 22.8 s in total.

## Limits

* Coverage is uneven: hall transplants exist for 10 of 14 pairs, because
  the sibling search found no Hall certificate for the other 4.
* XOR, counting and literal-counting forgeries on SAT sources are not
  included here. V44 covered XOR forgeries, including a genuine certificate
  on a SAT even-charge Tseitin instance.
* This is a fuzz test of the rules, not a proof of soundness. Soundness
  rests on the arguments in the verifier's docstring.
