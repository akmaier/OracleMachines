# V56: twenty-fourth freeze, an ordered certified dispatch with a bounded Hall step

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V56.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v56-ordered-certified/manifest.json).
  It holds 2,439 inputs and the hashes of the route files, and was
  committed in `2fa4f753` before inspection.
* **Replay (about 6 h):** `python3 -m experiments.claude_v56_ordered_certified`.
* **Code:** [`experiments/claude_v56_ordered_certified.py`](../../experiments/claude_v56_ordered_certified.py).
* **Output:** [`run.json`](../../experiments/results/claude-v56-ordered-certified/run.json) and
  [`run.jsonl`](../../experiments/results/claude-v56-ordered-certified/run.jsonl).

## Dispatch

One 10 CPU s `trial()` budget covers five steps, tried in order:

1. counting with 64 seeds (V48 used 512);
2. GF(2) with XOR width up to 12;
3. **Hall, two-order**: V54's variable-disjoint shaping, then keep-hubs,
   with V55's fast `find`; V46's checker runs on the full source (V48 used
   V46's quadratic search);
4. literal counting with the RUP pre-pass;
5. CDCL with RUP proofs.

**Inputs** are V48's 2,333, plus V52's 26 and V54's 80. The machine's load
average was 6.4–7.9 at the start of the run.

## Results (0 wrong; every verdict certificate-checked)

| inputs | V56 | comparator |
|---|---|---|
| V42's 2,202 | **2,198** | V42 2,198, **the same set** (lost 0, gained 0); V48 1,618 |
| V48's new families (131) | **130** | V48 130 |
| V52 Hall panel (26) | **26** | V48 26 |
| V54 noisy UNSAT (40) | **40** | V48 not run |
| V54 SAT controls (40) | 27 | V48 not run |
| **total** | **2,421 / 2,439** | |

**Decisions by step:**

| step | decisions |
|---|---|
| CDCL, SAT | 1,465 |
| CDCL, UNSAT | 710 |
| positive counting | 79 |
| GF(2) | 65 |
| shaped Hall | 59 |
| literal counting | 43 |

The slowest decided input took 9.76 s.

**The V48 regression is gone.**
* F114 is decided in full: 1,489 of 1,489.
* Bounding the Hall step (V55's identical-output `find` behind V54's
  shaping) and lowering the counting seeds restored every one of the 580
  inputs V48 lost.
* Coverage of the families V48 added is unchanged.

## Undecided (18, all budget)

| inputs | count | cause |
|---|---|---|
| random 3-CNF, n = 200 / 250 (V42's four misses) and random 5-CNF, n = 50 | 5 | CDCL speed, as in V42 and V49 |
| V54 SAT controls: a = 400 at every noise rate, a = 200 at 2–4 noise clauses per row | 13 | CDCL speed on large satisfiable matching instances; Hall declines them in ≤ 0.03 s (see the correction below) |

**Correction, measured after a first draft blamed the Hall step.** I
re-ran the 13 SAT controls outside the dispatch:

* the two-order Hall step declines each of them in **0.01–0.03 s**;
* **V36's CDCL alone decides only 1 of the 13** (`sat_200_4_0`, in 5.8 s)
  within 10 s.

So these are large satisfiable matching instances that pure-Python CDCL
does not finish, the same speed limit as the random frontier. The Hall
step is not the cause. V34 found that local search (WalkSAT, probSAT)
solves SAT instances that the dispatch starved within milliseconds. V67
therefore adds a short local-search slice before CDCL, with the model
checked by `trial()`.

## Coverage notes

* **Unbalanced tilings (V52):** the Hall step certifies only m = 6; m = 8,
  10 and 12 fall through to CDCL. V56's Hall step lacks V46's 2-colouring,
  so the certificate is a RUP proof rather than a Hall certificate (V59 /
  V63).
* **V31 clique colourings:** decided by counting (19), literal counting
  (22) and CDCL. Hall certifies none, as V59 found.

## Verdict

V56 is adopted as the **dispatch of record**, replacing V42:

* it decides the same set as V42 on V42's 2,202 inputs;
* it decides the families added since (Tseitin to width 12, Hall
  structures, literal counting) with certificates.

Next is V67: V63's union Hall step with the colouring part and a work
bound, capacity Hall (V70), and a local-search slice for SAT.
