# X184: a 6× faster blind adder-chain recovery (90 / 90 on X162's inputs, ≤ 6.7 s) and a gate that passes only 4 of 3,500 W6 sources; but in the policy the route is not worth its clock: v7k11 already certifies 24 of 36 fresh renamed chains by v67 / CDCL, and v7k11c (route in front) certifies 23 (+1 −2)

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X184.

## Faster recovery (`experiments/claude_x184_fast_recovery.py`, base `6cf52452`)

`recover_fast` keeps X162's matching rule and changes three things:

1. **Candidates:** c_j is taken only from x_(j-1)'s neighbours that stay undetermined when x_(j-1) alone is set, and in ascending occurrence count. c_j occurs only in layer j, while x_j bit 0 also feeds layer j + 1, so this resolves the c ↔ ¬out_0 swap without a wasted next layer.
2. **Probes on known-order layers:** 48 random probes (instead of 96) plus the 2s + 2 fixed ones. With 16 or 32, chance matches made 3 of 90 inputs decline.
3. **Lazy options:** options are generated one at a time, and the depth-first search takes the first that passes.

The proposed staged quick-reject (6 probes first) was measured and left off: it costs more than it saves.

**Results on X162's 90 renamed ripple / CLA / carry-select inputs** (`x162_default.json`, `x162_stage6.json`):

| | recovered, (s, t, R) exact, answer checked | total CPU | max CPU (t = 4 / 16 / 64) |
|---|---|---|---|
| X162 | 90 / 90 / 90 | 592.9 s | 0.9 / 7 / 33.0 s |
| X184 (default) | 90 / 90 / 90 | **93.8 s** | 0.41 / 1.62 / **6.74 s** |
| X184 + quick stage | 90 / 90 / 90 | 101.1 s | 0.56 / 2.27 / 9.04 s |

## Gate

* **First attempt (rejected):** "s units and ≥ 4s XOR-like triples" passes 32 W6 sources. All 32 are `wphp_adder_*` / `sched_adder_*`, which use adders as cardinality counters and are not Y11 chains. Recovery takes 0.03–130 s to decline on them, which would cost W6 certifications near the clock (e.g. `sched_adder_4_400` at 9.6 s under v7k11).
* **Gate used:** s ≥ 2 unit clauses and ≥ 2 width-s clauses over one variable set of size s (the end clauses). It passes all 90 chains and **only 4 W6 sources**: `random_q4_162`, `q3_commander_noise0_61` and their renamed copies. Gate CPU over all of W6 is 56 s, about 16 ms per source.

## Policy test: v7k11c vs v7k11 (`paired.jsonl`, `paired.json`)

* **v7k11c:** the gate, then recovery in an 8 s slice, then X150's answer as an oracle-cert-1 `rup` certificate (verified by v4) or a model (verify_model). Otherwise v7k11 on the same 10 s clock.
* **Inputs:**
  * 36 fresh renamed chains: ripple / CLA / carry-select; s = 6, 10; t = 32, 128, 256; UNSAT / SAT; seeds `x184:<s>:<t>` and `x184:fresh:…`;
  * the 4 gated W6 sources.
* **Run:** paired, one cold process per arm, 3 jobs.

**Result: 0 wrong, 0 rejected / errors.**

| fresh chains | v7k11c | v7k11 |
|---|---|---|
| all (36) | 23 | **24** |
| t = 32 | 11 | 10 |
| t = 128 | 8 | 8 |
| t = 256 | 4 | 6 |

* **v7k11c-only:** `cla_6_32_unsat` (adder route 1.5 s; v7k11 times out).
* **v7k11-only:** `csel_6_256_unsat` and `csel_6_256_sat`. CDCL needs 7.1 / 8.6 s, but the route spends its 8 s slice and then declines.
* **On the 21 other chains certified by both,** the adder route takes 1.2–8.6 s against v7k11's v67 / CDCL 1.3–8.9 s: neither consistently faster.
* **Recovery declined on `csel_10_32_unsat` after 5.8 s.** This is a recall miss of the fast variant outside X162's (s, t) grid.
* **The 4 gated W6 sources** stay certified by v67 / w8; the route's decline adds 0.03–0.35 s.

## Reading

* **Renamed adder chains up to t ≈ 256 at s = 6 (and t ≈ 128 SAT at s = 10) are within reach of v7k11's generic v67 / CDCL routes.** The chain route is not needed to certify them, and at t = 256 its recovery competes with CDCL for the clock.
* **The blind route's value is structural, not speed.** It certifies any encoding of the adder function by a short RUP certificate (X162), at a cost similar to CDCL's on this family.
* **Since v7k11c is not better than v7k11 on its own target family** (net −1), no W6-wide run was made and the route is not proposed for the baseline. v7k11 stays.

## Files

* Code: `experiments/claude_x184_fast_recovery.py`
* Results: `experiments/results/x184-fast-recovery/x162_default.json`, `x162_stage6.json`, `paired.jsonl`, `paired.json`
