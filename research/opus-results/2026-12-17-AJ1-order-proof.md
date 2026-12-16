# AJ1 (proved and applied): The order-encoded hole (W6's wphp_order family) has a structured capacity proof against v4's sequential counter of exactly P·(k + 1) + 1 RUP lines, for every P > k ≥ 1, with no search. It was checked on 459 holes (k = 1–6, P ≤ 400): all valid, line count exact. Whole order-encoded wphp sources up to k = 5, n = 64 (471,873 clauses) are accepted by v4 in ≤ 3.5 s. With AJ6's register recovery, W6's wphp_order_4_64 (02870, a frozen-run timeout, and a 38 s certificate in AH7) is certified within one 10 s clock in 5.31 s, and wphp_order_3_64 in 3.30 s

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md task AJ1.

## Statement and proof (`experiments/claude_aj1_order_proof.py`)

**Order hole** over x₀ … x_{P−1} with capacity k. Registers s(i, j) for j = 1 … k + 1, as W6's generator writes them (checked against 02862's clauses):
* **row 0:** (¬x₀ ∨ s(0, 1)), (¬s(0, 1) ∨ x₀), and units (¬s(0, j)) for j ≥ 2;
* **row i ≥ 1, forward:** (¬s(i−1, j) ∨ s(i, j)) and (¬x_i ∨ ¬s(i−1, j−1) ∨ s(i, j)); for j = 1, (¬x_i ∨ s(i, 1));
* **row i ≥ 1, backward:** (¬s(i, j) ∨ x_i ∨ s(i−1, j)) and (¬s(i, j) ∨ s(i−1, j) ∨ s(i−1, j−1));
* **the bound:** the unit (¬s(P−1, k+1)).

**Proof** against v4's `at_least(lits, k+1)`:
* for every i and j = 1 … k + 1, the lemma L(i, j) = (¬t[i][j−1] ∨ s(i, j));
* then the empty clause.

**Each line is RUP.** L(i, j) uses only the forward clauses, exactly as in AI1. The empty clause follows from the counter's unit t[P−1][k] and L(P−1, k+1), which give s(P−1, k+1) against the unit (¬s(P−1, k+1)).

**Line count:** P·(k + 1) + 1. ∎

## Checks

**Holes.** k = 1–6 and P from k + 1 to 60, then stride 17 to 400, each checked with `check_rup`.

| | result |
|---|---|
| valid | **459 / 459** |
| line count exact | **459 / 459** |
| largest proof | 2,689 lines |

**Whole sources.** Order-encoded wphp(k, n), certified with one proof plus signed references, verified by v4.

| k | n = 64 clauses | v4 |
|---|---|---|
| 2 | 90,561 | accepted, 0.57 s |
| 3 | 184,897 | accepted, 1.33 s |
| 4 | 312,001 | accepted, 2.25 s |
| 5 | 471,873 | accepted, 3.47 s |

All 12 (k = 2–5 × n = 8, 32, 64) were accepted.

**W6 sources.** AJ6's register recovery plus this proof, run in one 10 s CPU clock with v4 in the same process.

| W6 id | source | k | holes (proofs / refs) | proof lines | build | v4 | total |
|---|---|---|---|---|---|---|---|
| 02870 | wphp_order_4_64 (frozen-run timeout) | 4 | 64 (1 / 63) | 1,286 | 3.06 s | 2.25 s | **5.31 s** |
| 02862 | wphp_order_3_64 | 3 | 64 (1 / 63) | 773 | 2.07 s | 1.23 s | **3.30 s** |
| 02868 | wphp_order_4_32 | 4 | 32 (1 / 31) | 646 | 0.99 s | 0.54 s | 1.52 s |
| 02860 | wphp_order_3_32 | 3 | 32 (1 / 31) | 389 | 0.81 s | 0.28 s | 1.10 s |

**Results files:** `run.jsonl` `ce6032d5…`, `run.json` `73e8d7f5…`.

## Reading

* **Two of the encoded-hole families in W6's remainder (Sinz, AJ6; order, here) now have a uniform, linear-size certificate** that is built and checked well within the clock.
* **AJ6's recovery works unchanged for the order encoding.** Its extra backward clauses are ignored, and the k + 1 register columns are recovered. The register count fixes v4's capacity c = k.
* **Remaining encoded families:** adder (02894 / 02902) and commander-4 / bubble-4. They need their own structured proofs, as AE1 / AF1 did for totalizer and commander.

## Files

* Code: `experiments/claude_aj1_order_proof.py`
* Results: `experiments/results/aj1-order-proof/run.jsonl`, `run.json`
