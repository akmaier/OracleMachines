# V28: the last 18 UNSAT decisions get proofs inside the deadline — 290 / 290

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V28.

* **Base revision:** `fa9ed6be`.
* **Replay command (~1 min):** `python3 -m experiments.claude_v28_weak_lane_proofs`.
  It uses V22's per-source files; run V22 first to rebuild them.
* **Code:** [`experiments/claude_v28_weak_lane_proofs.py`](../../experiments/claude_v28_weak_lane_proofs.py).
* **Output:** [`run.json`](../../experiments/results/claude-v28-weak-lane-proofs/run.json),
  [`attempts.jsonl`](../../experiments/results/claude-v28-weak-lane-proofs/attempts.jsonl).

## Method

These are the 18 joint-state UNSAT decisions of F13's repair families that
V22 could not prove within the deadline. F35 certifies them offline:
* rebuild the weak lane under the forced joint state;
* refute it with DPLL.

Here that lane becomes RUP lines over the **original** clauses:

1. **Capture and rebuild.** The forced ports are captured with F35's
   wrapper on the dispatcher (F23's `new_route`, F114's ancestor, which
   decides these inputs by the same `f7_states` step). The final weak CNF
   is rebuilt under F21's tie break.
2. **Lemmas.** Every weak clause that is RUP from source + earlier lemmas,
   iterated to a fixpoint with V18's engine.
3. **Tree.** A DPLL over the weak lane's variables only. Each leaf is
   refuted by UP on source + lemmas. The negated decision paths are the
   lines, ending with the empty clause.
4. **Check.** V18's watched-literal check of lemmas + tree on the source.

**Deadline.** Everything runs inside V2's cold 10 s harness, in a fresh
process.

## Results

| family | sources | certified within 10 s | lines | weak vars | weak clauses not RUP | total CPU |
|---|---:|---:|---|---:|---|---|
| guarded star k = 7 | 2 | 2 | 42–44 | 11 | 0 / 2 | 1.42–1.59 s |
| star k = 7 | 2 | 2 | 27–47 | 11 | 0 / 20 | 1.42–1.59 s |
| paired r = 5, 8 | 4 | 4 | 45–47 | 11 | 0–2 | 0.82–1.59 s |
| prism side 3, r = 2, 4 | 4 | 4 | 139–163 | 17 | 16–40 | 0.67–1.20 s |
| coupled k = 1–3 | 6 | 6 | 28–47 | 11 | 0–11 | 0.68–1.43 s |
| **all** | **18** | **18** | 27–163 | 11–17 | – | 0.66–1.59 s |

**Weak clauses that are not RUP.** Some weak-lane clauses are not RUP from
the source (up to 40 of 56, e.g. (¬49 ∨ ¬31 ∨ 25) on prism3_r2). These are
the relaxation's model-map clauses, as in V5. They are **not needed**: the
DPLL tree over the 11–17 lane variables closes every leaf by UP on the
source plus the RUP lemmas.

## Reading

* **With V22, every one of F114's 290 unique UNSAT decisions now carries an
  original-clause RUP proof**, produced and checked inside the cold 10 s
  deadline by an independent watched-literal checker. No router code,
  kernels, locality premise or Z3 is used in the check.

  | proof kind | decisions |
  |---|---:|
  | orientation proofs (V25) | 222 |
  | whole-source DPLL RUP | 50 |
  | weak-lane lemmas plus a lane-variable DPLL tree (this task) | 18 |
  | **total** | **290** |

* **The weak lane is useful as a guide rather than as a proof object.** Its
  few variables (11–17) are the right branching set. Even when some lane
  clauses are not implied, UP over the source closes every branch.
