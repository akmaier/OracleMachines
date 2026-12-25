# G26-05 — The alternate answers against every historical timing record used here

Task (todo.md G26-05): reconcile the alternate answers with all historical timing records used here. For 02156, 02582, 02807 and the two K20-21 replacements, list the primary and surviving roles and check each against the 252 matched positions. Include the 30 unmatched positions separately. Explain the scope of any negative claim about timings.

Script: [`experiments/claude_g26_05_alternate_timings.py`](../../experiments/claude_g26_05_alternate_timings.py), base `b2996fb68`. It runs in under a second, and two runs gave byte-identical outputs. The F25-08 module is imported unchanged (sha256 pinned) for one purpose: its `sources()` asserts that each of the eight logs equals its D25-02 history revision.

**Outputs**, in `experiments/results/g26-05-alternate-timings/`:

| File | sha256 | Holds |
|---|---|---|
| [`roles.tsv`](../../experiments/results/g26-05-alternate-timings/roles.tsv) | `7cfeccd5…` | one line per (original, role, primary / surviving / both): digest, matched positions retaining it (with role), positions logging it (with field), occurrences in the raw log bytes |
| [`alternate_timings.json`](../../experiments/results/g26-05-alternate-timings/alternate_timings.json) | `9752c192…` | pins and log digests; per original the two sets, every role's findings and every position of the original with what it retains; the 30 unmatched positions |

**Inputs**, each pinned by full sha256:

- the C25-07 manifest (the primary, selected set);
- the Dec 25 early review's `checked_alternatives` (the surviving set, its run and call);
- E25-05's `positions.csv` (all 282 qualifying positions);
- the Dec 23 evening verified records (the retained set of each matched position);
- F25-01's `digest_columns.csv` (the digest fields of each position);
- F25-05's `locations.tsv` and the midnight `audit.json`, for cross-checks only.

**Cross-checks.** The surviving sets and the omissions after which they keep the verdict equal the midnight audit's `alternate_only` entries for 45 files. For the 43 deposits they equal F25-05's four `another answer` lines; 02807 is archive only.

## Three checks per digest

1. **Retained.** Which of the **252 matched positions** retain the digest in their Dec 23 evening record, and in which role. Each record is asserted to belong to its position (same run, call and input).
2. **Logged.** Which of the **282 positions** carry the digest in a logged field: top-level input `$.sha256`, nested input `$.exit.last_event.sha256` or witness `$.witness_sha256`.
3. **Bytes.** Whether the full digest, or its 16-hex prefix (the form K20-21 uses in names), occurs **anywhere** in the raw bytes of the eight logs. This includes rows that are not qualifying positions.

## Primary and surviving roles

Only the witness differs between the two sets. In every case the surviving set has the same input, and for the two K20-21 originals also the same external proof.

| Original | Verdict | Role | Primary | Surviving | Matched positions retaining it | Logged at | In log bytes |
|---|---|---|---|---|---|---|---|
| 02156 | SAT | cnf | `df687b40…` | same | 1 (K20-22 02156, exact) | — | — |
| | | model | `15f4905e…` | | 1 (K20-22) | — | — |
| | | model | | `4faf49b7…` | **0** | **—** | **—** |
| 02582 | UNSAT | cnf | `63d05239…` | same | 2 (S19-02 v7k23, v7k23t) | — | K20-20 log, 2 rows (not qualifying positions; see below) |
| | | certificate | `2d34805d…` | | 2 (S19-02) | — | — |
| | | certificate | | `1798322b…` | **0** | **—** | **—** |
| 02807 | SAT | cnf | `1eff9688…` | same | 6 (D17-01 ×4, D17-02, S19-02) | D17-01 `$.sha256` | D17-01, K20-20 |
| | | model | `d6cdb32c…` | | 6 (the same) | — | — |
| | | model | | `46bff88f…` | **0** | **—** | **—** |
| 992c071e4b8fe218 | UNSAT | cnf | `992c071e…` | same | 3 (K20-21 _0, _1, _2) | — | K20-21 (16-hex prefix ×3) |
| | | rup | `7e133426…` | same | 3 (K20-21 _0, _1, _2) | — | — |
| | | certificate | `1af6505e…` | | 1 (K20-21 _0, exact) | K20-21 `$.rows[3]` witness | K20-21 (×1) |
| | | certificate | | `8c95fcfd…` | **0** | **—** | **—** |
| a2e7b37318bada8d | UNSAT | cnf | `a2e7b373…` | same | 3 (K20-21 _0, _1, _2) | — | K20-21 (16-hex prefix ×3) |
| | | rup | `ef9ffc61…` | same | 3 | — | — |
| | | certificate | `e2cf3277…` | | 1 (K20-21 _0, exact) | K20-21 `$.rows[1]` witness | K20-21 (×1) |
| | | certificate | | `6506c192…` | **0** | **—** | **—** |

**Where each surviving set comes from** (Dec 25 early review):

| Original | Run | Call |
|---|---|---|
| 02156 | Y20-18 | 02156 |
| 02582 | Dec 14 (K22-04) | `02582__v7.cert.json` |
| 02807 | S19-07 | `02807__v7k27` |
| 992c071e | T19-24-R19-08 | 992c071e4b8fe218 |
| a2e7b373 | T19-24-R19-08 | a2e7b37318bada8d |

None of these runs is among the eight timing logs.

**Every matched position of the five originals**, by what it retains:

| Original | Positions | Retain the primary set | Retain the surviving set | Retain another set | Unmatched |
|---|---:|---:|---:|---:|---:|
| 02156 | 1 | 1 (pooled) | 0 | 0 | 0 |
| 02582 | 2 | 2 (serial, S19-02) | 0 | 0 | 0 |
| 02807 | 12 | 6 (serial) | 0 | 0 | **6** |
| 992c071e4b8fe218 | 3 | 1 (serial) | 0 | 2 (certificates `6e9b68e8…`, `d171a0bb…`, same proof) | 0 |
| a2e7b37318bada8d | 3 | 1 (serial) | 0 | 2 (certificates `fd32965f…`, `1ad82a09…`, same proof) | 0 |

**The finding, asserted by the build.** The five surviving witnesses (`4faf49b7…`, `1798322b…`, `46bff88f…`, `8c95fcfd…`, `6506c192…`) each satisfy all three negative checks:

- no matched position retains them;
- no position logs them;
- they do not occur, in full or as a 16-hex prefix, anywhere in the eight logs.

No matched position retains any of the five surviving sets as a whole.

The K20-21 `different_set` positions are a separate case. They retain certificates that are neither primary nor surviving, with the shared input and proof.

## The 30 unmatched positions

These are the E25-05 `unsupported` positions. Each is a qualifying timed call with no retained record.

| Run | Positions | Originals | What they log |
|---|---:|---|---|
| K20-20 | 5 | 02583, 02807, 02871, 02895, 02903 (one each, arm v7k25) | the nested input `$.exit.last_event.sha256`, equal to the source; no witness |
| T19-23 | 25 | the same five (calls `_0` to `_4` each) | no digest |

**Only 02807, among the five originals here, has unmatched positions: 6** (K20-20 ×1, T19-23 ×5). None of the unmatched positions logs a witness digest, so none can be tied to either 02807 model from the log alone.

## Scope of the negative claims

**What is shown.** No timing record **used here** attaches a time to any of the five surviving answers. These records are the 282 qualifying positions of the eight logs and the retained records of the 252 matched ones. The same holds for the raw bytes of those eight logs. Each surviving answer keeps the verdict; it does not inherit the chosen call's time.

**What is not shown.**

- **Unmatched calls.** For 02807, six qualifying calls have no retained record and log no witness. The K20-20 call is tagged `v7k25`, the primary's arm. The five T19-23 calls do not name a witness at all. The logs therefore cannot exclude that one of them produced the `46bff88f…` model.
- **Non-qualifying rows.** The eight logs contain other rows that are not among the 282 positions, for example two K20-20 rows that name 02582's input. The byte check found no surviving witness in them, but such rows carry no qualifying timing either way.
- **Other runs.** The surviving answers were produced in Y20-18, the Dec 14 review, S19-07 and T19-24-R19-08. Those runs are not among the eight timing logs, and any times they recorded were not read or used here. This task makes no claim about them.
- **No new measurements.** Nothing was timed or rerun. The statement concerns historical records only.

## Limits

- **Exact digests and their 16-hex prefixes only.** A log that named a witness in some other form would not be found by the byte check.
- **No new runs.** No producer, solver or answer verifier was run.

Reproduce from the repository root: `python3 -B -m experiments.claude_g26_05_alternate_timings`.
