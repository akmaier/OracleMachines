# V109: held-out test for the mod-q certificate under encoded at-most-one and noise

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V109.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v109-modq-heldout/manifest.json)
  (96 instances, seed 20261309), committed in `750a9a6f` before the run.
* **Replay (about 30 min):** `python3 -m experiments.claude_v109_modq_heldout`.
* **Code:** [`experiments/claude_v109_modq_heldout.py`](../../experiments/claude_v109_modq_heldout.py).
* **Output:** [`run.json`](../../experiments/results/claude-v109-modq-heldout/run.json).

## Panel (truth by construction)

The base is Count_q on random q-uniform block families with 2n blocks, for
q = 3 (n = 31, 61) and q = 5 (n = 51, 101). Three things vary:

* **the at-most-one encoding** for each element: Sinz (k = 1), ladder or
  commander. In all three, most exclusions are no longer clauses;
* **noise**: 0 or 1 random 3-clauses per element;
* **truth**: UNSAT when q does not divide n. The SAT controls have a
  planted partition, and their noise clauses are resampled until the
  planted assignment satisfies them.

Every instance also has a renamed copy: 48 UNSAT and 48 SAT in total.

## Certificate

`eo_modq` ([V101](2026-12-09-V101-count3.md), [V104](2026-12-09-V104-countq.md))
gets its groups from V100's **RUP pre-pass**: each pairwise exclusion of a
candidate group is derived by unit propagation. Unit clauses also count as
groups. Elimination mod q finds the combination. The in-run checker and the
standalone verifier, which gained an `eo_modq` `"rup_exclusions"` option
for this task, both re-derive every missing exclusion by RUP.

## Results (10 CPU s each; 0 wrong; **0 / 48 SAT certified**)

| UNSAT (48) | `eo_modq` + RUP pre-pass | `eo_modq` without pre-pass (V104) | V67 dispatch |
|---|---|---|---|
| q = 3, all encodings and noise levels, with renamed copies (24) | **24** | 0 | 24 |
| q = 5, all encodings and noise levels, with renamed copies (24) | **24** | 0 | 21 |
| **total** | **48** | 0 | 45 |

The slowest instance took 1.04 s.

* **The premise that exclusions are clauses is the only one that breaks.**
  Without the pre-pass the certificate decides 0 of 48; with it, 48 of 48,
  under every encoding, with noise, and after renaming.
* The noise clauses do not interfere: they are not groups, and adding
  clauses keeps UNSAT.
* These sparse families with 2n blocks are mostly CDCL-friendly (45 / 48),
  as in V104. The certificate's value here is that its size is linear and
  it does not depend on how at-most-one is encoded.
