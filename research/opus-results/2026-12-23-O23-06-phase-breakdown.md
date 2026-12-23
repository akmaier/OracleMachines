# O23-06 · The recorded phase breakdown

Opus (Claude Opus 5.5), 2026-12-23. Base `e1ac3933b`.

**Inputs, all read only:**
- the three logs with phase fields: `s19-02-quiet`, `d17-02-budget` and `k20-20-exit-records`;
- the producer formula at S19-02's result commit `ce3bc2e98` (D17-02's module), asserted with `git show`;
- N23-09's records, to determine which rows qualify;
- L22-04's verdicts;
- K20-21's run rows;
- D20-05's per-call units.

No producer, checker or solver was run.

```sh
python3 -m experiments.claude_o23_06_phase_breakdown     # under 1 s; a rerun is byte-identical
```

Output: [`phases.json`](../../experiments/results/o23-06-phase-breakdown/phases.json), sha256 `3f78b185…`.

## The producer's formula

From D17-02's module, asserted at `ce3bc2e98`. The `st[…]` values are the CPU stamps of the worker's stage events.

| Field | Formula |
|---|---|
| `worker_cpu` | `fin['cpu']`: the worker's whole process, or 10.0 when killed |
| `solve_cpu` | `round(st['emit_<route>'] − (st['route_<route>'] or 0), 3)` |
| `emission_cpu` | `round(st['verify_<route>'] − st['emit_<route>'], 3)` |
| `inprocess_verify_cpu` | `round(fin['cpu'] − st['verify_<route>'], 3)` |
| all three null | when the route emits no stage events (gate route), noted as "route without stage events (gate route): only worker CPU" |

So, apart from rounding, **solve + emission + in-process verify = worker − st['route_<route>']**.

The **documented exclusion** is the worker CPU before the route's own start stage: interpreter start, parsing, and any routes tried earlier. The row does not store it. Each phase is rounded to 3 decimals separately, so the reconstruction carries up to ±0.0015.

## Readings in all three logs (38 rows each)

| Log | Positive | **Zero** (a recorded 0.0) | Null (gate route) | Absent |
|---|---|---|---|---|
| S19-02 | solve 13, emission 12, in-process 13 | **emission 1** (03446 v7k23t) | 25 per field | 0 |
| D17-02 | 0 | 0 | 38 per field | 0 |
| K20-20 | 0 | 0 | 38 per field | 0 |
| the other five logs (N23-09's 283) | – | – | – | **all three fields absent** |

**The zero is a measurement, not a missing value.** 03446 v7k23t recorded `emission_cpu: 0.0`: on the cdcl route, the verify stamp follows the emit stamp by less than 0.0005 s. Its sibling arms recorded 0.001.

## The 13 rows with all three phases: sums against the worker total

Twelve rows qualify. The thirteenth, 02298 v7k25 (total 11.148), does not fit.

| Input (verdict) | Arm | Route | Worker | Solve | Emission | In-process | Stored sum | **Residual** |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 02774 (UNSAT) | v7k23 / v7k23t / v7k25 | v67 | 6.069 / 6.093 / 6.082 | ≈2.32 | ≈2.08 | ≈0.73 | 5.127 / 5.143 / 5.142 | **0.942 / 0.950 / 0.940** |
| 02776 (UNSAT) | v7k23 / v7k23t / v7k25 | v67 | 5.891 / 6.093 / 6.136 | ≈2.33 | ≈2.08 | ≈0.69 | 4.964 / 5.172 / 5.162 | **0.927 / 0.921 / 0.974** |
| 02910 (UNSAT) | v7k23 / v7k23t / v7k25 | v67 | 8.952 / 8.944 / 8.932 | ≈1.48 | ≈1.21 | ≈0.31 | 3.010 / 3.002 / 2.988 | **5.942 / 5.942 / 5.944** |
| 03446 (SAT) | v7k23 / v7k23t / v7k25 | cdcl | 9.192 / 9.201 / 9.237 | ≈3.68 | 0.001 / **0.0** / 0.001 | ≈0.004 | 3.679 / 3.679 / 3.700 | **5.513 / 5.522 / 5.537** |
| 02298 (not qualifying) | v7k25 | v67 | 9.852 | 2.393 | 2.399 | 1.278 | 6.070 | 3.782 |

- **The stored sum never equals the worker total: 0 / 12 within rounding.** The residual is 0.92–5.94 s, all of it unstored pre-route CPU.
- **For 02910 and 03446 the residual is larger than the stored sum.** Most of the worker time is spent before the winning route starts: 5.5–5.9 s of startup, parsing and earlier route attempts.
- **The residual is reconstructed, not measured.** It is computed here as worker − sum. The stamp `st['route_<route>']` is not in the row, so neither the rounding nor the exclusion can be separated further.
- **Every stored sum is at most the worker total + 0.0015**, so no phase reading exceeds the whole-process reading.

## Overlap with witness digests taken at execution, by full source

| Set | Inputs (full source digests in the output) | Verdicts |
|---|---|---|
| qualifying phase rows | 02774 `8b47d0d7…`, 02776 `4026d0dd…`, 02910 `fc096599…`, 03446 `9d6f6505…` | 1 SAT, 3 UNSAT |
| witness digest in the run's own row (K20-21, taken at execution) | `4779d39e…`, `abd18d3c…`, `992c071e…`, `a2e7b373…` | 2 SAT, 2 UNSAT |
| **overlap** | **none** | |

**The two sets are disjoint, which reproduces the evening review's finding.** All 12 phase rows do have a per-call witness file, but that file was **hashed after the call** by D20-01, filed as D20-05 units. That is a later deposit, not a digest recorded during the run. No row combines a phase breakdown with an execution-time witness digest.

## Impact on original counts

None. The 12 qualifying totals were recorded by the producer and recompute (O23-05). The phase fields add detail to 4 originals only, and the detail they add leaves out the pre-route CPU.

## Limits

- **The stage stamps themselves are not in the logs.** The residual cannot be checked against a recorded `route_<route>` stamp.
- **The breakdown covers only the worker process.** The checker's CPU is a separate whole-process reading (O23-05).
