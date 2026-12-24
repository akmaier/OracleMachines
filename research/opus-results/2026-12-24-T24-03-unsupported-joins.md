# T24-03 — The 30 unsupported joins against genuine duplicates

Task (todo.md T24-03): for each of the five affected inputs, check which of the four other-batch references are copies, distinct checks or independent productions. Trace each to its earliest deposit. Retain uncertainty when several calls could have written the same bytes. Include 02156 as a contrasting case.

Script: `experiments/claude_t24_03_unsupported_joins.py`. Output: `experiments/results/t24-03-unsupported-joins/joins.json` (sha256 `f187396b…`, identical on rerun).

**Inputs, all read only:**

- T24-02's table and I22-05's index, both pinned;
- the inventories that hashed the files: D20-01 (D17-02, S19-02) and D20-10 (S19-07, and the T19-24 rerun of S19-07);
- D20-05's unit index;
- the four producing logs;
- the Dec 17 review's AG1 rows and evidence;
- D21-01's bundle;
- the work-directory code of D20-01, D20-10, T19-24, D17-02 and K20-20, with snippets asserted at their commits.

No producer, solver or checker was run.

**Verdict:**

- **All 20 references (5 inputs × 4) are independent productions.**
  - Each is its own certified worker call in its own work directory: `SCRATCH/d1702`, `SCRATCH/t1924/d1702`, `SCRATCH/s1907` and `SCRATCH/t1924/s1907`.
  - Each file was hashed by a later inventory.
  - None is a copy of another reference's file.
- **The four productions on an input wrote identical bytes.** Each input has one model digest across its four references.
- **The copying happens at the deposit.** Each input's four references point to one stored object, chosen by digest. Later replays (E21-11, one per D20-05 unit) are four checker runs on that one byte string. They are repeated checks, not four separate witnesses.
- **The same bytes also come from calls outside these four references.** For 02807 and 02903, the Dec 17 review's own AG1 call wrote them, and its evidence file is the earliest committed copy. For 02807, 02871, 02895 and 02903, other arms or D17-01 pairs wrote them as well. So a model digest names an answer, not a call.
- **The 30 timed positions get none of this.** The 25 T19-23 files and the 5 K20-20 files were never hashed or indexed. Their bytes are not inferred from the four references.

## Per input

All four references on an input carry the same model digest. "Hashed" gives the inventory commit (D20-01 Dec 20 13:56 without mtime; D20-10 Dec 20 14:05 with mtime).

| Input | Model | Reference | Producing call (log commit) | Worker CPU | File | mtime |
|---|---|---|---|---:|---|---|
| 02583 | `8bfcc530…` | D17-02 | `d17-02-budget` (Dec 19 12:06) | 3.574 | `SCRATCH/d1702/certs/02583__v7k25.model.json` | not recorded |
| | | S19-02 | `s19-02-quiet` (Dec 20 03:38) | 2.486 | `SCRATCH/t1924/d1702/certs/…` | not recorded |
| | | S19-07 | `s19-07-wphp-sat` (Dec 19 12:11) | 3.95 | `SCRATCH/s1907/certs/…` | Dec 19 12:08:31 |
| | | T19-24-S19-07 | `t19-24-quiet/s19-07` (Dec 20 03:38) | 4.142 | `SCRATCH/t1924/s1907/certs/…` | Dec 20 03:14:22 |
| 02807 | `d6cdb32c…` | D17-02 / S19-02 / S19-07 / rerun | same four logs | 4.279 / 2.988 / 4.483 / 4.273 | same four directories | — / — / Dec 19 12:08:55 / Dec 20 03:14:46 |
| 02871 | `8b5e9a44…` | same | | 4.62 / 3.277 / 4.796 / 4.693 | | — / — / 12:09:19 / 03:15:10 |
| 02895 | `dbda771e…` | same | | 4.236 / 3.024 / 4.461 / 4.206 | | — / — / 12:10:30 / 03:16:20 |
| 02903 | `5a7f5a91…` | same | | 5.196 / 3.561 / 5.355 / 4.909 | | — / — / 12:11:00 / 03:16:49 |

- Each producing row is `certified` with replay `model:ok`.
- Each recorded mtime precedes its log's commit (asserted).
- D20-10 records the T19-24 rerun as a "fresh worker call (own process, own work directory)".

**Why these are not copies.**

- D20-01's code hashes `d1702` for D17-02 and `t1924/d1702` for S19-02.
- T19-24 runs its d1702 stage with `D.main(scratch, work / 'd1702')` under its own `t1924` work directory, and its S19-07 stage with `S7.main(scratch, work / 's1907')`.
- D17-02's worker deletes `<tag>.*` before each call.
- No code in these producers copies a file between the directories.

## Deposits and later checks

| Input | Deposit used by all four references | Earliest committed bytes | Earliest committed digest |
|---|---|---|---|
| 02583 | `d21-01-deposit/objects.tar.gz!8bfcc530…` | D21-01, `e27f97f6f` Dec 21 15:40 | D20-01, Dec 20 13:56 |
| 02807 | `cnf-opus-dec17-review/evidence/1eff9688…_v7k25.model.json.gz` | Dec 17 review, `0c3546c98` Dec 17 20:07 | the same file |
| 02871 | `d21-01-deposit/objects.tar.gz!8b5e9a44…` | D21-01, Dec 21 15:40 | D20-01, Dec 20 13:56 |
| 02895 | `d21-01-deposit/objects.tar.gz!dbda771e…` | D21-01, Dec 21 15:40 | D20-01, Dec 20 13:56 |
| 02903 | `cnf-opus-dec17-review/evidence/13392f92…_v7k23.model.json.gz` | Dec 17 review, Dec 17 20:07 (`_v7k23` and `_v7k25` files, same bytes) | the same files |

- **The deposit is a copy chosen by digest.** For 02903, all four v7k25 references are served by the Dec 17 review's **v7k23** evidence file, because its bytes are the same.
- **E21-11 checks one byte string four times.** It replays every D20-05 unit, so each input's one byte string is checked four times. These are repeated checks of the same bytes, and they cannot tell the four references apart.

## The same bytes from other calls

| Input | Other indexed calls whose file has the same digest | Dec 17 review AG1 calls with the same bytes |
|---|---|---|
| 02583 | none | none |
| 02807 | D17-01 `02807_p0…p3_v7k25` (4) | v7k25 (cpu 1.09) |
| 02871 | S19-02 `02871__v7k23` | none |
| 02895 | S19-02 `02895__v7k23`, `02895__v7k23t` | none |
| 02903 | D17-01 `02903_p0…p3_v7k25` (4) | v7k23 (cpu 4.94), v7k25 (cpu 1.345) |

The solver arms reach the same model on these inputs across runs, arms and days. A matching digest therefore confirms the answer bytes, but it cannot tell which call wrote a file.

## What remains open

- **D17-02 and S19-02 files.** D20-01 recorded no mtime. Each file is the last write under its tag in its directory before Dec 20 13:56.
  - The named writers are D17-02 (Dec 19) and T19-24's d1702 stage (Dec 20).
  - K20-20 runs D17-02's driver with the same tags. It takes its work directory as an argument (`SCRATCH WORK`), and no committed record names that directory, so the records alone cannot exclude it as a later writer.
  - Any such write would have produced a certified file under the same tag. Whether its bytes would match is not recorded.
- **The 30 timed positions.**
  - The 25 T19-23 calls wrote `WORK/certs/<id>_<run>.model.json` (S24-01).
  - The 5 K20-20 calls wrote `WORK/certs/<id>__v7k25.model.json` in their own unnamed directory.
  - None of these files was hashed. Even though all other calls on these inputs agree, that agreement does not identify these files. The timed positions remain without an identified witness.

## Contrast: 02156

| Reference | Model | Deposit | Recorded |
|---|---|---|---|
| Y20-18 `02156` | `4faf49b7…` | `d21-05-y2018-deposit/objects.tar.gz!4faf49b7…` | accepted (E21-11 fresh) |
| K20-22 `02156` | `15f4905e…` | `e21-01-timer-deposit/k20-22-y2018.tar.gz!15f4905e…` | recorded success |

- **The label join is ambiguous here.** It finds two candidates with **two different** model digests. Both are own-batch productions, each in its own run's deposit.
- **The batch-and-tag join picks one.** The timed position `k20-22-replay-cpu/run.json $.y2018.rows[191]` gets the K20-22 model, `15f4905e…`.

On 02156 the ambiguity shows, because the two productions differ. On the five affected inputs it is hidden, because every production agrees. In both cases, matching on the label alone credits a timed call with a file that another call wrote.

No count changes: 30 unmatched positions, 252 matched, 282 timed.

Reproduce from the repository root: `python3 -m experiments.claude_t24_03_unsupported_joins`.
