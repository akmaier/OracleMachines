# W5: a growing family outside the full dispatcher

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W5.
Base commit: `f3f0f723`.

* **Code:** [`experiments/claude_w5_growing_family.py`](../../experiments/claude_w5_growing_family.py).
* **Output:** [`classify.json`](../../experiments/results/w5-growing-family/classify.json)
  and [`growth.json`](../../experiments/results/w5-growing-family/growth.json).
* **Replay:** `python3 -m experiments.claude_w5_growing_family classify`, then
  `python3 -m experiments.claude_w5_growing_family growth`.

## Part 1: V67's unresolved sources, by obstruction

There are 105 unique normalized sources. Each arm ran alone with 10 CPU s:

* **capacity:** V74's capacity step with V81's greedy start; UNSAT inputs only.
* **cdcl:** V89.
* **lift:** a new matching lift; SAT inputs only.

| truth | n | decided by an arm alone | obstruction |
|---|---|---|---|
| UNSAT | 47 | **32 by capacity alone** (4.8–9.6 s for the slowest), 1 by CDCL | **The dispatch's 2 s capacity budget.** All 32 are weak PHP (V62 / V72 / V61) plus one V70 fresh input. |
| UNSAT | 47 | 14 by none | 6 weak PHP, 3 scheduling, 3 random, 1 rand5, 1 V70 |
| SAT | 58 | 38 by CDCL alone (36 also by the lift) | **The dispatch's ordering.** Structural steps spend budget before CDCL. The lift **never** decided an input that CDCL alone missed (0 of 58). |
| SAT | 58 | 20 by none | 12 V54 matching-with-noise, 7 V72 weak PHP, 1 random |

So most of V67's misses are **budget and ordering losses** on weak PHP.
They are not missing proof systems.

## Part 2: a growing family with near-miss controls

The family is encoded weak PHP:

* encodings: Sinz, totalizer and bubble;
* k = 2, 3 and n = 8, 16, 32, 64;
* UNSAT with kn + 1 pigeons, and a SAT near-miss with kn pigeons;
* three presentations: original, signed-renamed and clause-shuffled.

Truth holds by construction. The table counts decided n-values out of 4.
Each "a / b" cell gives Sinz k = 2 as a and the range over the other five
encoding/k combinations as b.

| presentation | truth | dispatch (V67) | capacity alone | CDCL alone | lift | union |
|---|---|---|---|---|---|---|
| original | UNSAT | 3 / 2–3 (fails at n = 64, some at n = 32) | **4 / 4** | 0 | — | 4 |
| **renamed** | **UNSAT** | **0** | **0** (already at n = 8: declined or budget) | **0** | — | **0** |
| shuffled | UNSAT | 1–2 | 2–3 | 0 | — | 2–3 |
| original | SAT | 2–3 | — | 4 | 4 | 4 |
| renamed | SAT | 1–3 | — | 3–4 | 0 | 3–4 |
| shuffled | SAT | 2–3 | — | 4 | 3–4 | 4 |

## Findings

**The family. Signed-renamed encoded weak PHP, UNSAT side, is decided by
no arm at any size (0 of 24), including n = 8.**

* Its satisfiable near-miss siblings are decided by CDCL.
* The originals are decided by the capacity step at every n.
* So the obstruction is presentation, not size or proof strength. Hole
  recovery depends on polarity: V74's hole components follow the signs of
  the encoding's auxiliary clauses.
* This is the class that V94's canonical orientation targets. V94 part 2
  is running.

**Clause shuffling** costs the capacity step at n = 64, and for bubble
k = 3 already at n = 32. The hole components therefore also depend on
clause order, which is a weaker but real presentation effect.

**At n = 64 originals, the dispatch loses inputs that the capacity step
decides alone.** This is the 2 s capacity budget (V83 / V114). An adaptive
budget that grows with recognized hole size is the measured alternative.

**The matching lift adds nothing beyond CDCL.** It is sound (every model is
checked) but polarity-dependent in the same way as hole recovery: it gets
0 on renamed copies. Majority-polarity phases (W9) are the better SAT fix.

## Next (added to todo.md)

* **W10, held-out test:** apply V94's orientation to this family at fresh
  sizes and encodings.
* **W11, measured alternative:** a capacity budget scaled by recognized
  hole size, against the fixed 2 s.
