# R24-08 — A portable reconciliation

Task (todo.md R24-08): from R24-01 to 03 and 05, recount separately what is stored, what can be replayed and what can be identified in a producer log. Keep the 41 X251 misses separate. Prove that running with an empty scratch directory does not silently promote or discard any checked original. Report overlap by source digest and invocation.

Script: `experiments/claude_r24_08_portable_reconcile.py`. Output: `experiments/results/r24-08-portable-reconcile/reconcile.json` (sha256 `f0ddabbe…`). It is byte-identical with no scratch root, with a fresh empty root, and with this host's scratch root.

Inputs:

- the R24-01, 02, 03 and 05 outputs, pinned;
- L22-04's 312 originals and its 215 timed;
- I22-05's 661 references and K22-04's 9 completed December 14 trials;
- the eight logs and the named deposits, read through N23-01's Store.

No solver, producer or checker was run. "Replayable" means a complete deposited file set whose recorded checker exists. Nothing was re-run.

**Verdict:**

- **All 312 checked originals (169 SAT, 143 UNSAT) are stored and replayable from the repository alone**, 310 of them on a completed call. The 215 timed originals (123 SAT, 92 UNSAT) are unchanged.
- How the execution's own record identifies each original:
  - **26** by witness digest;
  - **67** at best by input digest;
  - **219** by neither, only by name or id, or through a later index.
- Run with an empty scratch root, the recount gives the same status for every original and the same set as L22-04: 0 promoted, 0 discarded. Two host-dependent rules, evaluated only for contrast, would change the result.

## Stored, replayable, identified

| | Originals | SAT | UNSAT |
|---|---:|---:|---:|
| Checked originals (L22-04) | 312 | 169 | 143 |
| Stored: every role deposited, digest = recorded, witness `cnf_sha256` = source, named proof deposited | 312 | 169 | 143 |
| Replayable: stored, and the recorded checker exists in `verifier/` (proof-only references: the review's `check_saved.py`) | 312 | 169 | 143 |
| Replayable on a completed call (excluding 02498 and 02902, timeout leftovers) | 310 | 169 | 141 |
| Timed (L22-04 `fit`) | 215 | 123 | 92 |

The best identification per original, from the record its own execution wrote:

| Identification | Originals | Where |
|---|---:|---|
| Witness digest | 26 | K20-21 (4 inputs, 12 rows), the Dec 14 review trials (6 inputs, 9 trials), the Dec 16 review cold runs (4), the Dec 16 noon proof re-solve (12) |
| Input digest, at best | 67 | Among others: dec16-noon paired run 80 references, K20-13 36, R19-01 9, R19-02 9, D17-01 8 |
| Neither | 219 | Name or id only (for example K20-22's and Y20-18's W6 ids), or later indexes only |

L22-04 labels two originals "in-run check only": 02780 (`6cb42167…`) and `abd18d3ca409479a`. Both have complete deposited bundles, and the morning review replayed the K20-21 one. Both were already counted, so no count changes.

## Correction to R24-05's scope

R24-05 read only I22-05's references. Five of the 312 (02185, 02387, 02389, 02403, 02405) are credited only through **K22-04's December 14 trials**, and 02582 is credited through both indexes.

Those trials come from a Codex review execution. `cnf-opus-dec14-review/check_w6.py` (`50f7b5ba1`, record and code committed together) calls `aa1.call(...)`, checks the artifact, and stores `checked_artifact_sha256` in `w6-audit.json`. That meets R24-05's criteria. So the witness-bound count outside the eight is **28 references on 22 inputs**, not 19 on 16. The extra 9 trials (6 originals) ran in a `ThreadPoolExecutor(3)`, so they support no timing claim. They match K22-04's "worker only" timing.

## The 41 X251 misses, kept apart

| P24-08 category | Misses | In the 312 | Replayable |
|---|---:|---:|---:|
| Qualifying timing (in the 215) | 12 | 12 | 12 |
| Other completed evidence | 5 | 5 | 5 |
| Files only after timeouts | 2 | 2 | 2 |
| Unavailable (no checked file) | 22 | 0 | 0 |
| **Total** | **41** | **19** | **19** |

For the 19 inside the 312, identification is:

- witness digest: 2 (02582, 02403, both Dec 14 trials);
- input digest: 4 (02401, 02807, 02870, 02903);
- neither: 13.

The 22 outside stay outside. R24-06 found no record of the four AG1 models.

## Empty scratch root: nothing promoted, nothing discarded

The recount ran once with a fresh empty directory and once with this host's scratch root. The status of all 312 originals and all 670 invocations was asserted identical. The set was asserted equal to L22-04's.

Every status reads the repository only. Scratch is used for annotations, and those are not written to the output.

For contrast, two host-dependent rules:

| Rule (not used) | Empty root | This host (printed only) |
|---|---|---|
| Promote an AS9 call when a host witness matches the manifest | 0 calls | 60 calls on 10 AS9 inputs would be promoted |
| Discard an original whose producer work file is missing (K20-21 UNSAT, AJ11) | 4 originals would be discarded | 0 |

So a host-dependent rule would change the count in one direction or the other depending only on where it runs. The rule used here gives 312 / 215 on both roots.

The supporting reports agree:

- R24-02: absent inputs give `unavailable`, never `rejected`; 0 of 12.
- R24-01 and R24-03: repository fields reproduce from an empty root.

## Overlap by source digest and invocation

| Invocations (670 = 661 I22-05 refs + 9 Dec 14 trials) | Count |
|---|---:|
| Eight logs · stored · witness digest | 12 |
| Eight logs · stored · input digest | 17 |
| Eight logs · stored · neither | 245 |
| Other runs · stored · witness digest | 28 |
| Other runs · stored · copy of another execution's witness (d1711, d17p11, G22-11) | 6 |
| Other runs · stored · input digest | 128 |
| Other runs · stored · neither | 233 |
| Other runs · not stored (one Y20-18 timeout, no file) | 1 |

| Originals by where their invocations come from | Count |
|---|---:|
| Eight logs and other runs | 209 |
| Other runs only | 93 |
| Eight logs only | 10 |

Every identified original is also stored: witness digest 26 / 26, input digest 67 / 67, neither 219 / 219.

No count changes: 312 checked (169 SAT, 143 UNSAT) and 215 timed (123 SAT, 92 UNSAT).

Reproduce from the repository root: `python3 -m experiments.claude_r24_08_portable_reconcile [SCRATCH]`.
