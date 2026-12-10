# X18 / X22: two more one-clock policies on W6's 3,500

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md tasks X18 and X22. This follows X1.

## Protocol

* **Harness:** X1's (`experiments/claude_x1_one_clock.py`). Each (source, policy) pair is **one** process under RLIMIT_CPU = 10 s, covering imports, all routes, emission and the standalone check on the original bytes.
* **Freeze:** both policies were frozen in manifest v4 before the run. v3 is kept.
* **Command:** `python3 -m experiments.claude_x1_one_clock x18x22 W6DIR 3`
* **Scale:** 7,000 processes, **0 wrong, 0 errors**.

**Policies:**

| policy | order (slices) | task |
|---|---|---|
| struct2 | v85 (6 s) → w8b (1.5 s) → CDCL (rest) | X18: give v85 the time X1 found it lacked |
| interleave | CDCL (1 s) → w8 (1.5 s) → v67 (4.5 s) → CDCL (rest; a fresh run) | X22: one clock covering both of X1's best arms |

## Result

The first five columns are certified counts for each group (n).

| policy | late CDCL (109) | open (84) | w8 (397) | v67 (2,910) | **total (3,500)** | vs w6order (3,415) | vs struct (3,399) | vs cdcl (3,132) | CPU total |
|---|---|---|---|---|---|---|---|---|---|
| X1 w6order | 107 | 3 | 395 | 2,910 | 3,415 | — | — | — | 8,374 s |
| X1 struct | 106 | 1 | 393 | 2,899 | 3,399 | — | — | — | 7,997 s |
| **struct2** | 92 | 1 | 393 | 2,907 | **3,393** | +0 / −22 | +8 / −14 | +278 / −17 | 7,408 s |
| **interleave** | 96 | 3 | 395 | 2,910 | **3,404** | +0 / −11 | +15 / −10 | +285 / −13 | **3,553 s** |

* **Union of all five policies:** 3,417, the same as w6order ∪ cdcl.
* **W6's multi-deadline ledger:** 3,416.

## Findings

* **X18: a longer v85 slice does not help.**
  * struct2 recovers 8 of struct's v85-slice losses, but loses 14 others.
  * Most of the loss is **17 SAT late-CDCL rescues** that no longer fit after 6 s of v85.
  * Net, it is 6 below struct and 22 below w6order.
  * The X1 losses were a trade-off between v85's slice and the CDCL remainder, not a fixable shortfall.
* **X22: interleaving is the cheapest policy, but not the best coverage.**
  * CDCL's first second certifies 3,079 sources. The structural routes add 325, and CPU falls to **3,553 s**, 42 % of w6order's and below CDCL alone's 5,668 s.
  * It loses 11 sources against w6order: 13 SAT late-CDCL rescues, partly offset by gains elsewhere.
  * These SAT sources need more than 1 s of CDCL, and the final CDCL restarts from scratch with only about 3 s left. A resumable CDCL slice (keeping learned clauses across the structural steps) would remove that restart cost. That is a proposed follow-up.
* **No single-clock policy tested reaches the union of 3,417.** The best single policies are w6order (3,415, 8,374 s) and interleave (3,404, 3,553 s). That is a coverage / CPU trade-off: −11 sources for −58 % CPU.

## Files

* Per-source rows: `experiments/results/x1-one-clock/run_x18x22.jsonl`
* Summary: `experiments/results/x1-one-clock/run_x18x22.json`
* Manifest: `manifest.json` (v4; v3 kept as `manifest-v3.json`)
