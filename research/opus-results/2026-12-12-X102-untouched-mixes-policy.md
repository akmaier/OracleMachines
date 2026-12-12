# X102: on renamed untouched mixes v6 = v5; the shape route, not the tree slice, is the gap

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X102 (test on untouched inputs, after X89 / X93 / X99).

## Panel and protocol (`experiments/claude_x102_untouched_mixes_policy.py`)

* **Panel.** X89's 20 mixed weak-PHP bases (all UNSAT), each with X75's transform at seeds 102102–102104. That is 20 bases plus 60 renamed, shuffled inputs, all new to every policy.
  * The five mixes are sinz/bubble, commander/adder, order/totalizer and sinz/commander/adder alternating, plus one adder among totalizers.
  * Each comes at k = 2, 3 and n = 16, 32.
  * The panel is written as a directory (sources.json and src/) with hashes recorded.
* **Arms.**
  * The row asked for v5 vs v4. v6 (X99) became the best measured policy after the row was written, so the pair is v6 vs v5 (X93). This still measures v5 on these inputs.
  * Both frozen manifests were checked before the run.
  * Cold, RLIMIT_CPU = 10 s, alternating order, 3 jobs, load about 5.
* **Command:** `python3 -m experiments.claude_x102_untouched_mixes_policy PANELDIR`
* **Base:** `8e535730`.
* **Cost:** about 12 min.
* **Results files:**
  * `run.jsonl` sha256 `8840d734…21fb`;
  * `run.json` sha256 `3c277d1c…6302`.

## Result: v6 35 / 80, v5 35 / 80, identical per source; 0 wrong, 0 errors

| part | k = 2, n = 16 | k = 2, n = 32 | k = 3, n = 16 | k = 3, n = 32 | total |
|---|---|---|---|---|---|
| bases (20) | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 | **20** |
| transformed (60) | **15 / 15** | 0 / 15 | 0 / 15 | 0 / 15 | **15** |

* **Every certificate in both arms comes from the shape route** (X73's tree-counter shape classes). No tree or `tree_binary` route applies.
  * These holes mix encodings (Sinz chains, order, bubble, commander) that W116's balanced-tree recognition declines.
  * So v6's gated canonical order, which lives inside the tree slice, never runs here.
* **Under renaming the shape route loses everything above k = 2, n = 16.** All 45 such transforms time out in both arms, while the untransformed bases certify.
  * This is X75's class split: in source order the shape classes are 2–3, and after a shuffle they are one per hole.
  * X89 showed that X87's order plus X66 restores the 2–3 classes at a median build of 3.0–7.1 s (k = 2, n = 32) and 6–13 s (k = 3, n = 16).

## Consequence

* **v6's invariance covers the tree and adder routes only.** Mixed-encoding holes go through the shape route, which still uses source order. A renaming then costs a whole size step: n = 32 at k = 2 and everything at k = 3.
* **Next step (added as X105): the same gate in the shape route.** Run X87's order on split classes before X73's shape construct, with a size cap from X89's costs.
  * k = 2, n = 32 should then fit.
  * k = 3 will not until the shape build itself is faster (X89: X66's construct dominates there).

## Files

* Code: `experiments/claude_x102_untouched_mixes_policy.py`
* Results: `experiments/results/x102-untouched-mixes-policy/run.jsonl`, `run.json`
