# AG13: One full transition table forces m ≥ s · 2^(s+1) clauses, so a table-containing mixed chain has width s < log₂ m. The O(m) guard "s · 2^(s+1) ≤ m" (s = the number of unit variables), run before AC4's probes, passes on all 328 table members and changes none of AC4's 280 checked decisions. On 141 arbitrary W6 nonmembers it declines all of them in ≤ 8.5 ms, where AC4 spends up to 2.4 s to decline. The price is on table-free all-adder chains, where no such bound exists: the guard declines 28 of 84 and loses 20 of AC4's 58 checked decisions there. That is the claim's scope, not a defect

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG13.

## Size implication (proof)

Y11's explicit table layer (AC4's 'T') has one clause per (value v ∈ [0, 2^s), control e ∈ {0, 1}, output bit b < s). That is exactly **s · 2^(s+1)** clauses. This was confirmed on generated layers for s = 2, 3, 4, 5, 6, 8: one-layer T chains have s · 2^(s+1) + s units + |R| end clauses. All 328 table members here satisfy m ≥ s · 2^(s+1), with 0 violations.

A chain with at least one table layer therefore has m ≥ s · 2^(s+1). Hence 2^s ≤ m / (2s) and **s ≤ log₂ m − 1 − log₂ s < log₂ m**: the recoverable width is logarithmic in the source size. ∎

## Guard and the bound on failed candidates

**Guard** (`experiments/claude_ag13_table_width_guard.py`).
* s = the number of unit-clause variables, which is AC4's step 1, B₀.
* Pass iff s ≥ 1 and s · 2^(s+1) ≤ m.
* It costs O(m) and runs before any probe.
* By the proof above, every member with a table passes.

**Bound after the guard, on any input.** AC4's probing makes 2^s values × 2 controls = 2^(s+1) unit propagations per layer, each over ≤ m clauses, for ≤ m layers (each layer consumes ≥ 1 clause). The total is ≤ m · 2^(s+1) · m ≤ m · (m / s) · m = m³ / s clause visits. Every failed candidate is polynomially bounded. Without the guard, the probing is 2^(s+1) per layer with s unbounded relative to m. The wide adders below show this, at m ≈ 230–400 clauses and s = 8–14.

## Comparison under the same clock

**Arms.** `ac4` (AC4's frozen rule) and `guarded` (the guard, then AC4's rule). Each gets one 10 s CPU slice using AG2's slice semantics (accept / decline / cap / error). Decisions are checked by AC4's `check` on the source.

**Host.** Load ≈ 5.5–7.1.

**Results files:** `run.jsonl` `45061cc6…`, `run.json` `1f625616…`.

| group | n | guard passes | checked decisions, ac4 / guarded | caps, ac4 / guarded | CPU total, ac4 / guarded | wrong |
|---|---|---|---|---|---|---|
| (a) members with ≥ 1 table (AC4 ledger positives with 'T', AG5 mixed) | 328 | **328** | **280 / 280** | 4 / 4 | 94.9 s / 94.5 s | 0 / 0 |
| (b) all-adder members (AC4 'A^t', AG5 adders, wide s = 8–14) | 84 | 56 | 58 / 38 | 10 / 2 | 158.5 s / 40.6 s | 0 / 0 |
| (c) nonmembers (AG1's 41 + 100 random W6) | 141 | **0** | 0 / 0 | 0 / 0 | 7.69 s (max 2.40 s) / **0.15 s (max 8.5 ms)** | 0 / 0 |

* **Gains by the guard:** none in any group.
* **Losses by the guard:** only in (b). All are table-free chains whose m < s · 2^(s+1):

  | chains | decisions lost |
  |---|---|
  | AC4 s = 5, t = 8 | 4 |
  | AC4 s = 6, t = 8 | 4 |
  | AC4 s = 6, t = 16 | 4 |
  | wide s = 8 | 3 |
  | wide s = 10 | 2 SAT |
  | wide s = 12 | 2 SAT |
  | wide s = 14 | 1 SAT |

### Wide all-adder chains (t = 4): AC4's exponential probing, unguarded

| s | m | AC4 UNSAT (canonical / signed) | AC4 SAT (canonical / signed) | guarded |
|---|---|---|---|---|
| 8 | 228 | UNSAT 8.59 s / **cap** | SAT 0.05 / 0.09 s | declined in < 1 ms |
| 10 | 286 | cap / cap | SAT 0.22 / 0.39 s | declined |
| 12 | 344 | cap / cap | SAT 1.07 / 2.10 s | declined |
| 14 | 402 | cap / cap | SAT 5.04 s / cap | declined |

AC4's UNSAT certificate needs all 2^s values per layer. At m ≈ 230–400 that blows the clock from s = 8 on: 2^14 · 2 probes per layer. The guard stops this before any probe.

## Reading

* **The size implication is exact and cheap to test.** For table members the guard is free (≤ 0.6 ms) and loses nothing: identical decisions and caps on 328 members.
* **On arbitrary nonmembers it is the bound the row asked for.** Every W6 input is rejected in O(m) time, at most 8.5 ms, before any exponential probe. Unguarded AC4 spends up to 2.4 s on them.
* **Table-free adder chains are outside the implication**, since their width is not bounded by size. The guard declines exactly those whose s is too large for a table. Those chains belong to an adder-specific recognizer (AB2 / X150) or to CDCL, which AG5 shows is fast on them. A combined rule, guard-then-AC4 for table chains plus AB2 for pure adders, would keep both. It was not run here.

## Files

* Code: `experiments/claude_ag13_table_width_guard.py`
* Results: `experiments/results/ag13-table-width-guard/run.jsonl`, `run.json`
