# X37: mutated order encodings (negative control for X31)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X37.

## Setup

* **Base instance.** Weak PHP(49, 16) under V72's order at-most-3. X31's certificate covers it: hole 0 carries the branching-free proof, and the other holes `ref` it. The base certificate verifies.
* **Mutations.** Each mutation (seed 37037) changes **hole 0** only:
  * **drop_up:** remove one upward clause, (¬s_{i−1}[j] ∨ s_i[j]) or (¬x ∨ [¬s_{i−1}[j−1] ∨] s_i[j]);
  * **drop_down:** remove one downward clause;
  * **swap_regs:** exchange two registers of one position in all of hole 0's clauses.
  * Six mutants per kind.
* **Per mutant:**
  * **truth:** V89 CDCL with a 60 s slice; any SAT model is checked on the bytes;
  * **emit:** X31's emitter on the mutated hole; the first lemma it cannot close, if any;
  * **stale:** the **original** X31 certificate on the mutated bytes (correct digest);
  * **fresh:** the newly emitted certificate, if the emitter completed.
* **Command:** `python3 -m experiments.claude_x37_mutated_order`

## Result (18 mutants; 0 unsound acceptances)

| kind | truth | emitter | original certificate on mutated bytes | fresh certificate |
|---|---|---|---|---|
| drop_up (6) | **SAT 3** (models checked), unknown 3 | fails at the first lemma that used the dropped clause (4); **completes** (2) | rejected 6 / 6: *lemma not RUP* (4), *bad reference* (2) | rejected (2 / 2): *bad reference* |
| drop_down (6) | **SAT 2** (models checked), unknown 4 | fails (2); completes (4) | rejected 6 / 6: *lemma not RUP* (2), *bad reference* (4) | rejected (4 / 4): *bad reference* |
| swap_regs (6) | unknown 6 | fails at the swapped position (6) | rejected 6 / 6: *lemma not RUP* | — |

* "Unknown" means CDCL exceeded 60 s.

## Findings

* **No certificate was accepted for any mutant, and in particular none of the 5 satisfiable ones.** Each failed exactly at the lemma whose RUP step used the mutated clause: for example L(i, j) with the dropped upward clause (¬s_{i−1}[j] ∨ s_i[j]).
* **Some dropped clauses are not needed by the proof.**
  * In 6 mutants (2 upward, 4 downward), the emitter still closes every lemma without the dropped clause. Those dropped clauses fed other directions of the encoding than the ones X31's induction uses. Hole 0 alone is then still capacity-bounded, and the mutant is presumably UNSAT: CDCL did not finish, and its truth is unknown.
  * Both the original and the fresh certificates are nevertheless **rejected**, because hole 0 no longer has the same canonical form as the unmutated holes that `ref` it.
  * The rejection is conservative, which is sound. A certificate with an explicit proof on hole 0 and refs only among the unmutated holes would be the precise test. It is not needed for this control.
* **The X31 argument is confirmed on its premise:**
  * removing a clause that the induction step uses breaks exactly that step;
  * the downward clauses are mostly unused by the proof; 4 of 6 drops were harmless to the emitter;
  * swapping registers breaks the alignment with the verifier's counter at that position.

## Files

* Code: `experiments/claude_x37_mutated_order.py`
* Result: `experiments/results/x37-mutated-order/run.json`
