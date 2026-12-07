# F5 — 2-SAT plus GF(2) fixpoint, with failed-literal probing

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F3.

* **Base revision:** `6082c15c` (code finalized at `93d262ba`).
* **Command (39 CPU s):** `python3 -m experiments.claude_f5_xor_fixpoint`
* **Code:** [`experiments/claude_f5_xor_fixpoint.py`](../../experiments/claude_f5_xor_fixpoint.py).
* **Output:** [`experiments/results/claude-f5-xor-fixpoint/run.json`](../../experiments/results/claude-f5-xor-fixpoint/run.json).
* **Panel:** F3's 1,585 exact-arm declines, canonical and signed 909. Of these,
  1,584 are SAT and 1 is UNSAT (index 7719).

## Two arms

Both arms are exact; every derived fact holds in every source model.

### Fixpoint

Repeat the following until nothing new is derived.

* **2-SAT.** If the clauses are UNSAT, the source is UNSAT.
* **Facts from 2-SAT.** Collect forced literals and SCC equivalence classes.
* **Substitute into the XOR rows.**
  * Forced variables become constants.
  * Every other variable is replaced by its SCC representative, flipping the
    right-hand side when the sign changes.
* **GF(2) elimination.** Reduce the rows to reduced row echelon form.
  * A row 0 = 1 means the source is UNSAT.
  * A one-variable row becomes a unit clause.
  * A two-variable row becomes a binary equivalence.
* **Feed back.** Add the new clauses and repeat.

The fixpoint answers SAT when every XOR row is implied. The model is checked
on every XOR and lifted, and the lift is checked on the source. Otherwise it
declines as `stuck_fixpoint`.

### Probing

When the fixpoint is stuck, probe at depth one. For each variable not already
forced, and each sign l, run the fixpoint on clauses + (l). If that derives
UNSAT, add ¬l and restart.

The first version of this arm **looped forever**. It re-learned literals that
were already forced, so the earlier run used more than 3 CPU hours without
finishing. Forced variables are now skipped. Each input needs at most 22
probes.

## Results

| arm | SAT | UNSAT | declined |
|---|---:|---:|---:|
| fixpoint | 138 | 0 | 1,447 |
| **fixpoint + probing** | **497** | **1 (index 7719)** | 1,087 |

Counts are identical under the signed presentation, and there are 0 wrong
answers.

* **Probing refutes index 7719,** F3's lone remaining UNSAT input, with a
  single probe. Assuming the probed literal, the fixpoint derives a 2-SAT
  contradiction. The refutation by hand matches: assuming e₂ = 0 forces
  x₁ = 01 and x₂ = 11, which violates T1.
* **Cumulative exact coverage of C3's complementary-side remainder** is
  **1,736 of 2,823** (61.5%):
  * R6: 434
  * F3 exact: +804
  * F5 with probing: +498

  The remaining 1,087 are all SAT. On those, F3's SAT-only heuristic finds
  checked models.
* **F9 limits this.** It shows the class is NP-hard and that no polynomial
  arm covers it on hard reductions (F14). These numbers describe the
  two-group census, which is easy.
