# AH8 (decisions confirmed, O(m) part not shown): The combined rule keeps every one of AC4's checked decisions on AG13's panel (339 = 280 table + 59 adder, 0 losses) and gains 7 wide all-adder UNSAT chains AC4 cannot finish (s = 8–14). The combined rule is AG13's guard then AC4, else the signed adder recogniser (X154 + AB3, lifted and checked). It also cuts adder-group CPU from 159 s to 42 s. It declines all 141 nonmembers, but the adder recogniser now runs on each of them, up to 1.12 s. That is cheaper than AC4's 2.47 s but no longer AG13's ≤ 8.5 ms O(m) guard, so the O(m) half of the claim is not shown

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH8.

## Rule (`experiments/claude_ah8_combined_rule.py`)

One 10 s CPU slice with AG2's semantics:

1. **Guard passes** (AG13: s · 2^(s+1) ≤ m): AC4's frozen rule, with its decision checked.
2. **Guard fails:** X154.recover, then AB3.check_syntactic. It accepts only if the template bijection holds, the clause multiset is equal, and X150's decision lifts to the source: the model is evaluated, or the RUP refutation checked.
3. **Otherwise:** decline.

**Panel.** AG13's, regenerated identically (same seeds): 328 table members, 84 all-adder members (including wide s = 8–14) and 141 W6 nonmembers.

**Host.** Load 4.3–7.4.

**Results files:** `run.jsonl` `301913f4…`, `run.json` `aea0e452…`.

## Result

| group | n | AC4 decisions | combined | losses | gains | via AC4 / via adder recogniser | caps, AC4 / combined | CPU total, AC4 / combined | CPU max, AC4 / combined | wrong |
|---|---|---|---|---|---|---|---|---|---|---|
| table members | 328 | 280 | **280** | 0 | 0 | 280 / 0 | 4 / 4 | 96.0 / 95.4 s | 10.0 / 10.0 s | 0 / 0 |
| all-adder members | 84 | 59 | **66** | **0** | **7** | 38 / 28 | 9 / 2 | 159.2 / **41.8 s** | 10.8 / 10.0 s | 0 / 0 |
| nonmembers (W6) | 141 | 0 | 0 | 0 | 0 | — | 0 / 0 | 7.68 / 8.19 s | 2.47 / **1.12 s** | 0 / 0 |

AC4 decides 59 adder members here against 58 in AG13. The difference is one source near the clock, under different load.

**Gains: all wide all-adder UNSAT chains at t = 4,** where AC4's 2^s probing runs out of clock:

| s | presentations gained |
|---|---|
| 8 | signed |
| 10 | canonical, signed |
| 12 | canonical, signed |
| 14 | canonical, signed |

The recogniser maps each one onto the adder template and lifts X150's refutation in well under 10 s.

## Reading

* **The decision half of the claim holds.** No AC4 decision is lost (339 / 339 kept), 7 are gained, and none is wrong. The guard sends every table chain to AC4 unchanged. Chains it rejects are exactly those where AC4's exponential probing is unnecessary, because the adder structure is recognised directly.
* **The O(m) half does not hold as stated.** On nonmembers the guard fails, so the recogniser runs. X154.recover plus AB3's check cost up to 1.12 s on a W6 source (8.19 s over 141). That is still cheaper than AC4 alone, but the recogniser's worst-case bound is not shown here.
* **To restore O(m) declines,** the recogniser needs its own cheap guard: an adder chain has exactly s units, end clauses of width s, and a fixed per-layer clause count. Such a test would reject W6 sources in linear time before recovery. It was not built here.

## Files

* Code: `experiments/claude_ah8_combined_rule.py`
* Results: `experiments/results/ah8-combined-rule/run.jsonl`, `run.json`
