# E25-08 — Guide to the verified companion files

Task (todo.md E25-08): one short guide for replay, recovery and reading the timing companion. Verify its commands and relative links from a tracked checkout. Include the two extra loss pairs, the AS9 and X251 gaps and the limits of the parent audit. Do not copy payloads or revise historical counts.

The [D25-08 guide](2026-12-25-D25-08-replay-recovery-guide.md) covers the export commands. This guide describes the E25 companion files. The evening review adds two corrections from the original logs. The recorded CSV files remain unchanged.

## 1. Replay

The answer set is fixed by the [noon replay](../../experiments/results/cnf-opus-dec25-noon-review/replay_all.py): 312 checked originals (169 SAT, 143 UNSAT). Its rerun takes about 13 minutes, and the [afternoon review](2026-12-25-afternoon-review.md) gives the command. These replays use only the 41 deposits named by the C25-07 manifest, listed in D25-02's `replay_files.txt` (59 files).

## 2. Recovery

| Question | File | Report |
|---|---|---|
| Which files make up the two-deposit option, with each member? | `e25-01-backup-index/deposits.tsv` (43 rows), `members.tsv` (1,286) | [E25-01](2026-12-25-E25-01-backup-index.md) |
| Which of the 103 recovery files are payloads, and which support reproduction? | `e25-01-backup-index/support.tsv` (103 files + 9 history references) | [E25-01](2026-12-25-E25-01-backup-index.md) |
| What do the two archive files outside the option still protect? | `e25-02-extra-losses/extra_losses.json` | [E25-02](2026-12-25-E25-02-extra-losses.md) |
| Do G22-11's four replacements replay? | `e25-03-g22-11-pairs/pairs.json` | [E25-03](2026-12-25-E25-03-g22-11-pairs.md) |
| What about the one single-copy answer? | `e25-04-single-copy-02780/single_copy.json` | [E25-04](2026-12-25-E25-04-single-copy-02780.md) |
| Is a copy the same export? | `e25-07-portable-identity/identity.json` and the check in `check.json` | [E25-07](2026-12-25-E25-07-portable-identity.md) |

**The option.** The option is the 41 export deposits plus D21-05 and G22-11. Against single-file loss it keeps:

- 204 selected answers;
- 207 when any checked answer may be used;
- a worst single loss of 37.

It has 118 loss pairs, against 116 for the full 45-deposit archive.

**The two extra loss pairs** come from the two archive files left out of the option:

- **02807**: its selected model `…_v7k25.model.json.gz` has a single copy. In the archive, the `_v7k23` model (S19-07 call `02807__v7k27`) is a second accepted set.
- **random3__200_2**: its cnf is backed up only by the copy in G22-01 `focus-sources.tar.gz`.

Both recover from the archive copies and pass the original checkers. Neither survives the loss of its other critical file: the cnf for 02807, the proof for random3__200_2.

**Single copy.** 02780 is accepted by v11 from its single copy in the K20-22 y2018 bundle. It has no alternate set and no other copy.

**Copies.** The E25-07 check compares a checkout with `identity.json` and treats Python paths, cache directories and messages as diagnostics. A copy of the 103 files without git history differs only in the nine history references.

## 3. Reading the timing companion

[`timing_companion.csv`](../../experiments/results/e25-05-timing-companion/timing_companion.csv) has one row per timed original (215):

- the selected receipt;
- one matched qualifying position, `match`;
- the number of the original's positions in each class.

| `match` / class | Meaning | Positions | Matches |
|---|---|---:|---:|
| `exact` | same run and producer tag as the receipt, same role digests | 213 | 213 |
| `same_run_tag` | same run, another tag, same digests | 18 | 0 |
| `other_run_bytes` | another run, equal bytes | 15 | 2 (02582, 02830) |
| `different_set` | verified, other digests; never a match | 6 | — |
| `unsupported` | no verified record with that identity; never a match | 30 | — |

**How to read a row:**

- `match_final_cpu` is the clock field C25-05 uses for that log (`cpu`, or `worker_cpu` for D17-02, S19-02 and K20-20).
- `match_total_cpu` copies the literal `total_cpu` field, present for nine of the 215 chosen calls. Another 203 chosen calls use `total`, which appears in `fields.csv` as `exec_total`. The last three have only the component readings. Keep the 199 pooled readings separate from individual measurements.
- Time belongs to the run at `match_position`. It never moves to the receipt's run.
- For 02582 and 02830, the D17-02 receipt calls took 12.156 s and 11.923 s in total. The S19-02 calls that produced equal bytes took 8.317 s and 8.547 s. The companion credits only the S19-02 calls.

**The fields behind each position** are in [`fields.csv`](../../experiments/results/e25-06-exit-witness/fields.csv), read from the eight original logs.

- `exec_*` columns hold what the run wrote at execution.
- `later_*` columns hold the verified record retained later.
- Twelve positions log a witness digest. Another 240 positions have a matching archived record but no logged witness digest. These include nine with a top-level input digest and 199 pooled K20-22 readings.
- The other 30 have no matching archived record. Five of them have a clean exit and an input digest in `exit.last_event.sha256`. E25-06 reads only the top-level input field. The nested digest identifies the CNF and leaves the model unconfirmed.
- Across all 282 positions, 37 rows use `total_cpu`, 211 use `total` and 34 give only the component readings.

## 4. Known gaps

| Gap | Where |
|---|---|
| X251: 22 of the 41 misses (8 SAT, 14 UNSAT) have no manifest entry and no deposited input. 19 match exact manifest entries (12 timed, 5 other, 2 timeout-only). | [D25-07](2026-12-25-D25-07-unverified-cases.md) |
| AS9: twelve manifest entries, ten with 60 certified calls, but no input or witness bytes in any of the 45 deposits | [D25-07](2026-12-25-D25-07-unverified-cases.md) |
| 02780: single copy, recoverable only while the y2018 bundle exists | [E25-04](2026-12-25-E25-04-single-copy-02780.md) |
| The two extra loss pairs, when the option replaces the full archive | [E25-02](2026-12-25-E25-02-extra-losses.md) |

## 5. Limits of the parent audit

These limits come from the [afternoon review](2026-12-25-afternoon-review.md), and the E25 files keep them:

- **Single omissions only.** Losses are counted one file at a time, and assume the prior receipts are available.
- **History.** The timing reconciliation needs nine historical git blobs. The 103 files alone support only the availability comparison.
- **Pooled readings.** The 199 K20-22 pooled readings remain unattributable to individual calls.
- **Later identity.** Earlier evidence may identify files only through later deposits.
- **No isolation claim.** The export was sufficient for replay, but parent observation does not establish child-process isolation (D25-05). Interpreter paths and bytecode caches vary by host.

## 6. Commands

Run from the root of a tracked checkout. Each script rewrites its own output, and `git status` must then show no change.

```sh
set -e
for m in e25_01_backup_index e25_02_extra_losses e25_03_g22_11_pairs e25_04_single_copy_02780 \
         e25_05_timing_companion e25_06_exit_witness e25_07_portable_identity; do
  python3 -m experiments.claude_$m > /dev/null
done
git status --porcelain -- experiments/results/e25-01-backup-index experiments/results/e25-02-extra-losses \
  experiments/results/e25-03-g22-11-pairs experiments/results/e25-04-single-copy-02780 \
  experiments/results/e25-05-timing-companion experiments/results/e25-06-exit-witness \
  experiments/results/e25-07-portable-identity
```

The run took about 8 minutes here, most of it E25-07's checker reruns, and prints nothing when every output is unchanged.

## File digests

| File | sha256 |
|---|---|
| `experiments/results/e25-01-backup-index/deposits.tsv` | `d3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82` |
| `experiments/results/e25-01-backup-index/members.tsv` | `9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483` |
| `experiments/results/e25-01-backup-index/support.tsv` | `0ca079c4f6df97f2953188a264d02b71d8eec0647b835cb0c6245ecfc82a8c56` |
| `experiments/results/e25-01-backup-index/index.json` | `3991990f58346ebc4b97e6911ba0968e7987be130c7ab7601546d0a8c4b2cfe8` |
| `experiments/results/e25-02-extra-losses/extra_losses.json` | `01a23740aea05890e858bf95a72f04f6849d606ea3b04b82554eeb8f7615c089` |
| `experiments/results/e25-03-g22-11-pairs/pairs.json` | `8ae990703d292876f1151ab2b259e7421473425429b115e51e73826a8859f9c3` |
| `experiments/results/e25-04-single-copy-02780/single_copy.json` | `60cb143c8abb1b9100db245221d9aa3f26298dc8364c4d40c407733bbf3a83ba` |
| `experiments/results/e25-05-timing-companion/timing_companion.csv` | `00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58` |
| `experiments/results/e25-05-timing-companion/positions.csv` | `44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc` |
| `experiments/results/e25-05-timing-companion/companion.json` | `a3ae9f58f044a3690b4427cbf0380ab5342138980d31a29aa365108e57a74e32` |
| `experiments/results/e25-06-exit-witness/fields.csv` | `4fabb9d31d35fa527154bfa05bcee414d987d707ed05e2bec5fcc6feda3e6e78` |
| `experiments/results/e25-06-exit-witness/exit_witness.json` | `ec0999c8d10b83e4db0d2c9f3c758f7681cc0992f5ac053d5eefd74afe39bfbc` |
| `experiments/results/e25-07-portable-identity/identity.json` | `f9c5cea4e94cd53b8dd0e92df5e3e0478da0f30553293f3f6d683e6098414114` |
| `experiments/results/e25-07-portable-identity/partition.json` | `fbd6fc81305a113c6ad3755a311b323362feea44302d7934c3d96db226c190c7` |
| `experiments/results/e25-07-portable-identity/check.json` | `572b5a637e1b48c2ac266a88c5d15bdef22c8e28feffe197b5df15c081d5b19f` |
| `experiments/results/d25-02-recovery-export/replay_files.txt` | `d8afe0f705260adda3147aa60aa35198b822721f713b7ebea309f3b9b9907c81` |
| `experiments/results/d25-02-recovery-export/recovery_files.txt` | `334c94622b0d33a129aba92c97b2e6d2bf3480b43284833e25737174b5d5913d` |
| `experiments/results/d25-07-unverified-cases/unverified_cases.json` | `2f47a44bc23f22c8bd48a085380c36588fcde44c8bfc33e4174fa06700579e06` |
| `experiments/results/cnf-opus-dec25-afternoon-review/audit.json` | `03e152615a90db92f6a9176d17f4b9a652a1a5f265359df189d110381e7061ca` |

[`experiments/claude_e25_08_guide_check.py`](../../experiments/claude_e25_08_guide_check.py) checks every relative link and digest above and compares selected output counts to fixed expectations. It runs the command block in a detached checkout of HEAD. The evening review checks the additional fields in the raw logs separately. The guide checker does not parse prose.
