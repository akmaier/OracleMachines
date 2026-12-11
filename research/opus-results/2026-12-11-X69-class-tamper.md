# X69: tampered shape-class certificates

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X69 (negative control, after X60).

## Design (`experiments/claude_x69_class_tamper.py`)

* **Bases.** X60's certificates for its four generated mixed-encoding weak PHP sources: sinz/order, totalizer/commander and bubble/adder alternating, and one order hole among Sinz holes, at k = 2, n = 16, each with 2 classes. Each source is used plain and as a V88 sign renaming, so there are 8 bases.
* **Edits,** each on a fresh copy, checked by `verify_certificate_v4.py`:
  * `cross_ref`: a member of class A refers to class B's carrier;
  * `swap_lits`: two holes from different classes exchange their literal lists;
  * `drop_proof_line`: the first line of one carrier's proof is removed;
  * `drop_last_line`: the final (empty) line of that proof is removed;
  * `self_ref`: a carrier is replaced by a ref to itself;
  * `unsigned_ref` (renamed sources only): every ref loses its `signed` flag.
* **Command:** `python3 -m experiments.claude_x69_class_tamper`

## Result

* **All 8 bases verify. Of 44 edits, 43 are rejected:**

| edit | rejected | reason |
|---|---|---|
| cross_ref | 8 / 8 | bad reference |
| swap_lits | 8 / 8 | bad reference |
| drop_last_line | 8 / 8 | no empty clause |
| self_ref | 8 / 8 | bad reference (a ref must point at a proof-carrying hole) |
| unsigned_ref | 4 / 4 | bad reference (v1's sign-keeping canon differs) |
| drop_proof_line | **7 / 8** | lemma not RUP |

* **The one accepted edit is not a soundness failure.** It is `drop_proof_line` on the renamed sinz/order source.
  * The removed line is the unit [532] from the CDCL trace.
  * The remaining 88 lines still form a valid RUP refutation of the hole problem. `check_rup` confirms this independently.
  * The later lines re-derive 532 by unit propagation where they need it, even though trimming (X54) had kept the unit in the trace's core.
  * So the edited certificate is a different, still correct proof, and accepting it is right.
* **Every edit that makes a claim false or breaks a class link is rejected.** This covers wrong carrier, swapped literals, a missing conclusion, a ref with no proof behind it, and an unsigned ref across sign changes.

## Consequence

* **v4's checks on shape-class certificates behave as intended.** A ref is accepted only against a proof-carrying hole with equal signed canonical form and capacity.
* Proofs are accepted exactly when every line is RUP and the empty clause is reached.

## Files

* Code: `experiments/claude_x69_class_tamper.py`
* Result: `experiments/results/x69-class-tamper/run.json`
