# X96: canonical order + batch recovery + binary lemmas certify renamed, shuffled adders up to the ordering's clock limit

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X96 (test on untouched inputs, after X87 / X90 / X92 / X98).

## Inputs and arms (`experiments/claude_x96_canon_binary.py`; all components frozen)

* **Sources.** W94's 24 adder sources and W6's 12 UNSAT `wphp_adder` sources.
* **Transforms.** X75's transform (variable permutation, sign flips, clause shuffle) with seeds 96096–96100. That gives 180 untouched inputs, plus the 36 untransformed sources.
* **Arms.** All run cold, RLIMIT_CPU = 10 s, 2 jobs, load about 5, in rotating order:

| arm | pipeline |
|---|---|
| `plain` | X90's construct as frozen (source order) |
| `canon` | X87's order patched into X60's `holes_of`, then X90 |
| `canon98` | as canon, with X98's batch recovery in place of W116's `recover` |

* **Why `canon98` exists.** It was added after a smoke check in which transformed adder_k2_16 and adder_k3_16 declined with W116's `no home` under both canon and plain.
* **Run.**
  * **Command:** `python3 -m experiments.claude_x96_canon_binary W6DIR W94DIR WORKDIR`
  * **Base:** `03419fdf`.
  * **Cost:** about 25 min.
  * **Results files:**
    * `run.jsonl` sha256 `308cccb0…e5be644`;
    * `run.json` sha256 `bdacdf16…0e3b5`.

## Result: 0 wrong, 0 rejected

| | canon98 | canon | plain |
|---|---|---|---|
| transformed (180) | **115** | 87 | 34 |
| — declined `no home` | 0 | 32 | 124 |
| — timeout | 65 | 61 | 22 |
| untransformed (36) | 28 | 28 | **35** |

* **Under full renamings, canon98 certifies 115 / 180, against plain's 34.**
  * Every canon98 certificate has **1 class**.
  * Lines and CPU on transformed inputs are within about 10 % of the same arm on the untransformed bytes. For example adder_k3_16 has 3,026 vs 3,148 lines and takes 2.0 vs 1.8 s.
  * So canonical order plus batch recovery make X90's result independent of names, signs and clause order.
* **Plain declines 124 transformed inputs with `no home`, and canon still 32.**
  * Shuffled adders hit W116's numbering-dependent leftover placement far more often than X92's totalizers.
  * X98's batch placement removes all 156 of these declines (0 in canon98).
* **canon98 certifies on all 5 seeds (×2 presentations for W94):**
  * adder_k2 at n ≤ 32;
  * adder_k3 at n ≤ 16;
  * w68_adder at n ≤ 32;
  * wphp_adder_2 at n ≤ 32;
  * wphp_adder_3 / 4 at n ≤ 16.
* **Timeouts start where the ordering's cost meets the clock.**
  * Ordering takes 4.7 s at adder_k2_32 and 6.8–7.2 s at k = 3, n = 32 or w68_adder_64 (untransformed).
  * The 65 canon98 timeouts are at n = 64 (all families) and at k = 3, 4 with n = 32.
  * Their last reported step was construct (19), order (6), or none (48, killed during ordering).
* **The cost on untransformed inputs:** canon98 loses 7 sources against plain (n = 64 and wphp_adder_4_32), all to the ordering time.

## Consequence

* **Bound:** for adders, the full pipeline (X87 order, X98 recovery, X90 lemmas) is invariant under renamings and shuffles. It certifies every transform up to n = 32 at k = 2 and n = 16 at k = 3, 4 within one clock, with one shape class and lines equal to the untransformed proof.
* **The remaining limit is X87's first-hole search** (2.6 s per hole at n = 32 for symmetric trees, X87). For a policy, the order should run only when source-order classes split (classes > 1 after X60), so untransformed inputs keep plain's cost.
* **X98's batch recovery should replace W116's `recover` in every tree route.** It removes all `no home` declines here (156) and in X92, with no change to any proof that W116 already produced.

## Files

* Code: `experiments/claude_x96_canon_binary.py`
* Results: `experiments/results/x96-canon-binary/run.jsonl`, `run.json`
