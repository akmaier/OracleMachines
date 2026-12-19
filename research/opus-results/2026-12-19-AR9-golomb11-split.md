# AR9 — Golomb m = 11, L = 71 under a 10-position split: 1,014 of 1,024 cases refuted in 2,027 s; the 10 sparsest prefixes each exceed 600 s

Task (todo.md AR9): Golomb m = 11, L = 71 (AO7: monolithic V89 > 3,600 s) by a 10-position split (1,024 cases), solve
only, with a per-case cap of 600 s. Report the total CPU and the hardest cases, or the measured gap.

**Verdict: gap measured.** All 1,024 cases ran within the 4 h budget.

- **Refuted: 1,014 cases**, in 2,026.9 s of CPU together.
  - Median 0.19 s; 923 cases under 1 s.
  - The largest refuted case took 568.9 s, and the next ones 53.9, 48.7 and 44.4 s.
- **Capped at 600 s: 10 cases**, exactly the sparsest prefixes:
  - none of positions 1–10 marked;
  - exactly one of positions 1–9 marked (one case each for positions 1–7 and 9);
  - only position 10 marked.

  Each of these leaves almost the whole ruler to search, so CDCL faces nearly the original problem.
- **No case was SAT**, consistent with 72 being optimal for 11 marks.
- **Total:** 8,043 s of CPU, including the 10 capped cases at about 600 s each.

## Protocol (`experiments/claude_ar9_golomb11_split.py`)

- **Source:** AL4's `golomb(11, 71)` (70,662 clauses).
- **Split:** sep = x₁..x₁₀, the marks at positions 1–10, giving 1,024 sign assignments in seeded order (`random.Random('ar9')`).
- **Solving:** V89 per case on the source plus the case's units, with a 600 s cap per case and a 4 h budget.

Results are in `experiments/results/ar9-golomb11-split/` (`run.json`, `cases.jsonl`). Load average was about 23–24.

| | value |
|---|---|
| cases | 1,024 (all run) |
| refuted | 1,014, total 2,026.9 s, median 0.19 s, max 568.9 s |
| capped (> 600 s) | 10: sigma with 0 or 1 marks among positions 1–10 |
| > 60 s | 11 (the 10 capped and 1 at 568.9 s) |

## Conclusion

AR9 **measures the gap**. A positional split refutes 99% of m = 11 cheaply, but the residual difficulty concentrates in the 10 sparse-prefix cases, each beyond 600 s of CDCL.

A refutation would need those cases split further, on positions 11–20 inside the 10 hard cases, or a symmetry or structural argument. The mirror symmetry of rulers alone does not remove them.
