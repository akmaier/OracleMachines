# AA8: of v7j's 24 W6 SAT misses, one reuses a verified model after a checkable edit (a renaming); none is answered only by repair

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA8.

## Setup (`experiments/claude_aa8_model_repair.py`)

* **Misses.** The 24 W6 SAT sources v7j did not certify in AA1, named by W6's aliases (Y3).
* **Pool.** 1,925 W6 SAT sources v7j certified in AA1, each with its model re-checked by `verify_model` before use.
  * The pool's feature index (variables, clauses, clause-width histogram, alias family) is built once: **71.6 s CPU**, reported separately and amortized over the misses.
* **Per miss: one cold process, RLIMIT_CPU = 10 s for the whole route.** That covers the miss's features, ranking, map search and repair, including every failed attempt.
  * **Neighbours:** the 16 nearest pool sources by feature distance, same family first.
  * **Edit map per neighbour:**
    * **identity:** same variable count; the edit is the symmetric difference of the normalized clause sets;
    * **renaming:** same variable and clause counts; colour refinement on the literal-clause graph of both formulas. It is accepted only if every variable's colour is unique and the induced signed bijection maps the neighbour's clauses exactly onto the miss's, checked clause by clause.
  * **Repair:** the neighbour's model is transported through the map and used as the start of X109's probSAT walk on the miss (≤ 3 s per neighbour). A model is checked by `verify_model` on the miss's bytes.
* **Comparators:** cold V89 CDCL and cold X109 probSAT, 10 s each.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa8_model_repair W6DIR AA1CERTS WORKDIR`;
  * **base:** `892584f4`;
  * load about 5–10.
* **Results files:**
  * `run.jsonl` sha256 `339d6504…a9ed`;
  * `run.json` sha256 `8e1ecef3…578e`.

## Result: 0 rejected models

| | count |
|---|---|
| misses with a verified edit map to a solved neighbour | **3**: 1 renaming, 2 identity |
| repaired by the reused model | **1**: `exact4_sat_renamed_84`, from `exact4_sat_84` by renaming, 0 edits, 0.23 s |
| cold CDCL / cold probSAT (10 s) | 7 / 5 |
| answered only by repair | **0** |

* **The one repair is a pure renaming.** Colour refinement makes every variable's colour unique and finds the signed bijection; the transported model has 0 unsatisfied clauses. Cold CDCL also answers it, at 6.2 s.
* **The identity maps found nothing useful.** For `sat_200_2_0` / `_1`, the nearest same-size neighbours differ by 2,168–2,320 clauses. The transported model starts with 136–154 unsatisfied clauses, and the 3 s walks do not close them, as on the cold probSAT run.
* **No map for the other 21 misses.** Within the 16 nearest, no pool source has the miss's variable count (the `sat_400_*`, `random_sat_*`, `exact4_sat_164`, `wphp_*_sat_4_64` and `ordering_drop_pred_*` families), or the colours are not discrete (`exact4_sat_renamed_164`). Each spends 0.1–3.6 s of its clock on the failed search.
* **Cold standalone solvers answer some v7j misses.**
  * CDCL: `sat_400_0.25_*`, `wphp_bubble_sat_4_64`, `ordering_drop_pred_30` / `_40` / `_60`, `exact4_sat_renamed_84`;
  * probSAT: `sat_400_0.25_*`, `sat_400_4_*`, `ordering_drop_pred_40`.
  * Inside v7j their clock goes to earlier routes. This is Y4's known complement effect, not a repair result.

## Consequence

* **Model reuse after a checkable edit covers exactly the renamed-copy case** here: one of 24 misses, already within cold CDCL's reach.
* **W6's SAT complement has no near-identical solved neighbours under the same numbering.** The edits that exist are large, so a transported model is no better a start than a random one.
* **A wider reuse would need maps between different sizes** (e.g. `sat_400_1_0` vs a solved `sat_200_*`). That is a size-changing edit, which this checker does not support.

## Files

* Code: `experiments/claude_aa8_model_repair.py`
* Results: `experiments/results/aa8-model-repair/run.jsonl`, `run.json`
