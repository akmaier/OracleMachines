# AI4 (family substituted; no miss): The row's clique-colouring family is not untouched (V41, V46, V53, V56, V59 and V63 use it), so the frozen protocol uses two-colour van der Waerden formulas instead, which no file mentioned. The frozen union v7k23 decides all 12 blinded sources within 10 s, every one replayed by v11, none wrong. Each SAT instance (n = W − 1) takes probsat or cdcl_first 0.43–0.54 s, and each UNSAT instance (n = W) takes w8 or v67 0.76–4.27 s, up to W(4, 5) = 55

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI4.

## Protocol (frozen in `experiments/claude_ai4_van_der_waerden.py` at `05e3acad0`, before any union run)

**Why the family changed.** The row named clique-colouring formulas, but six earlier experiments use them (V41, V46, V53, V56, V59, V63). They are replaced by two-colour van der Waerden formulas, which do not appear in `experiments/`, `research/` or `verifier/`.

**Formulas vdW(a, b; n).** Colour 1 … n with two colours (x_i true = colour 1):
* for every a-term arithmetic progression: (¬x_{i₁} ∨ … ∨ ¬x_{i_a});
* for every b-term arithmetic progression: (x_{j₁} ∨ … ∨ x_{j_b}).

**Truth** by the known numbers: SAT iff n < W(a, b).

| (a, b) | W(a, b) |
|---|---|
| (3, 3) | 9 |
| (3, 4) | 18 |
| (3, 5) | 22 |
| (3, 6) | 32 |
| (4, 4) | 35 |
| (4, 5) | 55 |

**Instances.** For each (a, b): n = W − 1 (SAT) and n = W (UNSAT), 12 sources in all.

**Blinding.** As AC17. AG6's uniqueness check passed. The manifest (`03d019aa…`) was committed before evaluation.

**Arm.** v7k23 with one 10 s CPU clock and v11 replay. Load ≈ 5.

**Results files:** `eval.jsonl` `5ae3f9f5…`, `eval.json` `9a89f47d…`.

## Result

| (a, b) | n | truth | clauses | v7k23 | route | CPU | replay |
|---|---|---|---|---|---|---|---|
| (3, 3) | 8 | SAT | 24 | certified | cdcl_first | 0.43 s | model ok |
| (3, 3) | 9 | UNSAT | 32 | certified | w8 | 0.76 s | cert ok |
| (3, 4) | 17 | SAT | 104 | certified | probsat | 0.46 s | model ok |
| (3, 4) | 18 | UNSAT | 117 | certified | v67 | 0.95 s | cert ok |
| (3, 5) | 21 | SAT | 145 | certified | probsat | 0.47 s | model ok |
| (3, 5) | 22 | UNSAT | 160 | certified | v67 | 0.97 s | cert ok |
| (3, 6) | 31 | SAT | 306 | certified | probsat | 0.50 s | model ok |
| (3, 6) | 32 | UNSAT | 327 | certified | v67 | 1.16 s | cert ok |
| (4, 4) | 34 | SAT | 352 | certified | probsat | 0.46 s | model ok |
| (4, 4) | 35 | UNSAT | 374 | certified | v67 | 1.04 s | cert ok |
| (4, 5) | 54 | SAT | 797 | certified | probsat | 0.54 s | model ok |
| (4, 5) | 55 | UNSAT | 828 | certified | v67 | 4.27 s | cert ok |

**Decided:** 12 / 12, with 0 wrong. **First miss:** none for SAT or UNSAT.

## Reading

* **The known vdW instances up to W(4, 5) = 55 are small** (≤ 828 clauses), and the generic routes decide them.
* **UNSAT cost rises from 1 s to 4.3 s at W(4, 5).** The next known numbers (W(3, 7) = 46, W(4, 6) = 73, W(5, 5) = 178) would locate the first miss. Those were not in the frozen protocol and would need their own.
* **No structural route fires,** as with AC17, AF4 and AH4.

## Files

* Generator, protocol and evaluation: `experiments/claude_ai4_van_der_waerden.py`
* Results: `experiments/results/ai4-van-der-waerden/manifest.json`, `eval.jsonl`, `eval.json`
