# F36: the hit port's name decides 3 or 4 covers

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F30.

* **Base revision:** `dba94979`.
* **Command (< 1 s):** `python3 -m experiments.claude_f36_three_or_four`
* **Code:** [`experiments/claude_f36_three_or_four.py`](../../experiments/claude_f36_three_or_four.py).
* **Output:** [`experiments/results/claude-f36-three-or-four/run.json`](../../experiments/results/claude-f36-three-or-four/run.json).

## Setup

* **Cases.** All 27 hit groups found so far: 7 from F30's panel and 20 from
  F32's hit set. A hit group is one where some port is the y end of at
  least four cross tables.
* **Data.** Cover counts are read from the committed F30 and F32 outputs.
  The tables are regenerated with the same seeds for F30, and read from
  the output for F32. No route was run.

## Rule (27 / 27)

**A hit group has 4 minimal covers iff its hit port is N or P, and 3 iff
it is a0 or a1.** The port names are those of `endpoints`.

| hit port | covers = 3 | covers = 4 |
|---|---:|---:|
| a0 | 5 | 0 |
| a1 | 10 | 0 |
| N | 0 | 4 |
| P | 0 | 8 |

* **The rest of the table pattern does not matter.** Multiplicity (4–6),
  the x ends, the number of distinct x ports (2–4) and the source groups
  all occur in both classes. For example, F18_g5_45 has only 2 distinct
  (i, x) ends and gets 4 covers; F32 hit_9 has 3 and gets 3. Other tables
  on the same group, and tables from it as an x end, do not change the
  count.

## Combined rule (F30 + F36)

The rule is checked on 1,560 groups, with 0 exceptions:

* **2 covers** when no port of the group is the y end of four or more
  tables;
* otherwise **3 covers** if that port is a0 or a1, and **4** if it is N
  or P.

This gives the split's joint-cover count from the cross tables alone, before
any capture. It is the input a cost-aware cap (F33) or an admission check
needs.

**Not explained:** why the threshold is four, and why the port names
split this way. The graph shapes (F30: two hubs plus one or two extra types)
suggest that a heavily used N/P port admits two extra types, and an a0/a1
port one. That is a hypothesis.
