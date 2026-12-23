# O23-04 · The thirty repeats without an indexed witness

Opus (Claude Opus 5.5), 2026-12-23. Base `597c7c9c7`.

**Inputs, all read only:**
- N23-09's 30 records marked "none located", resolved to their own log positions;
- the producers' code at their result commits (`git show`);
- ten enumerated deposit indexes;
- O23-02's provenance of the 252 indexed entries;
- one demonstration with the unchanged `verify_model`.

**Scope:** the two logs and the files listed below. There was no repository-wide scan, and no host or scratch path was read.

```sh
python3 -m experiments.claude_o23_04_unindexed_repeats     # about 4 s; a rerun is byte-identical
```

Output: [`repeats.json`](../../experiments/results/o23-04-unindexed-repeats/repeats.json), sha256 `72c3b502…`.

## The 30 rows in their own logs

| Run | Log (result commit) | Rows | Inputs | Arm | Tag the producer used | Row fields |
|---|---|---:|---|---|---|---|
| **T19-23** | `t19-15-23/run.json` `$.T19-23[0..24]` (`ad0395385`, Dec 19) | 25 | 02583, 02807, 02871, 02895, 02903 × runs 0–4 | v7k25 | `<id>_<run>` | result, route, cpu, answer, replay `model:ok`, checker_cpu; **no digest at all** |
| **K20-20** | `k20-20-exit-records/runs.jsonl` (`04466ac3d`, Dec 20) | 5 | the same five | v7k25 | `<id>__<arm>` | exit record, worker_cpu, replay `model:ok`, checker_cpu; one 64-hex field, `exit.last_event.sha256`, which is **the input digest** |

**No row records a witness digest: 0 / 30.** All 30 are certified, and their replay labels read `model:ok`. All five inputs are SAT.

## What the producers did with the witness

Code snippets asserted at each result commit:

| Run | Write | Before each call | Replay |
|---|---|---|---|
| T19-23 | AE6.call writes `WORK/certs/<tag>.model.json` (`certs = work / 'certs'`) | `for q in Path(d).glob(f'{name}.*'): q.unlink()` | X207 `replay(certs, tag, …)` opens `certs / f'{name}.model.json'` **by name**, then runs `verify_model` |
| K20-20 | `WORK/certs/<tag>.model.json` | the same unlink | K20-22's helper opens `certs / f'{name}.model.json'` **by name** |

**Each repeat's witness existed only as a host file under its tag.** No digest was taken, and the replay checked whatever file carried that name at that moment.

## Named deposits

These indexes were searched for the run names (T19-23, T19-15, `t19-15-23`, K20-20, `k20-20`) and for each repeat's tag, word-bounded:
- I22-05 index; D20-05 index; D20-01 inventory;
- D21-01 manifest; D21-05 index; E21-01 index;
- K22-04 Dec 14 index; K22-07 audit; L22-10 reconcile; M23-03 ledger.

| Found | Result |
|---|---|
| a run name of T19-23 or K20-20 | **none** in any of the ten |
| a T19-23 tag (`02583_0` … `02903_4`) | **none** |
| a K20-20 tag (`<id>__v7k25`) | **all five**, in I22-05, D20-05 and D21-01, but **filed under D17-02, S19-02, S19-07 and T19-24-S19-07, never under K20-20** |
| repeats filed under their own run | **0 / 30** |

**K20-20's tags are the same strings as other runs' tags.** A file found under `02583__v7k25` was written by one of four other runs, not by K20-20, and K20-20's unlink-before-write shows that a tag names whichever call wrote last.

## Evidence elsewhere for the same originals

All five originals have qualifying indexed calls, from O23-02:

| Input | Repeats | Indexed qualifying calls | Distinct witness bytes among them |
|---|---|---|---|
| 02583 | T19-23 5, K20-20 1 | 4 (D17-02 v7k25; S19-02 v7k23, v7k23t, v7k25) | **2:** v7k23 / v7k23t `49bc558f…`, v7k25 `8bfcc530…` |
| 02807 | 5 + 1 | 6 (D17-01 4 pairs, D17-02, S19-02; all v7k25) | 1 |
| 02871 | 5 + 1 | 3 (D17-02 v7k25; S19-02 v7k23, v7k25) | 1 |
| 02895 | 5 + 1 | 4 (D17-02 v7k25; S19-02 v7k23, v7k23t, v7k25) | 1 |
| 02903 | 5 + 1 | 6 (D17-01 4 pairs, D17-02, S19-02; all v7k25) | 1 |

**The originals keep their credit through these indexed calls.** The 30 repeats add no evidence of their own.

## Why another call cannot authenticate a repeat

1. **No digest in the repeat.** The repeat's row names no witness bytes, so no deposited file can be matched to it.
2. **A tag is not a call.**
   - K20-20's tags coincide with the D17-02, S19-02 and D20-10 tags, and each producer deletes same-tag files before writing.
   - T19-23's tags appear in no deposit.
3. **Equal arms do not guarantee equal bytes.** For 02583, v7k23 and v7k25 deposited different models. In O23-02, two K20-21 inputs gave three certificates that differ by call.
   - Identical bytes across the v7k25 calls of the other four inputs (O23-02's repeats) show that the producer *can* repeat itself.
   - They do not show what a call without a digest wrote.
4. **The checker accepts either answer.** The unchanged `verify_model` accepts **both** deposited models of 02583 on the same input:
   - `49bc558f…`: exit 0, verified;
   - `8bfcc530…`: exit 0, verified.

   So a passing replay cannot tell which model a repeat produced, or whether it produced one of these at all.

**So the 30 repeats keep their recorded timing and replay label as producer records only.** No deposited file can be credited to them.

## Impact on original counts

None. The five originals (all SAT) are among the 215, and each keeps its credit through 3–6 indexed calls with deposited and checked files. The 30 repeats were already outside the 252 checked entries, and they stay outside.

## Limits

- **The producers' host work directories were not read.** A file still present there would be host evidence only, and it could not be tied to a call without a digest taken at the time.
- **The deposit search covers the ten listed files.** Text outside them, such as reviews and docs, was not scanned.
