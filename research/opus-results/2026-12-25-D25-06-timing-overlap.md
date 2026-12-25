# D25-06 — Historical timing positions beside the manifest's selected sets

Task (todo.md D25-06): for each timed input, compare the selected complete set with its own supported positions by digest and run. Identify cases where they differ. Report the intersection with pooled readings, serial readings, exit records and producer digests. Never transfer timing credit between calls.

Script: `experiments/claude_d25_06_timing_overlap.py`, base `6d0f65146`. Output: `experiments/results/d25-06-timing-overlap/overlap.json` (sha256 `df084e45…`, identical on rerun; about 9 s). The output holds one record per position.

Inputs, all pinned:

- The 282 qualifying calls of P24-08.
- The log rows and producer tags, taken from the unchanged Dec 25 noon review module (its stdout must equal its `audit.json`). That module rebuilds them through the Dec 24 afternoon review's `producer()`.
- The 252 verified records of the Dec 23 evening review.
- C25-05's clock classes.
- The C25-07 selected sets.

**Matching rule.** A position's *own* supported set is the verified record with the same run, producer tag and input digest, as in the noon review. The imported noon audit reads historical timing fields and invokes the earlier model checks. No producer was rerun and no timing value was changed.

## Result per timed input

- **All 215 timed inputs** (123 SAT, 92 UNSAT) have at least one supported position whose verified set is **byte-identical, role by role, to the manifest's selected set**.
- **No timed input** has a selected set that differs from every one of its own supported sets.
- The [afternoon review](2026-12-25-afternoon-review.md) also compared the receipt's run and producer tag. For 213 inputs the selected receipt identifies a qualifying call. For 02582 and 02830, the selected D17-02 calls exceeded ten seconds. Qualifying S19-02 calls used the same tags and had matching evidence.

## Result per position

| Clock class (C25-05) | Selected set vs the position's own supported set | Exit record | Producer digest in the log row | Positions |
|---|---|---|---|---:|
| pooled, no exit (K20-22) | same set | none | none | 199 |
| serial, no exit | same set | none | none | 30 |
| serial, no exit | same set | none | input `sha256` logged, equal to the source (D17-01 and R19-02) | 9 |
| serial, no exit | same set | none | `witness_sha256` logged, equal to supported and selected (K20-21) | 8 |
| serial, no exit | **different set** | none | `witness_sha256` logged, equal to supported, **not selected** (K20-21) | 4 |
| serial, no exit | **different set** | none | none (S19-02) | 2 |
| serial, no exit | no supported set (T19-23) | none | none | 25 |
| clean exit (K20-20) | no supported set | `returncode 0` | input digest in `exit.last_event.sha256` | 5 |
| **Total** | | | | **282** (252 supported) |

**By run.** 231 positions are in the selected set's own receipt run with the same set, and 4 in the same run with a different set. 15 are in another run with the same set, 2 in another run with a different set, and 30 are unsupported.

## The six positions where the sets differ

| Position | Original | Run, producer tag | Own supported set | Selected set | Differing role |
|---|---|---|---|---|---|
| `k20-21-r1908-fresh/run.json $.rows[6]` | 992c071e… (UNSAT) | K20-21, `992c071e4b8fe218_1` | cert `6e9b68e8…` | cert `1af6505e…` (call `_0`) | cert.json |
| `… $.rows[9]` | 992c071e… | K20-21, `_2` | cert `d171a0bb…` | cert `1af6505e…` | cert.json |
| `… $.rows[4]` | a2e7b373… (UNSAT) | K20-21, `a2e7b37318bada8d_1` | cert `fd32965f…` | cert `e2cf3277…` (call `_0`) | cert.json |
| `… $.rows[11]` | a2e7b373… | K20-21, `_2` | cert `1ad82a09…` | cert `e2cf3277…` | cert.json |
| `s19-02-quiet/runs.jsonl line 8 $` | 02583 (SAT) | S19-02, `02583__v7k23` | model `49bc558f…` | the D17-02 model | model.json |
| `… line 9 $` | 02583 | S19-02, `02583__v7k23t` | model `49bc558f…` | the D17-02 model | model.json |

**K20-21 repeats.** Each repeat produced its own certificate. The log row's `witness_sha256` equals the repeat's own supported certificate, not the selected one. These four are the same certificates that D25-03 lists as the inputs' further k20-21 sets.

**02583.** Its selected set comes from D17-02. Its S19-02 calls produced a different model that was checked separately.

**Effect on timing.** None. Each of the six positions keeps its timing for its own call and its own set. The selected set receives no timing credit from these positions; each of these three inputs has its own matching position (`_0` in K20-21, and D17-02 for 02583).

## Intersections asked for

| Category | Positions | Notes |
|---|---:|---|
| Pooled readings (K20-22) | 199 | All same set, same run. One position per input, no exit record and no producer digest. The pooled checker cost is not attributed to individual calls (unchanged) |
| Serial readings, supported | 53 | 47 same set (32 in the selected receipt's run, 15 elsewhere: S19-02 and D17-02 calls whose bytes equal the selected set's), 6 different set |
| Exit records | 5 | All are K20-20 clean exits, all unsupported, on 02583, 02807, 02871, 02895 and 02903. Each of these inputs has separate supported serial positions with the selected set but no exit record |
| Top-level producer digests | 21 | Eight D17-01 and one R19-02 input digest match the sources. Eight K20-21 witness files match the selected files and four differ. The [evening review](2026-12-25-evening-review.md) also checks the five nested input digests omitted from the original output. |

**Byte-identical outputs in different runs.** For example, 02807's D17-02 and S19-02 models equal its D17-01 selected model. Equal digests across runs mean identical bytes. They do not merge the runs' timings. Each position stays attached to its own call, as the rule in the output states.

## Limits

- **Support is defined by the Dec 23 evening matching** (run, producer tag, input digest), as in the noon review. A later deposit may supply the matching bytes; this does not establish a witness digest recorded at the time, except for the 12 K20-21 rows that log one.
- **The 30 unsupported positions remain unsupported.** Their exits are not inferred.

Reproduce from the repository root: `python3 -m experiments.claude_d25_06_timing_overlap`.
