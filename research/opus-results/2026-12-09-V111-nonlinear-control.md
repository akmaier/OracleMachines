# V111: negative control for `linear_modq` with non-linear local constraints

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V111.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v111-nonlinear-control/manifest.json)
  (32 instances, seed 20261311), committed in `41612eb2` before the run.
* **Replay (about 1 min):** `python3 -m experiments.claude_v111_nonlinear_control`.
* **Code:** [`experiments/claude_v111_nonlinear_control.py`](../../experiments/claude_v111_nonlinear_control.py).
* **Output:** [`run.json`](../../experiments/results/claude-v111-nonlinear-control/run.json).
* **Process note.** A first launch chained the freeze, the commit and the
  run inside one `sh -c` wrapper. A safety check blocked it, because it
  could not inspect the script, so nothing ran. Each step was then run
  directly.

## Panel

The framework is V105's and V110's: variables over Z_3, one-hot encoded
with exactly-one groups. The difference is that every 3-variable
constraint is a **random relation**: 13 of the 27 tuples are allowed, and
the 14 forbidden tuples become clauses. Such a relation implies no
non-trivial linear equation in general.

* Sizes: n = 20 and 40, with m / n ∈ {0.5, 1, 1.5, 2} and 2 seeds each.
* **Planted copies** add a planted solution's tuple to every relation, so
  they are SAT by construction.
* **Truth for the unplanted instances** comes from V89's CDCL with a 60 s
  cap, which settled all of them: **8 UNSAT, 8 SAT**. With the 16 planted
  copies that makes 24 SAT in total.

## Results

| truth | instances | decided by `linear_modq` |
|---|---|---|
| UNSAT (CDCL) | 8 | **0** |
| SAT (CDCL or planted) | 24 | **0** |

The step costs at most **0.03 s** per instance and 0.37 s in total.

## Reading

* **The weakest premise holds in the safe direction.** When the local
  constraints are not linear, the certificate finds no contradiction to
  certify and declines quickly.
* Its UNSAT instances need non-linear reasoning, which CDCL supplies at
  these sizes.
* **There are no false certificates.** None of the 24 SAT instances is
  certified, so detection plus the checker never turns a non-linear
  structure into a wrong answer.
* **Cost is negligible.** Brute force over 27 tuples per constraint plus a
  small nullspace computation keeps the step cheap enough for a dispatch.
