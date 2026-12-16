# AC3: AB3's probing decisions survive completion of the bijection under one 10 s clock per attempt: 72 / 72 positive and reversal rows decided, 0 losses, 0 false accepts. The completion AB3's timer left out costs up to 0.77 × the recognition (up to 2.47 s); the largest member (s = 12, t = 64, UNSAT) needs 9.36 s end to end. On AB4's width-three adder controls the probing recoverer declines 6 / 6 (the syntactic one decides them)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC3.

## Method (`experiments/claude_ac3_probe_completion.py`, base `7d50e0c1`)

**What AB3's timer missed:** AB3's recorded probing time stops after X184.recover_fast. Everything after it was outside the timer: completing the carry map (full_map_probing), the multiset reconstruction, X150's proof / model construction, and the replay on the original source.

**Stages:** for both of AB3's recoverers, each attempt runs its stages in order inside one 10 s CPU slice (V93):

| stage | what it does |
|---|---|
| recognition | X154.recover (syntactic) or X184.recover_fast (probing) |
| completion | full_map_probing (probing only) |
| bijection | the map covers every input variable once |
| multiset | the template mapped through the map equals the input as a clause multiset |
| construction | X150.decide plus mapping its model / lemma lines to the input's literals |
| replay | the model checked on every input clause, or the lines checked by check_rup on the normalised input |

A clock-out is charged to the stage it occurs in.

**Inputs:**
* AB3's 96 rows, regenerated exactly as AB3 builds them: 36 positives, 12 each of the three reversals, 12 coupled, 12 interface. The counts match AB3's run.json.
* AB4's 24 width-three controls: s = 3, t = 4 / 16 / 64, UNSAT / SAT, table (Y11) and adder (AA5), canonical and random labels, built as AB4 builds them.

**Results files:** `run.jsonl` `44f1bbd6…`, `run.json` `979539d7…`.

## Result

**Losses** (members that run out of the clock): **0**. **False accepts** (a non-member decided): **0**.

| group (n) | syntactic | probing | probing max total | probing max stage CPU |
|---|---|---|---|---|
| positives (36) | 36 decided | 36 decided | 9.36 s | recognition 3.57, completion 2.47, replay 2.80, construction 0.51 |
| reversal bits / layers / complement (12 each) | 12 decided each | 12 decided each | 1.5–1.8 s | recognition ≤ 1.06, completion ≤ 0.58 |
| coupled (12, non-members) | 12 declined | 10 declined, 2 completion failed | 2.70 s | |
| interface (12, non-members) | 12 declined | 12 declined | 3.18 s | |
| AB4 adder, canonical / random (6 / 6) | 6 / 6 decided | **6 / 6 declined** (≤ 0.009 s) | | |
| AB4 table, canonical / random (6 / 6, not adders) | 6 / 6 declined | 6 / 6 completion failed (≤ 0.89 s) | | |

**Probing on its 72 decided members:**
* total median 0.40 s, max 9.36 s;
* completion is ≈ 39–41 % of the total on the largest rows, and at most 0.77 × the recognition time.

**The three most expensive** (probing, all positives at t = 64):

| row | recognition | completion | construction | replay | total |
|---|---|---|---|---|---|
| 12_64_unsat | 3.56 | 2.44 | 0.51 | 2.80 | **9.36 s** |
| 12_64_sat | 3.57 | 2.47 | 0.20 | 0.005 | 6.27 s |
| 10_64_unsat | 2.30 | 1.41 | 0.44 | 2.09 | 6.26 s |

The syntactic recoverer's largest total is 3.63 s (12_64_unsat, of which replay 2.95 s).

## Reading

* **AB3's correctness result stands under the full cost.** Every probing decision completes, reconstructs, constructs and replays within one 10 s clock. 12_64_unsat (9.36 s) is the only one near the edge.
* **AB3's probing timings understate the cost.** Completion adds up to 0.77 × the recognition; with construction and replay included, the end-to-end cost is 1.5–2.6× the recorded recognition on the large rows.
* **Width-three adder controls are declined by the probing recoverer at once** (≤ 0.009 s), while syntactic decides them. Table controls pass probing's recognition but fail its completion, which is correct, since they are not adders. AB4's cost matrix should therefore not credit probing on s = 3 adders.

## Files

* Code: `experiments/claude_ac3_probe_completion.py`
* Results: `experiments/results/ac3-probe-completion/run.jsonl`, `run.json`
