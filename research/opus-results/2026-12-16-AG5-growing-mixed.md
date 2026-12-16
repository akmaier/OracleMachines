# AG5 (frozen prediction falsified): On the growing mixed chain family (s = 6; development lengths t = 8, 16; held-out t = 24, 31), the frozen rule loses first, not generic CDCL. CDCL decides every one of the 32 positive presentations within 3.3 s, all checked. The rule's UNSAT cost grows from 2.2–3.9 s (t = 8) through 5.8–8.3 s (t = 16) to timeouts on 6 held-out UNSAT presentations. The structural-only region is empty: by distinct bytes and by logical pairs, both 26, CDCL only 6, rule only 0, neither 0

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG5.

## Protocol (frozen in `experiments/claude_ag5_growing_mixed.py` at `4f77ff7f1`, before any source was generated)

**Basis.** AC14's ledger only. At s = 5, the UNSAT presentations cost CDCL 0.15 / 0.86 s and the rule 0.92 / 1.71 s (t = 8 / 16). With 2^s > 2t + 1, refuting needs a counting argument through t layers.

**Family.**
* s = 6, patterns `TA…` (mixed) and `A^t` (all adder).
* Development lengths t = 8, 16; held-out lengths t = 24, 31.
* SAT and UNSAT siblings from AC4's `end_sets`.
* Canonical and signed presentations.
* Damaged interfaces at every length on the mixed pattern: rotated, and missing (one layer clause dropped).

**Arms.** AC14's arm runner, unchanged: `full` (AC4's frozen rule) and `generic` (V89 CDCL). Each gets one 10 s CPU slice, and every result is checked on the source.

**Prediction (frozen).** At t = 31, CDCL exceeds 10 s on at least one UNSAT presentation that the rule decides. It is falsified if CDCL decides every held-out UNSAT presentation.

**Uniqueness.** AG6's `uniqueness_check` passed before solving: 64 presentations, 64 distinct byte strings.

**Host.** Load ≈ 3.7–5.3.

**Results files:** `run.jsonl` `5487ed66…`, `run.json` `1a5a87d9…`.

## Result

**Positive presentations: rule (`full`) and CDCL (`generic`), CPU s.** In each cell the first number is canonical, the second signed.

| t | pattern | clauses | UNSAT rule | UNSAT CDCL | SAT rule | SAT CDCL |
|---|---|---|---|---|---|---|
| 8 | mixed | 3,246 | 3.84 / 3.85 | 0.08 / 0.10 | 0.18 / 0.19 | 0.01 / 0.02 |
| 8 | adder | 330 | 2.17 / 3.30 | 0.006 / 0.007 | 0.02 / 0.03 | 0.001 / 0.001 |
| 16 | mixed | 6,482 | 8.01 / 8.33 | 0.46 / 0.50 | 0.37 / 0.40 | 0.04 / 0.06 |
| 16 | adder | 650 | 5.77 / 6.96 | 0.03 / 0.03 | 0.04 / 0.07 | 0.005 / 0.002 |
| **24** | mixed | 9,718 | **timeout / timeout** | 1.15 / 1.60 | 0.59 / 0.65 | 0.03 / 0.07 |
| **24** | adder | 970 | 9.49 / 9.64 | 0.08 / 0.08 | 0.07 / 0.11 | 0.003 / 0.05 |
| **31** | mixed | 12,914 | **timeout / timeout** | 3.04 / 3.25 | 0.85 / 0.93 | 0.12 / 0.49 |
| **31** | adder | 1,250 | **timeout / timeout** | 0.17 / 0.14 | 0.09 / 0.16 | 0.009 / 0.019 |

* **Wrong answers:** none. Every decision was checked on its source.
* **Prediction:** held-out UNSAT presentations where CDCL times out and the rule decides: **none**. The prediction is falsified; the opposite happens on 6 presentations.

### Intersections (32 positive presentations)

| | both | rule only | CDCL only | neither |
|---|---|---|---|---|
| by distinct source bytes (32) | 26 | **0** | 6 | 0 |
| by logical presentation pairs (32) | 26 | **0** | 6 | 0 |

| length | both | rule only | CDCL only |
|---|---|---|---|
| t = 8 | 8 | 0 | 0 |
| t = 16 | 8 | 0 | 0 |
| t = 24 | 6 | 0 | 2 |
| t = 31 | 4 | 0 | 4 |

The two counts agree because there are no duplicate presentations here (AG6's check).

### Damaged interfaces (32 rows)

| control | rule | CDCL |
|---|---|---|
| rotated (16) | SAT on all 16, checked (rotation breaks the reachable interval, so the UNSAT end set no longer covers it) | SAT on all 16, checked |
| missing (16) | **declined** on all 16 | SAT 10, UNSAT 6, all checked: UNSAT siblings at t ≤ 24 stay UNSAT, at t = 31 become SAT, SAT siblings stay SAT |

Neither arm returned a wrong answer on the damaged sources. The rule's checked SAT decisions on rotated chains are valid on the bytes, as in AC4.

## Reading

* **The rule's UNSAT certificate is what grows.** The rule builds, per layer, a prefix tree of RUP lemmas over all 2^s values outside the reachable set, about t · 2^s lemmas, and checks them. At s = 6 that is 1,500–2,000 lemmas at t = 24–31, each checked by propagation through a layer of up to about 400 clauses.
* **CDCL meets no counting barrier at these sizes.** x_t = t + Σ c_j through adder or table layers is refuted in ≤ 3.3 s, growing roughly linearly in clause count.
* **So the predicted "CDCL loses first" region does not exist on this family at s = 6, t ≤ 31.** The structural-only region is empty, which the row accepts as a completed result.
* **Where it might exist.** Larger s at a fixed small t would make CDCL's counting harder without growing the rule's t · 2^s as fast. That needs a new frozen prediction and was not run here.

## Files

* Protocol, generator and evaluation: `experiments/claude_ag5_growing_mixed.py`
* Results: `experiments/results/ag5-growing-mixed/run.jsonl`, `run.json`
