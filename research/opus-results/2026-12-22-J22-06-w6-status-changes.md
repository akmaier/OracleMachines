# J22-06 · Evidence for each W6 status change

Opus (Claude Opus 5.5), 2026-12-22. Base `221c132ec`. Stored records and tracked files. Witnesses were replayed by the unchanged verifiers; no solver ran and no time was measured.

```sh
python3 -m experiments.claude_j22_06_w6_status_changes          # scan of all tracked files, about 20 min on 4 workers
python3 -m experiments.claude_j22_06_w6_status_changes verify   # witness replays, about 5 s
```

Outputs:
- [`changes.json`](../../experiments/results/j22-06-w6-status-changes/changes.json), sha256 `f483fd55…`: every trial, how its digest is bound, the scan hits, and the joins to I22-05.
- [`verify.json`](../../experiments/results/j22-06-w6-status-changes/verify.json), sha256 `fc2c8a01…`: the witness replays.

**Ledgers.**
- **X255 and X260 W6:** `run.jsonl` holds the first trials and `replay.jsonl` the selective repeats.
- **Arm aliases** (bound per ledger by `W.ARMS.update`):
  - `v7k18a` is the ledger's candidate: `claude_x255_canon_shape_first` in X255, `claude_x260_lazy_split` in X260.
  - `v7k17` is `claude_x248_gate_slice` in both.
- **X259 is unknown.** Its W6 run was stopped after 1,120 of 3,500 sources and the partial log deleted. Its directory is absent, so it enters nothing here.

## Trials, by original digest

`run.jsonl` rows carry `bytes_sha256`, which binds them directly. `replay.jsonl` rows carry only the id, so their digest is the same ledger's `run.jsonl` row for that id (bound by id). The two ledgers give each id the same digest.

| W6 id | Name, label | X255 trials (candidate / reference) | X260 trials (candidate / reference) | What changed |
|---|---|---|---|---|
| 02403 | `sat_400_4_0`, SAT | first: timeout 10.0 / timeout 10.0 | first: timeout 10.0 / **certified 0.79**; repeats: 0.767 / 0.776, 0.755 / 0.768 | reference: timeout → certified (both rules) |
| 02871 | `wphp_order_sat_4_64`, SAT | first: timeout 10.0 / timeout 10.0 | first: certified 8.399 / **certified 8.378** (concordant, no repeat) | both arms: timeout → certified |
| 02535 | `wphp_subset_sat_5_4`, SAT | first: certified 9.92 / **certified 10.014** | first: certified 9.683 / certified 9.689 | none under the recorded rule; under a strict 10.0 s cutoff the X255 reference drops out |
| 02798 | `wphp_bubble_3_64`, UNSAT | first: timeout / certified 8.857; repeats: timeout / 8.25, timeout / 8.061 | first: certified 8.485 / certified 8.103 | candidate: timeout ×3 → certified |
| 02804 | `wphp_bubble_4_32`, UNSAT | first: timeout / certified 3.982; repeats: timeout / 3.622, timeout / 3.607 | first: certified 3.723 / certified 3.623 | candidate: timeout ×3 → certified |

The worker CPU readings are as recorded. No receipt has a checker-time field: `check_cpu`, `checker_cpu`, `verify_cpu`, `replay_cpu` and `replay` are absent from all 32 trial receipts. W6 receipts carry the worker's `answer` but no replay string.

## Retained witnesses

H22-04's scanner (`scan_file`, unchanged) was run over all 101,113 tracked files, with its wanted set replaced by the five digests. There were 0 scan errors. Each witness found was joined to I22-05's index and then replayed with the input's retained source bytes.

| W6 id | Source bytes retained | Witnesses found | Producer (from the record) | Replay | Bound to an X255 / X260 W6 trial |
|---|---|---|---|---|---|
| 02403 | `cnf-opus-dec14-review/source-witnesses.tar.gz!02403.cnf` | 1 model, `…!02403__v7k.model.json` (`700dfe17…`), **not in I22-05's index** | The Dec 14 review's `v7k` replay: `w6-audit.json` `selected_replay` gives `checked_artifact_sha256 = 700dfe17…`, worker 4.848 s, route `probsat` | **accepted** (`verify_model`) | no |
| 02871 | `d21-01-deposit/objects.tar.gz!e1087bfa…` | 2 models, `8b5e9a44…` and `c5d59594…` | I22-05: D17-02 / S19-02 / S19-07 / T19-24 `v7k25` and S19-07 / T19-24 `v7k27` | **both accepted** | no |
| 02535 | **none** | none | n/a | n/a | n/a |
| 02798 | `w44-bubble-proof/certs/bubble_3_64.cnf` | 2 certificates: `86e70cb9…` (deposit) and `w44-bubble-proof/certs/bubble_3_64.cert.json` (`69fb0897…`, **not in I22-05's index**) | I22-05: S19-02 `v7k23`, `v7k23t` (success) and `v7k25` (timeout artifact); the W44 one from W44's bubble certificate (commit `7a894ad9d`) | **both accepted** (v11 `ACCEPT`) | no |
| 02804 | **none** | none | n/a | n/a | n/a |

Mentions: 19–42 tracked files name each digest (listed in `changes.json`). None of them is a witness file.

## What the records establish

- **The status changes are worker records only.**
  - For 02535 and 02804, this scan found neither a witness nor the source bytes in the supported layouts.
  - For 02403, 02871 and 02798, the retained witnesses are valid (all five replays accepted). Each comes from another run: the Dec 14 review's `v7k`; S19 / D17 / T19 `v7k23` / `v7k25` / `v7k27`; or W44.
  - None is bound to an X255 or X260 W6 trial or to their candidates `v7k22c` / `v7k22e` / `v7k22g`.
- **No checker time exists for any of these trials.** The only time is the worker CPU of the X255 / X260 receipts. The 02403 witness has a worker time from its own Dec 14 trial (4.848 s), which is not X255's or X260's.
- **The two reference changes (02403, 02871) cannot be separated by the records.** 02403's reference timed out at 10.0 s in X255 and certified in 0.79 s in X260, and X260 repeated the result twice. 02871 changed on both arms at once. These records hold nothing (load, seed or environment) that tells these outcomes apart.
- **02535 differs only under a strict cutoff.** X255's reference reading of 10.014 s is above the 10 s cap.

## Limits

- **Tracked files only.** The X255 and X260 W6 harness wrote its certificates to a scratch work directory. The five retained witnesses have other recorded origins. The [review](2026-12-22-afternoon-review.md) found no link from any of them to an individual X255 or X260 call. Filename matching alone cannot establish that link.
- **X259 is unknown.** Its W6 run stays unknown.
- **Witness replays are not timings.** The replays record accept or reject only.
