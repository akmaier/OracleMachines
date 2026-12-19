# T19-11 — splitting AR9's 10 capped Golomb m = 11 cases on positions 11–16 refutes 639 of 640 sub-cases; 9 of the 10 cases are fully refuted, and one sub-case remains (no mark at positions 1–16, capped at 600 s)

Task (todo.md T19-11): do AR9's 10 capped Golomb cases (m = 11, L = 71, split on the marks at positions 1–10) fall to a second-level split?

**Method** (`experiments/claude_t19_11_golomb_subsplit.py`):

- Each capped case is split on the marks at positions 11–16: 64 sub-cases per case, 640 in all.
- V89 runs per sub-case on source + the case's 10 units + 6 more, with a 600 s cap per sub-case and a 5 h CPU budget.
- Sub-cases run in seeded order (`random.Random('t19-11')`).

**Result.** All 640 sub-cases ran, using 4,010 s of CPU in total. Load was about 10–12.

| | count |
|---|---|
| sub-cases refuted | **639** (median 0.14 s; the 5 slowest 186–259 s) |
| sub-cases capped at 600 s | **1** |
| AR9 hard cases fully refuted | **9 / 10** |

**The one capped sub-case:** case σ = all of positions 1–10 unmarked, sub-split all of positions 11–16 unmarked. That is the ruler with no mark at positions 1–16: after mark 0, all 10 remaining marks lie in 17–71. It is the most spread-out corner of the search space, and the hardest.

**Status of the m = 11, L = 71 split.**

- AR9: 1,014 cases refuted.
- Here: 9 more, fully refuted at the second level.
- Remaining: 1 sub-case, positions 1–16 unmarked.

A third-level split of that sub-case, on positions 17–22, would complete the split. That and assembling and checking the certificate is U19-05.

Results are in `experiments/results/t19-11-golomb-subsplit/` (`run.json`, `subcases.jsonl`).
