# X110: grouping the parts lifts exact local reuse from 27 to 34 / 54 joins, but adds nothing to v7b ∪ CDCL

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X110 (measured alternative, after Y10).

## Change (`experiments/claude_x110_separator_grouping.py`)

* **Y10's limitation.** Y10's reuse arm accepted its minimum-vertex-cut separator only when removing it left exactly two parts, so 10 / 54 joins declined with three parts.
* **The grouping.** Here the parts are grouped:
  * A = the component containing the first far-apart variable (from the double BFS);
  * B = every other component;
  * a clause over separator variables only goes to A.
* **Why it is sound.** Any such grouping is a valid X7 decomposition, because vars(A) ∩ vars(B) ⊆ separator. So a composed answer is correct whenever it checks, even on a source that was never joined.
* **Everything else is Y10's worker:**
  * the minimum vertex cut between the ends of a double BFS on the primal graph, accepted if it has 1–3 variables;
  * per-σ part solving with X7's cache;
  * X7's closure, checked on the bytes.
* **Inputs:**
  * Y10's 54 joins: the same bytes, every hash checked against Y10's ledger;
  * 12 unjoined controls: the single components F1 / F2 / F3 × n = 4, 5 × UNSAT / SAT, built as in Y10's protocol.
* **Run:** one cold process, RLIMIT_CPU = 10 s, 3 jobs, load about 20.
  * **Command:** `python3 -m experiments.claude_x110_separator_grouping Y10PANEL WORKDIR`
  * **Base:** `49643bcc`.
  * **Results files:**
    * `run.jsonl` sha256 `f9b37762…67db`;
    * `run.json` sha256 `4718d966…a123`.

## Result: 0 wrong, 0 rejected

| joins (54) | grouped reuse (X110) | Y10 reuse | v7b (Y10) | CDCL (Y10) |
|---|---|---|---|---|
| certified | **34** | 27 | 38 | 36 |

* **7 joins gained over Y10's reuse, 0 lost:** `F1s_F2s_n4_s2`, `F1u_F3s_n4_s2`, `F1s_F3s_n4_s2`, `F1s_F3s_n5_s3`, `F2u_F3u_n4_s3`, `F2u_F3s_n4_s3`, `F2s_F3s_n4_s3`. These are among the 10 joins Y10 declined with three parts. The other 3 time out at n = 5.
* **Parts after the cut:** 2 in 44 joins, 3 in 10.
* **The remaining 20 grouped-reuse misses are timeouts** in per-σ part solving, all at n = 5.
* **Against the other arms,** grouped reuse certifies **no join that v7b or CDCL missed**. The union of all three is 38, v7b's count. Median CPU on its certifications is 1.4 s.
* **Controls (12 unjoined single components):**
  * the finder splits 10: single families have small vertex cuts too (2–3 variables);
  * 7 of those certify, all checked;
  * 3 time out, and 2 (F2 UNSAT at n = 4, 5) have no cut of size ≤ 3.
  * The "decomposition" of a single family is sound but offers no reuse to gain.

## Consequence

* **The grouping fixes Y10's decline rule:** +7 joins, no losses, no wrong answers. It also shows that cut-based decomposition is not join-specific: most single families have 2–3-variable vertex cuts.
* **Exact local reuse is dominated in one clock.** v7b ∪ CDCL already certify every join reuse certifies (38 vs 34), at about the same CPU as CDCL. Y10's conclusion stands with the improved finder.
* **Where reuse could still pay:** across many queries sharing parts (the cache), which a single cold process cannot exploit. That would need a compiled-state ledger entry, as in Y12's flags.

## Files

* Code: `experiments/claude_x110_separator_grouping.py`
* Results: `experiments/results/x110-separator-grouping/run.jsonl`, `run.json`
