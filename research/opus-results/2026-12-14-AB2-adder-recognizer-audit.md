# AB2: X150's adder recognizer also rejects in work unbounded by the input bytes (units plus one large ID force a rebuild of ~3.5 n clauses: 2.5 M clauses, 3.9 s from a 41-byte input); a count / ID / support guard makes failed recognition O(B log B), agrees with X150 on all 239 inputs it finishes, and costs ≤ 0.13 s per W6 miss (15.3 s over all 3,500)

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB2.

## Audit of `X150.recognize` (unchanged)

It loops s = 1 … n over the largest ID n. For every s dividing n with t = (n / s − 1) / 2 ≥ 1 and the units −1 … −s present, it rebuilds `AA5.adder_build(s, t, R)` and compares clause multisets.

* **Adder blow-up:** the units −1 … −s plus one positive literal on n = s (2t + 1) take O(s log s + log n) bytes, yet make (s, t) a candidate. The rebuild then has s + t (7s − 3) clauses, about 3.5 n.

  | s | t | input bytes | old rebuilt clauses | old CPU |
  |---|---|---|---|---|
  | 2 | 10 / 10^3 / 10^5 | 27 / 29 / 31 | 112 / 11,002 / 1,100,002 | 1.7 s at 10^5 |
  | 4 | 10^5 | 41 | 2,500,004 | 3.9 s |

  Work grows linearly in t, i.e. exponentially in the input bytes.
* **Sparse IDs:** one variable renumbered to 10^6 costs 10^6 loop steps (0.043 s), and 10^12 would cost 10^12.
* **The empty formula and an empty clause** raise `ValueError`.
* **The review's units family** (−1 … −s, +(2s + 1)) is milder here (979 rebuilt clauses at s = 64), because n = 2s + 1 must also factor as s′ (2t + 1).

## Guard (`experiments/claude_ab2_adder_recognizer_audit.py`, base `383ac983`)

`recognize_guarded` keeps X150's acceptance (rebuild and compare). It adds checks every member satisfies by AA5's construction:

* **Clauses:** exactly m = M(s, t) + |R| with M(s, t) = s + t (7s − 3) (per layer: XNOR 4, then for s > 1 the carry OR 3, s − 1 XORs of 4, s − 2 ANDs of 3) and 0 ≤ |R| ≤ 2^s.
* **IDs:** n = s (2t + 1) = 2st + s ≤ M/2 + M (st ≤ M/4 since 7s − 3 ≥ 4s), so n ≤ 1.5 m. Inputs with n > 1.5 m are rejected before the width loop, and the loop then has at most 1.5 m steps.
* **Support:** every variable 1 … n occurs.
* **Units and end set:** −1 … −s are present, and |R| (distinct width-s clauses over x_t) = m − M(s, t).

A rebuild happens only when all of these match, and then has exactly m clauses.

**Work:** one O(B) pass, ≤ 1.5 m width steps of O(1) arithmetic, and rebuilds of m clauses only for fully matching widths. That is O(B log B) literal operations in the input bytes B.

## Comparison (`run.jsonl` `eb839c87…`, `run.json` `0a442dad…`)

**241 / 241 correct.** That means the same verdict as X150 wherever it finishes, and rejection on the 2 inputs where it raises.

| inputs | n | old max rebuilt | new max rebuilt (/ input clauses) | old / new max loop |
|---|---|---|---|---|
| X150's members (shuffled) | 36 | 12,089 | 5,264 (≤ 1.0) | 1,548 / 12 |
| drop / flip / add / rename controls | 4 × 36 | 12,089 | 5,264 (≤ 1.0) | 1,548 / 1,548 |
| Y11 table encoding of the same chain | 36 | 1,916 | 0 | 584 / 584 |
| empty formula / empty clause | 2 | (raises) | 0 | — |
| review units s = 1 … 64 (old), 1,024 (new) | 6 | 979 | 0 | 129 / 0 |
| adder blow-up, s = 2, 4, t = 10 … 10^5 (old) … 10^12 (new) | 14 | **2,500,004** | **0** | 800,004 / 0 |
| sparse IDs 10^6 / 10^9 / 10^12 (old 10^6) | 3 | 0 | 0 | **10^6** / 0 |

* **Verdicts:**
  * one drop and one flip perturbation are accepted by both: each turns the chain into another member;
  * every other control is rejected by both.
* **Max CPU per input:** new 0.18 s, old 3.9 s.

## Cost on every miss: all 3,500 W6 sources (`w6_miss.jsonl` `89c6525f…`)

None of the 3,500 is a member of either family, and none is accepted by any recognizer. No errors.

| recognizer | total CPU | max CPU per source | sources with a rebuild | rebuilt clauses (total / max) |
|---|---|---|---|---|
| AA16 original | 59.3 s | 0.48 s | 2 | 18 / 13 |
| AB1 guarded table | **13.2 s** | **0.12 s** | 0 | 0 |
| X150 original | 59.9 s | 0.50 s | 2 | 18 / 13 |
| AB2 guarded adder | **15.3 s** | **0.13 s** | 0 | 0 |

* **What the guarded cost is:** almost entirely the one pass that collects variables and units. The size / ID checks reject before any width-specific work.
* **Both guards ahead of a fallback:** together they cost about 8 ms per W6 source on average, at most 0.25 s.

## Consequence

* **Both chain recognizers now have byte-bounded rejection** (AB1 table, AB2 adder) with unchanged acceptance, and are cheap enough to run ahead of a policy fallback on every input.
* **Together they are the guarded routes AB14 needs** (with AB3's blind recovery for renamed chains).

## Files

* Code: `experiments/claude_ab2_adder_recognizer_audit.py`
* Results: `experiments/results/ab2-adder-recognizer-audit/run.jsonl`, `run.json`, `w6_miss.jsonl`
