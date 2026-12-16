# AI11: 26 headline totals reported in this week's result docs (AE6, AF3, AF4, AF6, AF12, AG1, AG9, AH4, AH5, AH6, AH7, AI4, AI5) were recomputed by one script from the committed ledgers, and all 26 match the documented figure exactly. Side by side, the same frozen v7k23 decides 3,459 W6 sources in the frozen run but 3,470–3,472 in the four later paired panels, an 11–13-source spread from host load alone

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md task AI11.

## Method (`experiments/claude_ai11_ledger_audit.py`)

Each check reads one committed ledger, recomputes one total with the doc's stated rule, and compares it with the number written in the doc. The rule is "certified and replay ok" for panels, and the route's own certified / model status for isolated routes. No solver runs.

**Result file:** `audit.json`. Run `python3 -m experiments.claude_ai11_ledger_audit` from the repository root to reproduce it.

## Result: 26 / 26 match

| check | documented | recomputed |
|---|---|---|
| AE6 X253 v7k25a / v7k23 | 182 / 181 | 182 / 181 |
| AE6 W6 v7k25a / v7k23 | 3,472 / 3,472 | 3,472 / 3,472 |
| AF12 X253 v7k25 / v7k23 | 185 / 180 | 185 / 180 |
| AF12 W6 v7k25 / v7k23 | 3,471 / 3,471 | 3,471 / 3,471 |
| AH5 X253 v7k23r / v7k23 | 180 / 178 | 180 / 178 |
| AH5 W6 v7k23r / v7k23 | 3,474 / 3,471 | 3,474 / 3,471 |
| AI5 X253 v7k23r2 / v7k23 | 179 / 181 | 179 / 181 |
| AI5 W6 v7k23r2 / v7k23 | 3,470 / 3,470 | 3,470 / 3,470 |
| X253 frozen v7k23 (j3 ledger) | 180 | 180 |
| W6 frozen (X251 ledger) | 3,459 | 3,459 |
| AG1 portfolio, any arm (of 41) | 15 | 15 |
| AF3 02401, pm seeds solved | 6 | 6 |
| AF6 certified | 6 | 6 |
| AG9 certified (3 timeouts + 6 siblings) | 9 | 9 |
| AH7 certified (of 8) | 6 | 6 |
| AH4 Mycielski decided (of 8) | 7 | 7 |
| AI4 van der Waerden decided (of 12) | 12 | 12 |
| AF4 Latin completion decided (of 22) | 22 | 22 |

## Reading

* **The ledgers and the docs agree.** Every total quoted this week can be rebuilt from the committed files.
* **The same arm's baseline moves with load.** v7k23's own totals in the paired panels are W6 3,472 (AE6), 3,471 (AF12, AH5), 3,470 (AI5) and X253 178–181, against the frozen runs' 3,459 / 180. So any single-run delta of ±1–3 sources between two arms is within the host's run-to-run spread (AI5's reruns). Only reproducible changes, like AI5's random3__200_12, should count as gains.

## Files

* Script: `experiments/claude_ai11_ledger_audit.py`
* Result: `experiments/results/ai11-ledger-audit/audit.json`
