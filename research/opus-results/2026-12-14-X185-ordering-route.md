# X185: putting V95's ordering-principle route in front of v7k6 (v7k6o) certifies W6's four uncertified ordering sources and fresh orderings up to n = 60 (+13 −0 on 49 paired sources, 0 wrong); detection fires on exactly W6's 15 ordering sources (≤ 0.19 s); the route reaches the clock at n ≈ 60–70

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X185.

## Setup (`experiments/claude_x185_ordering_route.py`, base `83655b35`)

**The route already existed (V95):**

* **detection:** sign-agnostic. It looks for n variable-disjoint "predecessor" clauses of width n − 1 covering all variables, plus every literal's antisymmetry partner.
* **proof:** the O(n²)-line RUP refutation, lemmas B_m(i) for m = n … 2.
* **direct timing** on W6's `ordering_40` / `_60`: detection ≤ 0.02 s; 781 / 1,771 lines; V18 accepts in 1.4 / 7.8 s.

The policy never reached the route: AB8 places these sources in AA11's pigeon cell, and the pigeon routes consume the clock.

**v7k6o:** detection runs first. If it fires, the proof is written as an oracle-cert-1 `rup` certificate and verified by verifier v6 (v4's acceptance). Otherwise, or on a failed check, v7k6 (X153) runs unchanged on the remaining clock.

**Inputs:**

* **fresh orderings** (V43's generator), n = 20, 30, 40, 50, 60, 70, 80, each in four forms:
  * plain;
  * signed-renamed (V88, `x185:<n>`);
  * one predecessor clause dropped (SAT: element 0 may be minimal);
  * one transitivity clause dropped (truth not assumed; the run shows it stays UNSAT);
* **W6's ordering family** (`ordering_*`, `_renamed_*`, `_drop_pred_*`), and every W6 source on which detection fires.

All 3,500 W6 sources were scanned for detection, with its CPU recorded.

**Run:** paired with v7k6, 10 s per arm, 3 jobs. Every certificate / model was rechecked by the standalone verifiers (`verify_certificate_v7.py` → v6 for rup; `verify_model`).

**Results files:** `run.jsonl` (`8192477e…`), `run.json` (`36b37a84…`).

## Result: 49 paired sources, v7k6o 34 vs v7k6 21 (+13 −0), 0 wrong, 0 artifact failures

**Detection on all of W6:**

* it fires on **15 sources, all of them the ordering family**: `ordering_6 / 9 / 10 / 12 / 15 / 20 / 30 / 40 / 60` and `ordering_renamed_10 / 15 / 20 / 30 / 40 / 60`;
* no other W6 source triggers it;
* CPU ≤ 0.193 s per source, 21.0 s over all 3,500.

| inputs | v7k6o | v7k6 | v7k6o route CPU |
|---|---|---|---|
| fresh plain / renamed / drop-trans, n = 20, 30 | 6 / 6 (ordering) | 6 / 6 (w8, 0.7–1.8 s) | 0.51–0.92 s |
| fresh plain / renamed / drop-trans, n = 40, 50, 60 | **9 / 9** (ordering) | **0 / 9** | 2.0–2.1 / 4.3–4.7 / 8.7–9.1 s |
| fresh plain / renamed / drop-trans, n = 70, 80 | 0 / 6 | 0 / 6 | over the clock |
| fresh drop-pred (SAT), n = 20 … 80 | 1 / 7 (cdcl, n = 20) | 1 / 7 | detection does not fire (correctly) |
| W6 ordering, n ≤ 30 (11 UNSAT) | 11 / 11 (ordering, 0.40–0.89 s) | 11 / 11 (w8) | |
| **W6 ordering_40 / _renamed_40 / _60 / _renamed_60** | **4 / 4** (2.08 / 2.16 / 9.05 / 9.53 s) | **0 / 4** | |
| W6 drop_pred (SAT) | 3 / 6 (v67 / cdcl, small n) | 3 / 6 | |

**Gains (13):** fresh n = 40 / 50 / 60 (plain, renamed, drop-trans) and W6 02995 / 02996 / 02998 / 02999. These are exactly the four UNSAT ordering sources AB8 listed in the one-clock complement.

**No loss:** where detection does not fire, v7k6o is v7k6 after ≤ 0.19 s of detection. Where it fires, the route certifies.

**Limits:**

* **clock edge:** the ordering_60 family certifies at 8.7–9.5 s (W6 `ordering_renamed_60` at 9.53 s), so n = 60 sits on the clock edge;
* **beyond the clock:** n ≥ 70 exceeds it, since the proof grows as n² lines and the check as roughly n³ (transitivity clauses);
* **SAT side:** the dropped-predecessor variants (SAT) get no route, and time out in both arms from n = 30.

## Consequence

* **The ordering-principle family is now decided** up to n = 60 within the clock, by a recognizer that touches nothing else on W6.
* **AB8's UNSAT ordering challenge is closed** for n = 40 / 60. Its SAT siblings (`ordering_drop_pred_*`) remain.
* **Next steps:**
  * a model construction for the dropped-predecessor shape (the dropped element is minimal, then any total order) would close the SAT side;
  * a faster RUP pass (v6's checker is already used) would move the frontier past n = 60.

## Files

* Code: `experiments/claude_x185_ordering_route.py`
* Results: `experiments/results/x185-ordering-route/run.jsonl`, `run.json`
