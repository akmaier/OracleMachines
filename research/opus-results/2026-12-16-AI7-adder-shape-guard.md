# AI7 (decisions kept; "≤ 10 ms" missed on large inputs): A clause-width count guard in front of AH8's adder recogniser keeps every decision of AH8's combined rule on the 553-source panel: 280 table and 66 adder decisions, with 0 losses and 0 gains. It passes all 84 all-adder members and no other source, and cuts nonmember CPU from 8.57 s to 0.70 s in total and from 1.08 s to 0.052 s at most. The median nonmember is rejected in 0.3 ms, but 18 of 141 take 10–52 ms, so the row's "≤ 10 ms" fails on the largest W6 files (up to about 4 MB). The guard is O(m), about 0.5 µs per clause

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI7.

## Guard (`experiments/claude_ai7_adder_shape_guard.py`)

**Template counts.** Measured on AA5's ripple-adder template for s = 2–8 and t = 1–4:
* s unit clauses (x₀);
* per layer, 2s − 2 binary and 5s − 1 ternary clauses;
* e end clauses of width s, with e ≤ 2^s.

**Guard.** One pass over the clauses:
* s = the number of unit clauses (distinct variables, s ≥ 2);
* every clause has width 1, 2, 3 or s;
* the width counts must fit some integer t ≥ 1 and e ∈ [0, 2^s]:

| s | c₂ | c₃ | c_s |
|---|---|---|---|
| s ≥ 4 | t(2s − 2) | t(5s − 1) | e |
| s = 3 | t(2s − 2) | t(5s − 1) + e | — |
| s = 2 | t(2s − 2) + e | t(5s − 1) | — |

**Soundness of use.** The guard only decides whether the recogniser runs. Every acceptance still comes from the recogniser's bijection, multiset and lifted, checked decision (AH8). A false pass costs time but cannot change a verdict. Widths and counts are invariant under signed renaming and shuffles.

**Pre-check.** The guard passed every all-adder chain built by AA5 and by AC4's `mixed(…, 'A' * t)` for s = 2, 3, 4, 6, 8, 12 and t = 1, 4, 8, and rejected every mixed `TA…` chain.

**combined2** = AH8's rule with this guard before the recogniser: if the guard fails, the rule declines.

## Panel

AH8's 553 sources (AG13's panel, same seeds), with one 10 s slice each for `combined` (AH8) and `combined2`. Load 5.6–7.0.

**Results files:** `run.jsonl` `14f06785…`, `run.json` `36cf0766…`.

| group | n | shape guard passes | decisions, combined / combined2 | losses / gains | CPU total, combined / combined2 | CPU max, combined / combined2 |
|---|---|---|---|---|---|---|
| table members | 328 | 0 | 280 / 280 | 0 / 0 | 96.5 / 96.7 s | 10.0 / 10.0 s |
| all-adder members | 84 | **84 / 84** | 66 / 66 | 0 / 0 | 42.8 / 42.8 s | 10.0 / 10.0 s |
| nonmembers (W6) | 141 | **0** | 0 / 0 | 0 / 0 | 8.57 / **0.70 s** | 1.08 / **0.052 s** |

**Nonmember rejection time** (combined2, including AG13's guard):

| | value |
|---|---|
| median | 0.3 ms |
| sources above 10 ms | 18 / 141 |
| slowest | 02902 52 ms, 02903 52 ms, 02870 49 ms, 02807 48 ms, 02871 47 ms (the 1–4 MB wphp files) |

## Reading

* **The guard does its job.** It removes the recogniser's cost from every nonmember (8.57 s → 0.70 s in total) without losing any decision.
* **The cost is linear in the number of clauses,** about 0.5 µs per clause in Python, so a 10 ms bound holds only up to roughly 20,000 clauses. "Rejects all nonmembers in ≤ 10 ms" therefore fails as stated on the largest W6 files; "O(m), ≤ 52 ms on W6" holds.
* **Further speed-up:** count widths from the bytes without parsing, for example by counting spaces per line with a C-level split. Not needed for correctness.

## Files

* Code: `experiments/claude_ai7_adder_shape_guard.py`
* Results: `experiments/results/ai7-adder-shape-guard/run.jsonl`, `run.json`
