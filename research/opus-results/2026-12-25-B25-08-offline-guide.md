# B25-08 — Consolidated offline guide to the deposited evidence

Task (todo.md B25-08): cross-link the companion CSV, the verified alternatives, the wider inventory and the independent label checks. Document exact scopes, commands, limitations and any corrected counts. Keep the 30 unsupported joins, the 22 missing X251 cases and AS9 visible. Test paths from the repository root.

Everything here works from a clone of the repository, with no network access. Every path, link, command and digest in this guide was checked from the repository root by `python3 -m experiments.claude_b25_08_guide_paths`, which writes `experiments/results/b25-08-guide/paths.json`. The checker also verifies the output digests stated in the A25 and B25 reports. It runs no producer, solver or checker.

**Result:** every item passes:

- in this guide: 34 links, 19 paths, 18 digests and 11 commands;
- in the reports: the 17 output digests stated in the A25 and B25 reports.

Two controls fail as required:

- A25-03's text before this task swaps its two output digests;
- a guide copy with one changed path fails on exactly that path.

This guide extends the [A25-08 guide](2026-12-25-A25-08-offline-guide.md). Its link grammar (§2) and its three worked traces (§3–5) still apply.

## 1. Two questions, two scopes

| Question | Scope | Answer today |
|---|---|---|
| **Is the answer right?** (answer archive) | the 312 checked originals: 169 SAT, 143 UNSAT | Every one has at least one deposited answer accepted by an existing checker ([Dec 24 noon replay](2026-12-24-noon-review.md); paths in [B25-03](2026-12-25-B25-03-replay-inventory.md)). Labels agree with the witnesses for every checked cell ([B25-02](2026-12-25-B25-02-labels.md)). |
| **Was it decided within 10 s?** (timed comparison) | 215 timed originals (123 SAT, 92 UNSAT) on 282 qualifying positions | Each qualifying call has a final event within the clock and an accepted witness, but **277 of the 282 have no recorded exit** ([A25-04](2026-12-25-A25-04-abnormal-exit.md)). Their clock covers only the worker up to its final print ([B25-06](2026-12-25-B25-06-clock-scope.md)). |

An answer from one execution never adds timing to another. The six alternates (B25-01), the two timeout-only answers (B25-05) and the 97 untimed originals give answers only.

## 2. What to open

| Need | File | sha256 | Report |
|---|---|---|---|
| one row per original, with the field that supports its class | `experiments/results/a25-01-auditable-table/archive_table_links.csv` | `ffab545cd776c8b4…` | [A25-01](2026-12-25-A25-01-auditable-table.md) |
| the original table (unchanged) | `experiments/results/u24-08-archive-table/archive_table.json` | `f3596690daa79fec…` | [U24-08](2026-12-24-U24-08-archive-table.md) |
| how each link resolves | `experiments/results/a25-02-record-links/links.json` | `7226634336a8f0ce…` | [A25-02](2026-12-25-A25-02-record-links.md) |
| where the input digest sits (71 originals) | `experiments/results/a25-03-source-location/locations.csv` | `ea28e63e0a9c2156…` | [A25-03](2026-12-25-A25-03-source-location.md) |
| how each call's exit was recorded (480) | `experiments/results/a25-04-abnormal-exit/exits.json` | `21054d8b3bfc90eb…` | [A25-04](2026-12-25-A25-04-abnormal-exit.md) |
| what each historical clock field measures (277) | `experiments/results/b25-06-clock-scope/clock_scope.json` | `d31c6c919b03cb4d…` | [B25-06](2026-12-25-B25-06-clock-scope.md) |
| every copy of the 487 timed digests | `experiments/results/a25-05-storage-boundary/boundary.json` | `77d9a64e7b6a46a8…` | [A25-05](2026-12-25-A25-05-storage-boundary.md) |
| which file completes each timed set | `experiments/results/a25-06-single-file/single_file.json` | `9428483138f2705b…` | [A25-06](2026-12-25-A25-06-single-file.md) |
| timed sets lost per omitted file | `experiments/results/a25-07-missing-file/missing.json` | `400f7f830b4545a9…` | [A25-07](2026-12-25-A25-07-missing-file.md) |
| **every location read by the 312-original replay** | `experiments/results/b25-03-replay-inventory/inventory.json` | `76eed5607d96f215…` | [B25-03](2026-12-25-B25-03-replay-inventory.md) |
| **answers, replays and timed sets lost per omitted file (312)** | `experiments/results/b25-07-wider-omissions/omissions.json` | `fec6cbe284bd4fa5…` | [B25-07](2026-12-25-B25-07-wider-omissions.md) |
| **the six verified alternates, omission by omission** | `experiments/results/b25-01-alternates/alternates.json` | `a2728737d325d4c9…` | [B25-01](2026-12-25-B25-01-alternates.md) |
| **independent label checks, by file and line** | `experiments/results/b25-02-labels/labels.json` | `0bdf38d6d21d3c7c…` | [B25-02](2026-12-25-B25-02-labels.md) |
| the five K20-13 short names | `experiments/results/b25-04-short-names/short_names.json` | `66f5dfd0060a53fd…` | [B25-04](2026-12-25-B25-04-short-names.md) |
| the two timeout-only answers | `experiments/results/b25-05-timeout-only/timeout_only.json` | `9653a8455d5fb6d8…` | [B25-05](2026-12-25-B25-05-timeout-only.md) |
| the worked traces | `experiments/results/a25-08-guide/trace.json` | `8cac8e35f9e15390…` | [A25-08](2026-12-25-A25-08-offline-guide.md) |
| the early review's alternates and file audit | `experiments/results/cnf-opus-dec25-early-review/audit.json` | `48751580c9e983c6…` | [early review](2026-12-25-early-review.md) |
| the deposit index (45 files) | `experiments/results/i22-05-aggregate-index/index.json` | `62615a6394e2df48…` | — |

## 3. Additional traces

1. **An answer that survives the loss of its timed file: 02156 (SAT).**
   - Its timed set needs E21-01 `k20-22-y2018.tar.gz`.
   - With that file omitted, the Y20-18 model and the input are read from D21-05 `objects.tar.gz`, and `verify_model.py` accepts them.
   - This keeps the answer. The timing does not carry over ([B25-01](2026-12-25-B25-01-alternates.md)).
2. **A timeout-only answer: 02902 (UNSAT).**
   - All three AJ11 arms timed out, and `v7k23` left an `oracle-cert-4` certificate in G22-02 `leftovers.tar.gz`.
   - The complete copy prints `ACCEPT`. A copy without the cnf cannot be checked (`FileNotFoundError`, **unavailable**). A certificate with one pigeon removed prints `REJECT` (**invalid**) ([B25-05](2026-12-25-B25-05-timeout-only.md)).
3. **A name without an execution digest: `ak6_ah4_M3_2_0`.**
   - K20-13's row holds no digest. AH4's pre-run manifest holds the full digest `460c688a…`, and the row's truth and gate fields agree with it.
   - The file in G22-04's bundle checks, but this identifies the generator's input, not the K20-13 execution ([B25-04](2026-12-25-B25-04-short-names.md)).

## 4. Kept visible

| Item | Count | Where |
|---|---|---|
| **Unsupported joins** | **30** qualifying positions with no indexed witness from their own run: T19-23 25, K20-20 5 (on 5 originals) | [U24-08](2026-12-24-U24-08-archive-table.md), [A25-08 §5](2026-12-25-A25-08-offline-guide.md) |
| **X251 misses without a checked file** | **22** (8 SAT, 14 UNSAT) of the 41 X251 misses; outside the 312 | [U24-08](2026-12-24-U24-08-archive-table.md) |
| **AS9** | **72** rows in `t19-15-23/run.json $.T19-15`: 60 certified and 12 timeouts, on 10 generated inputs with no source digest. None is in the 312, and none has replay credit | [U24-02](2026-12-24-U24-02-log-scope.md) |
| **Pooled readings** | **199** K20-22 y2018 records. Their `checker_cpu` and `total` cannot be attributed to one call | [B25-06](2026-12-25-B25-06-clock-scope.md) |
| **Timeout-only answers** | **2** (02498, 02902). Answers only | [B25-05](2026-12-25-B25-05-timeout-only.md) |
| **Short names** | **5** K20-13 controls with no execution digest. Four reach a pre-run manifest digest | [B25-04](2026-12-25-B25-04-short-names.md) |
| **Unindexed replay reads** | **6** originals (02185, 02387, 02389, 02403, 02405, 02582): 14 paths and 11 digests in the Dec 14 container that I22-05 does not list | [B25-03](2026-12-25-B25-03-replay-inventory.md) |

## 5. Corrected counts and statements

| Report | Was | Now | Found by |
|---|---|---|---|
| K20-20 title and answer | 29 SIGXCPU signals | **31**: 29 before a final event, 2 after one | A25-04 |
| A25-07 prose table | `abd18d3c…` UNSAT, `992c071e…` SAT | **`abd18d3c…` SAT, `992c071e…` UNSAT**. The machine output was right. B25-02's control fails on exactly these two cells while the totals agree | early review; B25-02 |
| A25-03 output list | `locations.csv` `a2ac1dce…`, `locations.json` `ea28e63e…` | **`locations.csv` `ea28e63e…`, `locations.json` `a2ac1dce…`**: the two digests were swapped. Corrected in A25-03. The files are unchanged | this guide's path test |
| originals at risk across separate omissions | 14 (timed originals only, early review) | **105** across all 312 (52 SAT, 53 UNSAT), including 14 timed and 91 untimed. The largest single loss is 37. | B25-07 |

The morning review also corrected the B25-07 prose. Three of the twelve bare RUP cases survive every omission. Two more have a second input copy but only one proof copy. The machine counts are unchanged.

## 6. Commands (from the repository root)

| Command | Runs checkers | Time |
|---|---|---|
| `python3 -m experiments.claude_b25_08_guide_paths` | no | seconds |
| `python3 -m experiments.claude_a25_08_trace` | yes, 2 (`verify_model.py`, `verify_certificate_v11.py`); the swap control stops at the digest check | seconds |
| `python3 -m experiments.claude_b25_01_alternates` | yes, 5 + 2 controls (`verify_model.py`, `verify_certificate_v11.py`) | seconds |
| `python3 -m experiments.claude_b25_02_labels` | no | seconds |
| `python3 -m experiments.claude_b25_03_replay_inventory` | no (checker calls answered from the pinned outputs) | seconds |
| `python3 -m experiments.claude_b25_04_short_names` | no | seconds |
| `python3 -m experiments.claude_b25_05_timeout_only` | yes, 8 (`verify_certificate_v11.py`) | about 1 min |
| `python3 -m experiments.claude_b25_06_clock_scope` | no | about 1.5 min (`git show`) |
| `python3 -m experiments.claude_b25_07_wider_omissions` | no | seconds |
| `sh experiments/results/cnf-opus-dec24-noon-review/replay.sh` | yes, the full 312-original replay | longer |

Every script writes only its own output under `experiments/results/`. Rerunning one must reproduce the digest in §2.

## 7. Limits

- **Availability is not acceptance.** The omission tables (A25-07, B25-07) count which bytes remain. Acceptance rests on the recorded replays and on the checks rerun in A25-08, B25-01 and B25-05.
- **Single omissions only.** No joint omission was tested.
- **Exit and wall time.** No record of the 277 keeps an exit code or a wall-clock time. Nothing in this archive infers either.
- **Identification versus checking.** A file that checks does not identify the execution that wrote it. This applies to the five short names, the 30 unsupported joins and any copy found by content.
- **Scope of "checked".** It means an accepted record exists: replay, timed or alternate. I22-05 references without one are not counted.

**Counts:** 312 checked (169 SAT, 143 UNSAT); 215 timed (123 / 92); 282 qualifying positions; 45 deposit files; no solving, regeneration or retiming. The paused tasks (N23-10, the M23-12 verify, L20-15 v27) remain paused, and the alphaXiv upload remains on hold.
