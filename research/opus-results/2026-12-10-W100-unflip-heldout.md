# W100: un-flip certification on held-out sources the cold union left open

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W100.

* **Code:** [`experiments/claude_w100_unflip_heldout.py`](../../experiments/claude_w100_unflip_heldout.py),
  using W98's cold worker.
* **Command:** `python3 -m experiments.claude_w100_unflip_heldout W24WORKDIR 4`
* **Output:** [`run.json`](../../experiments/results/w100-unflip-heldout/run.json)

## Inputs

W31, the V85 cold union, left **92 of W24's 380 held-out sources** open:

* 69 of them are UNSAT, and are used here;
* 23 are SAT or of unknown truth. They are skipped, because a capacity
  certificate cannot certify them.

## Method

W98's cold worker runs on each source, in a fresh process under
RLIMIT_CPU = 10 s:

1. orient;
2. find V74's capacity certificate on the oriented copy;
3. un-flip it;
4. verify it with the standalone verifier on the source's original bytes,
   from W24's prepared directory.

Each source gets two attempts: **W52's orientation first**, then
**pigeon-first first** (W84 / W99).

## Results

0 rejected; every certificate was checked on the original bytes.

| group | open UNSAT | certified (either order) |
|---|---|---|
| W10 | 51 | **27** |
| W14 | 12 | **8** |
| W23 | 6 | 0 |
| **all** | 69 | **35** |

* **The two orders, compared:**
  * W52 first: 34 of 69;
  * pigeon-first first: 19 of 69;
  * either: 35.
* **The cold union's coverage of W24's held-out sources** rises from
  288 / 380 (W31) to **323 / 380** with un-flipping.
* **W52 first is clearly better here.** That fits W84: W10's encodings put
  long clauses inside the hole encodings, so "longest disjoint clauses"
  is not the pigeon set. On the mixed-encoding family of W98 / W99 the
  opposite held.
  * Trying both orders, W52 first, then pigeon-first, is the robust
    choice. It costs one extra attempt only where W52 fails.
* **W23 stays open (0 / 6).** These are local-exclusion instances with no
  capacity structure after orientation.

## Reading

* Un-flipping turns W34's in-process orientation gains into **certified**
  results on held-out bytes.
* The cold protocol should include an "orient, capacity, un-flip" route,
  with both orientation orders, alongside W8b / V85 / CDCL.
