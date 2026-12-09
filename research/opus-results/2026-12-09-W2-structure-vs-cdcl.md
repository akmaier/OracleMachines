# W2: separate structural gains from the general solver

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W2.

* **Code:** [`experiments/claude_w2_structure_vs_cdcl.py`](../../experiments/claude_w2_structure_vs_cdcl.py).
* **Output:** [`run.json`](../../experiments/results/w2-structure-vs-cdcl/run.json).
* **Replay:** `python3 -m experiments.claude_w2_structure_vs_cdcl`.

## Method

There are two arms, each with 10 CPU s in `trial()`:

* **v67:** V67's frozen dispatch;
* **cdcl:** V36's CDCL alone, the same core V67 ends with.

There are three sets, one presentation per normalized hash:

* **formerly_open:** the 108 F114 hashes whose December 8 status was not
  "decided";
* **v67_misses:** the 105 unique sources V67 left undecided;
* **structural:** 105 sources V67 decided by a structural step, sampled per
  step in proportion with seed 2. All 105 are UNSAT.

Outcomes near the limit were repeated: 226 repeats, and 1 changed its
answer.

## Results (0 wrong)

| set | n | v67 only | CDCL only | both | open |
|---|---|---|---|---|---|
| formerly open, SAT | 74 | 0 | 0 | **74** | 0 |
| formerly open, UNSAT | 34 | 0 | 0 | **34** | 0 |
| V67 misses, SAT | 58 | 0 | **18** | 0 | 40 |
| V67 misses, UNSAT | 47 | 1 | 1 | 0 | 45 |
| **structural, UNSAT** | 105 | **31** | 0 | 74 | 0 |

## Findings

**Every formerly open F114 source is decided by CDCL alone (108 of 108).**

* V67 decides each of them in its CDCL step as well.
* CDCL alone is faster on this set: 6.3 s against 33.8 s in total. The
  structural steps in front of CDCL cost time and gain nothing.
* **The December 9 gains on F114 come from the general solver, not from
  structure.**

**The structural steps give certified gains on structured families:
31 of 105.** These are sources that CDCL alone misses within 10 s:

| step | sources CDCL alone misses |
|---|---|
| capacity | 14 of 41 |
| GF(2) | 10 of 13 |
| counting | 7 of 17 |

* Hall, shaped Hall, literal counting and the second Hall step (v59) add
  nothing over CDCL in this sample.
* On the 74 sources both arms decide, CDCL alone uses 32.1 s against 42.7 s.

**On V67's misses, CDCL alone decides 18 SAT** that V67 loses to its
ordering, matching W5 and V93. It also decides 1 UNSAT,
`wphp_commander_4_32`. V67 decides 1 UNSAT on a repeat run,
`ordering_15`; that is the one result that changed between repeats. The
other 85 sources stay open under both arms.

## Consequence

Structure should be claimed only where CDCL alone fails. That is
capacity, GF(2) and counting on structured panels, and the newer
certificate kinds (V95–V118), which are not in V67. It is not a source of
gains on F114. The ordering losses support V93's CDCL slice before the
structural steps.
