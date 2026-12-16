# AH9 (frozen prediction falsified again): Growing the width s at fixed length t = 4 does not make generic CDCL lose first either. CDCL decides all 32 presentations within the clock, every answer checked; the hardest is mixed UNSAT at s = 12, 196,790 clauses, 4.4–5.7 s. The combined rule (AH8: guard → AC4, else the adder recogniser) decides every all-adder presentation in ≤ 0.02 s, but runs out of clock on every mixed UNSAT presentation from s = 8 and every mixed SAT presentation from s = 10. Structural-only region: empty again (both 22, CDCL only 10, rule only 0, neither 0)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH9.

## Protocol (frozen in `experiments/claude_ah9_growing_width.py` at `e798e3ecb`, before generation)

**Family.**
* t = 4, with patterns `TATA` (mixed) and `AAAA` (all adder).
* Widths: s = 6, 8 for development; s = 10, 12 held out.
* SAT and UNSAT siblings from AC4's `end_sets`.
* Canonical and signed presentations.

**Arms.** One 10 s CPU slice each, with every decision checked on the source:
* **combined:** AH8's rule.
* **generic:** V89 CDCL.

**Prediction (frozen).** On the held-out widths, CDCL exceeds the slice on at least one UNSAT presentation the combined rule decides, and the combined rule decides every held-out UNSAT presentation.

**Uniqueness.** AG6's `uniqueness_check` passed: 32 presentations, 32 distinct byte strings.

**Host.** Load 5.0–7.2.

**Results files:** `run.jsonl` `129596a1…`, `run.json` `0826e57d…`.

## Result

Per cell, canonical / signed. Times in seconds.

| s | pattern | clauses | UNSAT, combined | UNSAT, CDCL | SAT, combined | SAT, CDCL |
|---|---|---|---|---|---|---|
| 6 | mixed | 1,628 | AC4 2.02 / 2.07 | 0.02 / 0.02 | AC4 0.08 / 0.10 | 0.005 / 0.009 |
| 6 | adder | 170 | adder 0.008 / 0.008 | 0.002 / 0.002 | adder 0.006 / 0.003 | 0.001 / 0.001 |
| 8 | mixed | 8,314 | **cap / cap** | 0.11 / 0.14 | AC4 1.56 / 1.82 | 0.03 / 0.04 |
| 8 | adder | 228 | adder 0.017 / 0.011 | 0.003 / 0.003 | adder 0.004 / 0.007 | 0.001 / 0.002 |
| **10** | mixed | 41,112 | **cap / cap** | 0.76 / 0.90 | **cap / cap** | 0.18 / 0.25 |
| **10** | adder | 286 | adder 0.016 / 0.020 | 0.003 / 0.003 | adder 0.004 / 0.004 | 0.001 / 0.001 |
| **12** | mixed | 196,790 | **cap / cap** | 4.38 / 5.68 | **cap / cap** | 1.03 / 1.56 |
| **12** | adder | 344 | adder 0.021 / 0.021 | 0.003 / 0.003 | adder 0.008 / 0.004 | 0.001 / 0.001 |

* **Wrong answers:** none.
* **Prediction.**
  * Held-out UNSAT presentations where CDCL times out and the rule decides: **none**.
  * Held-out UNSAT presentations the rule misses: 4, all mixed (s = 10, 12; canonical and signed).
  * The prediction is falsified on both counts.

| | both | rule only | CDCL only | neither |
|---|---|---|---|---|
| by distinct bytes (32) | 22 | **0** | 10 | 0 |
| by logical pairs (32) | 22 | **0** | 10 | 0 |
| s = 6 | 8 | 0 | 0 | 0 |
| s = 8 | 6 | 0 | 2 | 0 |
| s = 10 / 12 | 4 / 4 | 0 / 0 | 4 / 4 | 0 / 0 |

## Reading

* **On mixed chains the rule loses in s as well as in t.** A table layer is s · 2^(s+1) clauses: 196,790 at s = 12. AC4 probes 2^(s+1) values per layer through those clauses. CDCL instead refutes the end set with a short search, because the table layers make x_j = x_{j−1} + 1 + c_j directly propagatable, and stays at ≤ 5.7 s.
* **On all-adder chains both arms are instant.** The adder recogniser takes ≤ 0.02 s, and CDCL ≤ 0.003 s. The counting argument through s-bit ripple adders at t = 4 is easy for CDCL at s ≤ 12.
* **So a "CDCL loses first" region did not appear on this family in t (AG5) or in s (AH9).** Together with AC14's zero marginal coverage, this mixed-chain lineage gives no evidence that a structural route is needed. The structural rules are slower than CDCL wherever both decide.

## Files

* Protocol, generator and evaluation: `experiments/claude_ah9_growing_width.py`
* Results: `experiments/results/ah9-growing-width/run.jsonl`, `run.json`
