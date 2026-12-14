# AB1: AA16's table-chain recognizer with rejection bounded by the input bytes: four checks before any rebuild make every failed recognition O(bytes · log bytes); the guarded recognizer agrees with AA16 on all 363 inputs where AA16 finishes, never rebuilds more clauses than the input has, and rejects the review's units family with no rebuild up to s = 4,096

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB1.

## The problem (December 14 review)

`AA16.recognize` loops over widths s = 1 … n, where n is the largest ID. For each candidate (s, t) with the start units present, it rebuilds `Y11.build(s, t, R)` and compares clause multisets. Three unbounded paths:

* **The review's family:** the s negative units −1 … −s plus +(2s + 1) (s + 1 clauses, O(s log s) bytes). It makes (s, 1) a candidate, and the rebuild generates s + 2s·2^s clauses: 98,365 across candidates at s = 12, against 13 input clauses.
* **Sparse IDs:** one ID of 10^12 (13 bytes) makes the width loop run 10^12 times.
* **The empty formula and an empty clause** raise `ValueError` (max over nothing).

## The guard (`experiments/claude_ab1_guarded_recognizer.py`, base `3b2b9f85`; AA16 unchanged)

`recognize_guarded` keeps AA16's acceptance condition: rebuild `Y11.build(s, t, R)` and compare the clause multiset, keys as in AA16 (literals sorted, duplicates kept). Before any rebuild it checks conditions that every member satisfies by construction.

A member `Y11.build(s, t, R)` (s, t ≥ 1, R ⊆ {0, …, 2^s − 1}) has:

1. **Clause count:** exactly m = M(s, t) + |R| clauses, with M(s, t) = s + t·s·2^(s+1) (s units, then 2^s · 2 · s clauses per layer) and 0 ≤ |R| ≤ 2^s;
2. **Support:** every variable 1 … n, with n = (t + 1)s + t, so the distinct-variable count is n;
3. **Units:** the units −1 … −s;
4. **End set:** |R| equal to the number of distinct width-s clauses over x_t's variables.

**Procedure:**

* Reject the empty formula or any empty clause.
* One pass over the input collects the variable set, the largest ID n and the units.
* Then for s = 1, 2, …:
  * stop as soon as s·2^(s+1) > m, since M(s, 1) − s > m and M grows in s and t, so no wider member has m clauses;
  * skip s unless (n − s) is divisible by (s + 1) with t = (n − s)/(s + 1) ≥ 1, and M(s, t) ≤ m ≤ M(s, t) + 2^s;
  * skip unless the support and units hold and |R| = m − M(s, t);
  * only then rebuild, which generates exactly m clauses by check 1, and compare.

**Bound in input bytes B** (m ≤ B clauses, every ID at most B digits):

* the pass is O(B);
* the loop runs at most log₂ m + 1 widths;
* each iteration does O(1) arithmetic on integers of O(B) bits (t, M and 2^s, with s ≤ log m);
* the support / unit / end-set checks are O(B);
* at most one rebuild of m clauses per width, of width ≤ s + 2 ≤ log m + 2.

**Total:** O(B log B) literal operations for acceptance and rejection alike, independent of the numeric size of IDs beyond their length. A rebuild happens only for widths whose count, support, units and end set all already match.

## Comparison (`run.jsonl` `b6a2adbe…`, `run.json` `abe8c375…`)

Old = `AA16.recognize` with its rebuilds and width-loop iterations counted; new = `recognize_guarded`. 365 inputs, all handled correctly.

**Correct means:** the same verdict as AA16 wherever AA16 finishes (363 inputs). On the 2 edge inputs where AA16 raises, the expected rejection.

| inputs | n | old max rebuilt clauses | new max rebuilt clauses | new rebuilt / input clauses | old / new max loop |
|---|---|---|---|---|---|
| AA16's members (shuffled) | 51 | 3,688 | 3,221 | ≤ 1.0 | 65 / 5 |
| drop / flip / add / rename controls | 4 × 51 | 3,688 | 3,221 | ≤ 1.0 | 65 / 8 |
| AA5 adder encoding | 51 | 736 | 15 | ≤ 1.0 | 105 / 6 |
| literals permuted / clause duplicated / literal duplicated | 3 × 11 | 3,688 | 3,221 / 0 / 3,221 | ≤ 1.0 | 65 / 8 |
| empty formula, empty clause, member + empty clause | 3 | (raises / raises / 6) | 0 | 0 | — |
| review units, s = 1 … 12 (old) and 16 … 4,096 (new only) | 17 | **98,365** (s = 12) | **0** | 0 | 25 / 9 |
| sparse IDs 10^6 / 10^9 / 10^12 (old only 10^6) | 6 | 0 | 0 | 0 | **10^6** / 3 |

* **Verdicts are identical** to AA16 on all members and controls.
  * **Accepted by both:** 51 members and 11 literal-permuted members; also 3 drop, 3 flip and 1 add perturbations and 9 adder encodings that are themselves members (a dropped end clause gives another R; at s = 1 the adder and table encodings coincide).
  * **Rejected by both:** every other control, and all duplicate clauses and duplicate literals.
* **Review units:**
  * **Old:** rebuilds 5, 27, 64, 149, 495, 799, 1,975, 4,864, 9,845, 20,531, 50,025, 98,365 clauses for s = 1 … 12, the same as the review's 98,365 at s = 12.
  * **New:** rebuilds nothing, rejecting after at most 9 width steps; at s = 4,096 (31,680 bytes) in 1.3 ms.
* **Sparse IDs:**
  * **Old:** 10^6 loop iterations (0.077 s) at 10^6, and not run above.
  * **New:** 2–3 steps and ≤ 0.03 ms at every size.
* **Max CPU per input:** new 0.019 s, old 0.50 s.

## Consequence

* **AA16's domain is unchanged:** acceptance is still "rebuild and compare".
* **Rejection on arbitrary CNFs is now polynomial in the input bytes:** O(B log B), with a rebuild only after the count, support, unit and end-set checks match. The review's counterexample family, sparse IDs and empty inputs are rejected without a rebuild.
* **This is the guarded recognizer AB14 needs from AB1.** AB2 (the same audit for X150's adder recognizer) uses the same count / support guard pattern.

## Files

* Code: `experiments/claude_ab1_guarded_recognizer.py`
* Results: `experiments/results/ab1-guarded-recognizer/run.jsonl`, `run.json`
