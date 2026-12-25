# C25-05 — The timing comparison at the input level

Task (todo.md C25-05): reconcile to the 215 timed inputs the 78 serial and 199 pooled positions without recorded exits and the five with clean exits. Report intersections by full digest and verdict. Keep the 30 unsupported joins visible and do not infer exits.

Script: `experiments/claude_c25_05_timing_inputs.py`, base `eb98b5be5`. Output: `experiments/results/c25-05-timing-inputs/timing_inputs.json` (sha256 `2a49578c…`, identical on rerun). For every position, the output gives its class and its original's full digest and verdict. For every original, it gives the full digest, the positions in each class and the unsupported joins. Nothing is run, and no exit is inferred.

## Method

The 282 qualifying positions come from A25-04, which gives each one's exit. U24-08 lists each original's positions (`qualifying_records`). The two position spellings are identical, so every position has exactly one owner. Each position is then placed in one class:

| Class | Definition | Positions |
|---|---|---:|
| serial, no exit | a final event and no recorded exit, outside the pooled K20-22 stage | 78 |
| pooled, no exit | K20-22 y2018, run three at a time | 199 |
| clean exit | a final event and a recorded return code 0 (K20-20) | 5 |

**Cross-checks (asserted):**

- Every position's replay kind agrees with its original's verdict: `model:ok` with SAT, `cert:ok` with UNSAT.
- B25-06's per-log counts of the 277 positions and A25-04's exit counts are reproduced.
- The owners are exactly the 215 timed originals.
- The 30 unsupported joins are all T19-23 positions (25) and all K20-20 qualifying positions (5). The per-original counts equal U24-08's.
- The remaining 252 supported positions equal in number the 252 verified records of the Dec 23 evening audit. Only the count was compared.

## Result

**By class:**

| Class | Positions | Originals | SAT | UNSAT | Unsupported join positions |
|---|---:|---:|---:|---:|---:|
| serial, no exit | 78 | 16 | 9 | 7 | 25 (T19-23) |
| pooled, no exit | 199 | 199 | 114 | 85 | 0 |
| clean exit | 5 | 5 | 5 | 0 | **5 (all of them)** |

**Intersections over the 215 timed originals:**

| Classes an original has | SAT | UNSAT | Total |
|---|---:|---:|---:|
| pooled, no exit only | 114 | 85 | 199 |
| serial, no exit only | 4 | 7 | 11 |
| serial, no exit + clean exit | 5 | 0 | 5 |
| **all** | **123** | **92** | **215** |

**After setting aside the 30 unsupported joins:** pooled only 199 (114 / 85), serial only 16 (9 / 7), clean exit 0.

- **No original has both pooled and serial positions.** The 199 pooled originals are exactly U24-08's `timing: pooled` originals, each with one position. The 16 serial originals are its `timing: serial` originals.
- **Every clean exit is an unsupported join.** The five return-code-0 positions are K20-20 calls on 02583, 02807, 02871, 02895 and 02903. These five originals also hold all 25 T19-23 positions, five each. So no timed original rests on a supported position with a recorded clean exit. All 252 supported positions have no recorded exit.
- Each of the five still has supported serial positions without an exit: 02583 4, 02807 6, 02871 3, 02895 4, 02903 6 (D17-01, D17-02, S19-02).

## The 16 serial originals (full digests in the output)

| Original | Digest | Verdict | Supported positions (log) | Unsupported joins |
|---|---|---|---|---:|
| 02401 | `99dd29fe2144db7c…` | SAT | 1 (R19-02) | 0 |
| 02582 | `63d05239a2f3731a…` | UNSAT | 2 (S19-02) | 0 |
| 02583 | `92c5ef9ab49749b4…` | SAT | 4 (D17-02 1, S19-02 3) | **6** (T19-23 5, K20-20 clean exit 1) |
| 02774 | `8b47d0d70dda71fe…` | UNSAT | 3 (S19-02) | 0 |
| 02776 | `4026d0dd1da24950…` | UNSAT | 3 (S19-02) | 0 |
| 02807 | `1eff9688fed84167…` | SAT | 6 (D17-01 4, D17-02 1, S19-02 1) | **6** |
| 02830 | `f44b0650468e7eab…` | UNSAT | 3 (S19-02) | 0 |
| 02871 | `e1087bfa3c2b11e3…` | SAT | 3 (D17-02 1, S19-02 2) | **6** |
| 02895 | `2355d38a4fd1b679…` | SAT | 4 (D17-02 1, S19-02 3) | **6** |
| 02903 | `13392f928619463b…` | SAT | 6 (D17-01 4, D17-02 1, S19-02 1) | **6** |
| 02910 | `fc09659975b4e126…` | UNSAT | 3 (S19-02) | 0 |
| 03446 | `9d6f6505cbe762a2…` | SAT | 3 (S19-02) | 0 |
| 4779d39e… | `4779d39ea2f2b052…` | SAT | 3 (K20-21) | 0 |
| 992c071e… | `992c071e4b8fe218…` | UNSAT | 3 (K20-21) | 0 |
| a2e7b373… | `a2e7b37318bada8d…` | UNSAT | 3 (K20-21) | 0 |
| abd18d3c… | `abd18d3ca409479a…` | SAT | 3 (K20-21) | 0 |

Unsupported-join originals, by full digest:

- 02583 `92c5ef9ab49749b4acdbc972ec35d7a8ce0cf0ff905137daa862900f9d972ec7`
- 02807 `1eff9688fed841678da9b540ce94839e2ff82e0691c52a14e2557ae30a28f8da`
- 02871 `e1087bfa3c2b11e3139a9df748fba343b7afa8fb4af522eada588cec8ed18585`
- 02895 `2355d38a4fd1b679a7f2e79c8ba48a2e4ed2ba0c3578c73873256bcd6e01d3aa`
- 02903 `13392f928619463b2b22585d8e0353e5a87502bc0737b8f32fab3980905ce849`

## Limits

- "No exit" means the exit was not recorded. Nothing here says whether those processes exited cleanly. B25-06 lists the phases that no retained field covers.
- The pooled class stays separate. Its 199 `checker_cpu` and `total` readings cannot be attributed to one call (B25-06), and its `cpu` readings were taken under shared load.
- The clean exits show that five K20-20 calls ended with return code 0. Their witnesses are not indexed from their own run, so they add no supported timing.

Reproduce from the repository root: `python3 -m experiments.claude_c25_05_timing_inputs`.
