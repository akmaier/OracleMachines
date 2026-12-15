# X235: the carry-select recognition gap is a probe-seed coincidence, not a structural limit. Retrying X198's local probing with two other seeds recognizes all 168 / 168 of X229's grid configurations (X198: 158) and both of X239's declined carry-select sources, including the v7j-only csel_13_sat_0 (model verified). On W6 the retries cost ≤ 0.12 s on the 4 sources they touch

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X235.

## Diagnosis

On carry-select, s = 12, t = 72, SAT, plain:

* **End candidate:** there is exactly one, the R clauses.
* **Fixed seed fails:** X198.recover_local with its fixed probe seed `x184:probe` declines in 0.6 s.
* **Other seeds succeed:** the seeds `a` / `b` / `c` recover (12, 72) in 1.6 s, and 192 / 96 probes with the fixed seed recover it in 2.2 s.

The probes are random partial assignments of a layer's inputs. With an unlucky draw, two input bits fit the same output pattern. match_bits needs a unique input per output bit, so the layer gets no option and the search backs out. Nothing in carry-select's structure is unrecognizable: plain s = 14 is recognized with the fixed seed.

## Fix (`experiments/claude_x235_csel_recognition.py`, base `f3fc3e62`)

**recover_x235(cnf):**
1. Run recover_x198.
2. If it declines and an end candidate exists, run recover_local on the first 2 candidates with the probe seeds `x235:1`, then `x235:2`.

X198 / X190 / X184 are unchanged.

**A wrong recognition cannot certify anything:** the route's v11 adder_chain / RUP certificates and its models are all checked.

## Result

**Results files:** `run.jsonl` `72c95485…`, `w6.jsonl` `b69a5e58…`, `run.json` `7080c443…`.

| set | X198 | recover_x235 |
|---|---|---|
| X229 grid (168) | 158 | **168** |
| X229 grid, correct (s, t) | all | all (0 wrong parameters) |
| X239 adder sources (24) | 22 | **24** |

* **Newly recognized:**
  * the 10 grid configurations: carry-select s = 12 plain at t = 72 / 120 / 200 (SAT and UNSAT), s = 12 / 14 renamed SAT, s = 14 plain at t = 200;
  * X239's csel_10_unsat_0 (UNSAT) and csel_13_sat_0 (SAT).
* **SAT witnesses:** for the 7 newly recognized SAT inputs, the model from AA5.direct's reachable sets, extended by X162's propagation, is accepted by verify_model (7 / 7, 0 rejected). This includes **csel_13_sat_0, X239's only v7j-only source**.
* **CPU of the new recognitions,** including X198's failed first pass:

  | case | CPU |
  |---|---|
  | X239's two | 5.1 / 7.4 s |
  | grid at t = 72 | 8.3–9.3 s |
  | grid at t = 120 / 200 | 10.9–30.2 s |

  So within the 10 s clock, the retry adds the t ≤ 96 chains. Larger t needs a faster probe stage, not more seeds.
* **W6:** 4 of 3,500 sources have unit clauses and an end candidate.
  * None is recognized by either recognizer.
  * The retries add at most 0.12 s per source, 0.30 s in total.
  * No other W6 source reaches the retry, because recover_x198 returns None without a candidate.

## Reading

* **X229 / X239's "carry-select at s ≥ 12 declined" is fixed.** The decline was an unlucky draw in a seeded probe, and it would have recurred at random sizes and renamings.
* **Recognition is now complete on every adder chain tested.** What remains is its CPU at large t.
* **Integration (new row X240):** v7k19 = v7k18 with recover_x235 in the adder step. Measure it on the adder sets and X239's panel residual. A tenth frozen panel follows, since X239's survival failure was exactly this source.

## Files

* Code: `experiments/claude_x235_csel_recognition.py`
* Results: `experiments/results/x235-csel-recognition/run.jsonl`, `w6.jsonl`, `run.json`
