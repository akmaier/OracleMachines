# V22: proof-carrying audit of every UNSAT decision, under the deadline

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V22.

* **Base revision:** `e8f5b34b`, with V25's builder (`b1a39111`).
* **Replay command (~50 min):** `python3 -m experiments.claude_v22_union_proofs`.
  It rebuilds the per-source files in `sources/`, which are not committed.
* **Code:** [`experiments/claude_v22_union_proofs.py`](../../experiments/claude_v22_union_proofs.py).
* **Output:** [`run.json`](../../experiments/results/claude-v22-union-proofs/run.json),
  [`attempts.jsonl`](../../experiments/results/claude-v22-union-proofs/attempts.jsonl).

## Setup

**Sources.** All of F114's UNSAT decisions, one per unique source hash:
**290**, as in V9.

**Per source**, a fresh process runs under V2's cold `RLIMIT_CPU` = 10 s,
counted from process start:

1. Imports, load, and F114's route.
2. An original-clause RUP proof:
   * V25's pruned orientation proof, if clash groups exist and every leaf
     closes;
   * otherwise F45's DPLL prover on the whole source.
3. V18's watched-literal check of that proof.

## Results

| F114 step | sources | **certified within 10 s** | by orientation | by DPLL RUP | no proof within 10 s |
|---|---:|---:|---:|---:|---:|
| f16_split | 218 | **218** | 218 | – | 0 |
| r1_separator | 27 | **27** | – | 27 | 0 |
| c3 | 14 | **14** | 3 | 11 | 0 |
| f7_states (joint state, UNSAT) | 26 | 8 | – | 8 | **18** |
| cycle_repair_router | 4 | **4** | – | 4 | 0 |
| r6_parity | 1 | **1** | 1 | – | 0 |
| **all** | **290** | **272** | 222 | 50 | **18** |

**Over the 272 certified sources:**
* total CPU 0.38 / 1.61 / 7.21 s (min / median / max);
* orientation proofs of 5 / 17 / 1,733 lines;
* DPLL proofs of 1 / 39 / 783 lines.

**The 18 without a proof within the deadline** are all from F114's
`repair` panel (F13's guarded families, each canonical and signed 612383):
* coupled k = 1–3 (6);
* guarded star k = 7 (2);
* star k = 7 (2);
* paired r = 5 and 8 (4);
* prism side 3, r = 2 and 4 (4).

**What fails on them:**
* The orientation proof does not close. These sources have one group, and
  neither orientation is UP-refuted.
* A port-restricted DPLL also fails, even with the ports' demand variables
  added. Some full assignments to those survive UP, so the refutation needs
  the group's internal (bit) variables. This was a side test on star_k7,
  paired_r5 and prism3_r2.
* F45's whole-source DPLL runs out of time.

Offline, these 18 are covered by F35's certificate: the forced weak lane,
rebuilt and refuted by DPLL (F108 / F115).

## Reading

* **272 of the union's 290 unique UNSAT decisions now carry an
  original-clause RUP proof**, produced and checked inside the cold 10 s
  deadline. V9 had 1 such source of the 290.
  * The split, c3 and r6 decisions are covered by orientation proofs.
  * R1, the cycle router and the rest of c3 are covered by plain DPLL RUP
    proofs (at most 783 lines). Lowering R1's separator tables (V1) was not
    needed.
* **The gap is 18 joint-state UNSAT decisions on F13's repair families.**
  Their unsatisfiability lives in the group's parity structure (the
  repaired completion). UP over ports and demand variables does not see
  it, and tree DPLL is too slow.
  * A proof would need the weak-lane reasoning as RUP lines: F35's forced
    lane plus DPLL, lowered to the source.
  * Or it would need parity reasoning beyond RUP.
  * This is the one remaining certification gap. V28 tracks it.
