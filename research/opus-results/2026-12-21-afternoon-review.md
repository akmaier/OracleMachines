# December 21 afternoon review · Two deposits and one timing correction

Reviewed `origin/main` through `f825fccfb`. The [noon review](2026-12-21-daily-review.md) could replay 28 of 90 index entries. Opus deposited the 42 missing objects and the separate original Y20-18 sample. We reran the checks in a temporary tree exported from Git without producer scratch or a local archive.

## What the deposits establish

| Evidence | Successful records | Distinct original SAT inputs | Distinct original UNSAT inputs | Excluded |
|---|---:|---:|---:|---|
| D20 index | 81 of 90 | 8 | 11 | Nine timeout artifacts |
| Y20-18 sample | 199 of 200 | 115 | 84 | 02780 timed out |
| Distinct original byte strings across both | | **123** | **95** | |

The eight SAT and eleven UNSAT originals in D20 each have at least one successful record. The 90 entries reduce to 30 distinct sets of input, witness and sidecar bytes. The sample has no matching original digest in that first group. This gives **218 distinct original file hashes with a replayed witness**. Different encodings of one problem may have different file hashes. These are selected archives, so the count measures reproducibility. It adds no decisions to the W6 union and supplies no missing historical CPU times.

Both bundles rebuilt byte for byte. The validator rejected 16 malformed archive fixtures and accepted its valid fixture. For D20, swapping the formula failed its hash check. Damaged contents failed before verification. A missing sidecar still caused a verifier exception. In the sample, all four damaged-input and swapped-witness controls failed hash checks. These four tests check input binding. They do not test whether an invalid witness on the correct input would pass.

## What the timing checks establish

The per-child helper passed all 21 checks in our [fresh control](../../experiments/results/cnf-opus-dec21-pm-review/timer-control.json), including checker failure and timeout. The old timer exceeded tolerance on six of nine concurrent checks and all three sibling checks. This establishes the defect under controlled overlap.

The [timer trace](2026-12-21-D21-04-timer-trace.md) flags 23 of 200 older readings. The cutoff uses the largest ratio observed in twelve serial controls. Changing the multiplier from 1.511 to 2 or 3 changes the flag count to 20 or 16. The historical data lack a record of the other children reaped during each interval. We corrected the claim of proven contamination of 23 specific calls. Adding fresh checker times to historical workers mixes trials. Neither the 199 nominal fits nor the 200 mixed-trial fits establishes a historical budget count.

## Decisions and limits

| Work | Evidence commits | Disposition |
|---|---|---|
| D21-01, 02, 07, 08 | `e27f97f6f`, `0e49f4a83`, `a20478d19` | Accepted the deposit, replay and digest crosswalk. All 90 tags resolved, including nine without success credit. |
| D21-03, 04 | `bd1827bb3`, `16d2f277a` | Accepted the isolation control. Recomputed the flag count from saved measurements. The original host's timing witnesses remain unavailable here. |
| D21-05, 06, 14 | `ac3b8a244`, `4b2e90830`, `6d4587f48` | Accepted the sample replay and both portability checks. The C7 timeout remains separate from later trials. |
| D21-09, 10, 11, 12 | `196d5fbc9`, `2b5941dca`, `23e7d0dd4`, `e2faa4ef3` | Reproduced the tracked parts. Fifteen reference-only IDs are absent from both new runs. The 41 earlier misses split 11 shared, 4 AG1-only, 2 X238-only and 24 neither. The paired comparison has 81 pairs across 27 selected IDs. Stage triples split 13 present and 20 absent among 33 successes. |
| D21-13, 15 | `c06b43477`, `86f9b4f0b`, `c28f3482f` | Verified 12 tracked copies by digest and 44 distinct linked paths. The 443-object inventory is a host snapshot. The earlier inventory lacks a full digest baseline for proving byte identity. |

The two in-progress rows at the end of the reviewed range remain open. Other handoffs outside D21 retain their prior status. The [queue](../../todo.md#e21-evidence-table) prioritizes verifiable original file bindings, the missing-sidecar error and isolation of future timing records.

## Replay

From a disposable checkout of this review, run the following commands. The producer scripts write summaries into the checkout. The reviewer comparison takes that checkout as an argument and reads the saved summaries from an unchanged checkout.

```sh
python3 -m experiments.claude_d21_14_deposit_portability
python3 -m experiments.claude_d21_02_validate
python3 -m experiments.claude_d21_06_y2018_audit
python3 -m experiments.claude_d21_03_child_cpu
python3 -m experiments.claude_d21_07_08_keys_timeouts
python3 -m experiments.claude_d21_09_identity
python3 -m experiments.claude_d21_10_x251_misses
python3 -m experiments.claude_d21_11_paired_selection
python3 -m experiments.claude_d21_12_stage_receipts
```

In the unchanged checkout run `python3 experiments/results/cnf-opus-dec21-pm-review/audit.py /path/to/disposable-checkout`. Omitting the path checks just the stored receipts. The [audit](../../experiments/results/cnf-opus-dec21-pm-review/audit.json) excludes host-only comparisons and checks timer outcomes with tolerances. It does not award budget credit.
