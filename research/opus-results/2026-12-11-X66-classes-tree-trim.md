# X66: shape classes with per-class counter choice and trimming

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X66 (growing-family bound, after X54 / X60).

## Certificate (`experiments/claude_x66_classes_tree_trim.py`)

* **Classes.** X60's classes: holes grouped by v4's `canon_signed`, one carrier per class, signed refs within the class.
* **Per carrier:** the shorter of V89 CDCL with the verifier's **sequential** counter and with its **tree** counter, then **core-trimmed** (X54).
* **Bound.** Lines = Σ over classes of one trimmed hole proof. This is independent of n for a fixed set of classes; X48 / X54 are the one-class case.
* **Run.** Each source runs in a fresh process (RLIMIT_CPU = 120 s), checked by `verify_certificate_v4.py` on the unchanged source bytes.
* **Inputs:**
  * **x55:** X55's 24 shape certificates whose build plus verify exceeded 10 s (W6 15, W24 9).
  * **x67:** X67's 11 W94 / W114 sources that the combined policy left open: 3 `w76_mixed`, 2 `adder_k3_64`, and 6 mto k = 3 (`mto_3_2_64`, `mto_3_2_128`, `mto_3_3_128`).

## Result: 35 / 35 verified, 0 rejected

| group | verified | counter chosen | build + verify ≤ 10 s | verify alone ≤ 10 s | vs before |
|---|---|---|---|---|---|
| x55 (24) | 24 | tree 22, sequential 2 | **9** (was 0) | 22 | median total 1.9× faster |
| x67 (11, open before) | **11** | — | 3 (the 3 `w76_mixed`) | 9 | **all newly certified** |

* **X67's 11 open sources are all certified.**
  * **`w76_mixed`, n = 16 / 32 / 64:** **7 shape classes** each, 111 / 224 / 448 lines, ≤ 1 s. Mixed encodings are exactly X60's case.
  * **`adder_k3_64`:** one class, tree counter, 2,306–2,327 lines, 10.2–11.2 s in total.
  * **mto k = 3:** one class, tree counter, 1,303–2,594 lines.
    * At n = 64: 10.6–14.2 s.
    * At n = 128: 23–65 s, mostly CDCL build, since verify is 4.8–16.5 s.
* **X55's slow shape certificates: 9 of 24 now fit 10 s,** and the median total is 1.9× faster.
  * The **tree counter wins in 22 / 24.** Examples: totalizer 5_16 drops from 16.8 s to 5.5 s, and Sinz 5_16 from 11.6 s to 5.8 s.
  * **Verify alone now fits 10 s in 31 of all 35;** the build is the larger part.
  * The **build includes two CDCL runs** (both counters) plus trimming. Choosing the counter without running both, for example by encoding type or by a short probe, would remove about half of the build.

## Consequence

* **Classes, counter choice and trimming together certify every W94 / W114 source X67 left open.** These panels are therefore fully certified, though not all within one 10 s clock.
* **The remaining one-clock cost is the CDCL build for large holes** (mto k = 3 at n = 128, bubble 4_48).
* **Next step:** cache or choose counters without the double build, which is the obvious lever for the combined policy.

## Files

* Code: `experiments/claude_x66_classes_tree_trim.py`
* Result: `experiments/results/x66-classes-tree-trim/run.json`
