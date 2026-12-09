# W8: freeze the blind modular route

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W8.

* **Freeze:** commit `eb7c54a2`, made before any run.
  [`manifest.json`](../../experiments/results/w8-blind-modular/manifest.json)
  holds 830 input hashes and 15 route-file hashes.
* **Code:** [`experiments/claude_w8_blind_modular.py`](../../experiments/claude_w8_blind_modular.py).
* **Output:** [`run.json`](../../experiments/results/w8-blind-modular/run.json).
* **Replay:** `python3 -m experiments.claude_w8_blind_modular`. It asserts
  the route-file hashes and the input list against the manifest.

## Route

Everything runs in one 10 CPU s `trial()`. No modulus, generator label or
renaming map is supplied. Steps, in order:

1. ordering (V95);
2. eo_xor (V96);
3. ek_xor (V99), 1 s;
4. eo_modq for q = 3, 5, 7, 4 (V101 / V104), 1 s in total;
5. blind linear_modq (W4, using V110 and V118), 2 s;
6. eo_xor with the RUP pre-pass (V98), 1 s.

## Results: 0 wrong, 0 SAT certified

Columns: inputs, UNSAT inputs, decided, steps used, max CPU.

| set | n | UNSAT | decided | steps | max CPU |
|---|---|---|---|---|---|
| V95 ordering | 18 | 12 | 10 | ordering 10 | 10.07 s |
| V96 parity | 52 | 34 | **34** | eo_xor | 0.13 s |
| V98 parity held-out | 76 | 38 | **38** | eo_xor_rup 30, eo_xor 8 | 1.76 s |
| V99 even colouring | 36 | 24 | **24** | ek_xor | 0.59 s |
| V101 Count_3 | 36 | 22 | **22** | eo_modq | 2.04 s |
| V104 Count_q | 60 | 38 | 31 | eo_modq 27, eo_xor 4 | 4.51 s |
| V105 Tseitin mod 3 | 32 | 16 | **16** | linear_modq | 0.39 s |
| V109 encoded mod-q | 96 | 48 | **26** | eo_xor_rup 26 | 0.70 s |
| V110 random 3-LIN | 72 | 34 | **34** | linear_modq | 0.96 s |
| V111 non-linear control | 32 | 8 | 0 | — | 0.05 s |
| **held-out fresh + renamed** | 20 | 18 | **18** | eo_xor 6, ek_xor 4, eo_modq 4, linear_modq 4 | 0.14 s |
| V38 controls | 300 | 94 | 15 | eo_xor_rup 15 | 3.08 s |

## What the freeze misses, and why

* **V109, encoded mod-q (22 of 48 UNSAT missed).** This is an **omission in
  the frozen route**: V109's encoded-group recovery (`V109.make_route`)
  is not one of the steps.
  * The 26 it does decide are q = 3 Sinz and commander inputs and part of
    q = 5. All are reached by the eo_xor RUP pre-pass, a different proof.
  * The 22 misses are ladder and commander inputs with q = 5 and q = 3
    ladders. V109 standalone decides all 48.
* **V104, Count_q (7 missed).** These are complete_q5_11 and random
  q4_162, q5_201 and q7_141, plus renamed copies. All declined after
  1.4–4.5 s.
  * The eo_modq step shares 1 s across four moduli. Large q = 4, 5, 7
    instances need more, and V104 standalone decides them.
  * This is a **budget split**, not a missing proof.
* **V95, ordering at n = 60 (2 missed).** V95 measured 9.03 s for this
  input. Here the deadline cuts it off. This is near-limit, not a
  regression.
* **V111, non-linear (8 UNSAT).** Declined as intended.
* **Held-out:** 18 of 18 UNSAT, including renamed copies.
* **Controls:** 15 decided, all by the RUP pre-pass, at most 3.08 s.

## Consequence for W6

This freeze is the blind route W6 requires, and it is unchanged. Its two
gaps are measured and documented above. A **refreeze (W8b)** would add V109's
encoded-group step and give eo_modq a 2 s slice with per-modulus sharing.
It must be a separate freeze. Editing this one would break the manifest's
route hashes.
