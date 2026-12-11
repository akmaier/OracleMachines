# X55: generator-free shape construct on untouched W6 / W24 sources

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X55 (test on untouched original inputs, after X48 / X51 / X58).

## Design

* **Sources.** Every source of W6 (3,500) and W24 (380), SAT and UNSAT, read unchanged from the prepared directories.
* **Step.** `X48.construct` alone (structure → hole-shape equality → one CDCL proof of hole 0 → signed refs), in a fresh process with RLIMIT_CPU = 60 s. Each certificate is checked by `verify_certificate_v4.py` on the source bytes.
* **Command:** `python3 -m experiments.claude_x55_shape_untouched run W6DIR W24DIR`

## Result

| | W6 | W24 |
|---|---|---|
| sources (SAT) | 3,500 (1,949) | 380 (226) |
| **verified** | **122** | **79** |
| on SAT sources | **0** | **0** |
| rejected certificates | 0 | 0 |
| declined: structure / shape / hole_sat | 3,250 / 122 / 2 | 298 / 2 / 0 |
| 60 s timeouts | 4 | 1 |
| family-bound construct (X47 / X51) | 84 | 80 |
| **verified here, not by family construct** | **38** | 0 |
| family construct certified, not here | 0 | 1 (bubble 4_48 original: timeout) |
| **certified by nothing before** | **9** (vs X47 and X1 paired) | 11 (vs W106; the same 11 as X51) |
| CPU (build + verify): median / max / ≤ 10 s | 0.45 s / 47.2 s / 107 of 122 | 0.88 s / 54.2 s / 70 of 79 |

* **Safety holds on 3,880 untouched sources.** All 2,175 SAT sources are declined, and there are 0 rejected certificates.
  * The two `hole_sat` declines are W6's `r2_codex_single_clause` sources. They are shape-equal, but the hole problem is satisfiable, so no certificate is possible.
* **Coverage beyond the family-bound construct (W6: +38).**
  * The shape route does not need a known generator. It also certifies plain pairwise PHP (`php_3` … `php_21`, `control_php_*`, `php_pairwise_signed`), unencoded weak PHP (`wphp_k_n`) and `wphp_subset_*`.
  * It also certifies large encoded instances whose family construct exceeded X47's 5 s slice.
* **9 W6 sources were certified by nothing before** (both X47 arms):
  * wphp_2_12 (0.7 s), wphp_2_16 (2.2 s), wphp_adder_2_64 (4.1 s) and wphp_3_8 (7.6 s) fit 10 s;
  * wphp_adder_3_64 (16.7 s), wphp_adder_4_32 (18.8 s), wphp_commander_4_64 (29.1 s), wphp_4_5 (30.3 s) and wphp_order_4_64 (47.2 s) do not.
* **W24.** It reproduces X51's 80 certificates except bubble 4_48 (a 60 s timeout; X51 took 7.2 s with the explicit construction). All 11 W106-open sources are certified.
* **Shape declines are non-PHP sources that pass the coarse structure test** (`clean`, `g*`, `f2*`, `a120_*`, `noisy_*`). They are declined in about the same time as X47's pre-filter, but only after building W84's pigeon family.

## Consequence

* The shape route is a **safe, generator-free complement** to X47's family construct.
* In a one-clock policy (after X47's pre-filter, with the remaining clock), it would add at least the 4 never-certified W6 sources that fit 10 s, plus whichever of the other 5 fit the remaining budget.
* X54 (shorter single-hole proofs) targets the 15 + 9 certificates above 10 s.

## Files

* Code: `experiments/claude_x55_shape_untouched.py`
* Results: `experiments/results/x55-shape-untouched/run.jsonl`, `run.json`
