# W6: cold certified union after the soundness fixes

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W6.
Base commit: `9dfcd341`.

* **Code:** [`experiments/claude_w6_cold_union.py`](../../experiments/claude_w6_cold_union.py)
  and [`verifier/verify_model.py`](../../verifier/verify_model.py), the new
  standalone SAT-witness checker (standard library only).
* **Output:** [`run.jsonl`](../../experiments/results/w6-cold-union/run.jsonl)
  and [`summary.json`](../../experiments/results/w6-cold-union/summary.json).
* **Replay:**
  ```
  python3 -m experiments.claude_w6_cold_union prepare WORKDIR
  python3 -m experiments.claude_w6_cold_union run WORKDIR 8
  python3 -m experiments.claude_w6_cold_union summarize
  ```
  The certificates take 604 MB and are not committed; they are regenerated
  by the run.

## Protocol

### Rows

There is one row per normalized source. It lists all its presentations as
aliases, each with its frozen-run result, every attempt made, and the limit.

### Attempts

Each attempt is a fresh process under `RLIMIT_CPU` = 10 s. The limit
covers imports, routing, certificate or model emission, and checking. The
routes are tried in this order, stopping at the first certified attempt:

1. **W8:** the frozen blind modular route (W1-corrected checkers, W4's
   blind modulus);
2. **V67:** the frozen dispatch;
3. **CDCL:** V89 alone (W2).

### End-to-end checking

The first alias's DIMACS bytes are written to disk as given.

* **UNSAT:** the deciding step's certificate is re-derived on that
  presentation. Alternatively the CDCL run's own RUP trace is written out.
  `verifier/verify_certificate.py` then checks it from the files.
* **SAT:** the model is checked against every original clause by
  `verifier/verify_model.py`.
* An answer that disagrees with the recorded truth counts as **wrong**.

## Results

* **3,500 sources** (3,853 presentations from V67's and W8's inputs):
  **3,416 certified end to end, 84 open, 0 wrong, 0 rejected
  certificates.**
  * SAT: 1,921 certified, 28 open.
  * UNSAT: 1,495 certified, 56 open.
* **Certified by:** V67 2,910, W8 397, CDCL alone 109.
* **Certified CPU per source:** median 1.05 s, max 10.0 s. Total CPU over
  all attempts: 7,796 s.

### Certificates by kind

| kind | V67 | W8 | CDCL |
|---|---|---|---|
| model (SAT) | 1,832 | — | 89 |
| rup | 626 | 13 (ordering) | 20 |
| capacity_hall | 193 | | |
| hall | 98 | | |
| xor | 65 | | |
| counting | 55 | | |
| lit_counting | 41 | | |
| eo_xor | | 237 | |
| eo_modq | | 65 | |
| linear_modq | | 54 | |
| ek_xor | | 28 | |

### Overlap with yesterday's panel (F114)

| | sources |
|---|---|
| F114 sources in the union | 1,480 |
| **certified** | **1,480** |
| decided in the Dec 8 replay | 1,372 |
| **newly certified** (not decided on Dec 8) | **108** |
| decided on Dec 8, now open | 0 |

W2 showed that the 108 come from the general solver. They are certified
here, but they are not structural gains.

### Strict gains on new families, outside F114

1,936 of 2,020 sources are certified. That includes every certificate kind
introduced since Dec 9, all at 100 %:

* parity (V96 52 / 52, V98 63 / 66);
* even colouring (V99 36 / 36);
* Count_q (V101 32 / 36, V104 58 / 60);
* Tseitin mod q (V105 32 / 32);
* encoded mod-q (V109 96 / 96);
* random 3-LIN (V110 72 / 72);
* ordering (V95 14 / 17);
* held-out 17 / 17.

### Open: 84 sources, the finite unresolved panel

| source | open |
|---|---|
| V72 weak PHP UNSAT | 24 |
| V62 UNSAT | 17 |
| V54 SAT | 12 |
| V72 SAT | 7 |
| V61 UNSAT | 5 |
| V101 SAT | 4 |
| V98 SAT | 3 |
| "new" random | 4 |
| V95 ordering n = 60 | 2 |
| V104 | 2 |
| V43, V45, V70 | 1 each |

### Seven regressions against the frozen in-process runs

These sources were decided in V67's or W8's frozen run but are open here.
The extra end-to-end cost moves them over 10 s:

* **certificate emission:** `php_sequential_12`, `wphp_subset_4_4`,
  `wphp_order_3_16`, `wphp_adder_2_32`;
* **standalone verification:** `wphp_sinz_3_32`, `wphp_adder_4_16`;
* **cold route:** `a240_k3_n0_1_0`.

There are 12 V67 timeouts at the emit and verify stages in all.

* 6 are the weak-PHP and pigeonhole sources listed above.
* 4 are `g10_*` verify timeouts.
* 2 are V109's `q3_ladder_noise1_31` and its renamed copy, at emit.

The last 6 were then certified by CDCL alone. For the 6 that stay open,
CDCL alone also timed out.

## Scope

This union is a statement about these 3,500 finite sources under a 10 s
cold limit. It says nothing about arbitrary CNFs. The 84 open sources are
the unresolved finite panel.
