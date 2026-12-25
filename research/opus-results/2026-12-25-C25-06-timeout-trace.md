# C25-06 — Traceability of the two timeout-only answers

Task (todo.md C25-06): for 02498 and 02902, distinguish repeat references to the same bytes from distinct accepted certificates across the saved arms. Identify which files the guide requires. Show how the original timeout status travels with each link.

Script: `experiments/claude_c25_06_timeout_trace.py`, base `d5694a028`. Output: `experiments/results/c25-06-timeout-trace/trace.json` (sha256 `7ceceab7…`, identical on rerun). It holds every link of every arm, with the status field it carries and the role digests it names. All nine record files are pinned by full sha256. No producer, solver or checker is run.

## The chain

For every AJ11 arm, the script follows the tracked records in the order they were written:

| # | Link | File | Status field | 02498 (3 arms) | 02902 (v7k23) |
|---|---|---|---|---|---|
| 1 | AJ11 run row | `aj11-quiet-remainder/run.json` | `<arm>.result`, `ag1.<arm>` | `timeout` (cpu 10.0) | `timeout` (cpu 10.0) |
| 2 | F21-06 file check | `f21-06-check-files/run.json` | `result`, `class` | `timeout`, "timeout, leftover files (no credit)" | same |
| 3 | G22-02 manifest call | `g22-02-unlinked-successes/manifest.json` | `recorded`, `cls` | `timeout`, "timeout leftover (no credit)" | same |
| 4 | G22-02 bundle member | `g22-02-unlinked-successes/leftovers.tar.gz` | none (bytes only, member named by digest) | — | — |
| 5 | H22-02 crosswalk | `h22-02-crosswalk/crosswalk.json` | `status`, `timeout`; row `credit` | "timeout leftover (no credit)", `true`; "timeout only" | same |
| 6 | I22-05 reference | `i22-05-aggregate-index/index.json` | `status`, `timeout`; row `label` | same, `true`; "excluded: timeout only" | same |
| 7 | Dec 23 noon replay | `cnf-opus-dec23-noon-review/replay.json` | `timeout` | `true` (one record, call `__v7k23`) | `true` |
| 8 | U24-08 archive row | `u24-08-archive-table/archive_table.json` | `timed`, `timeout_only`, `qualifying_records` | `false`, `true`, `[]` | same |

**How the status travels:**

- The status is stated at link 1 and **restated at every record link except the bundle member** (links 2, 3, 5, 6 and 7). Each restatement keeps the same call tag and the same role digests as F21-06 (asserted).
- The bundle member (link 4) carries only bytes. Its status reaches it through the digest that links 3, 5 and 6 name.
- U24-08 turns the status into "no timing credit": `timed: false`, `timeout_only: true` and no qualifying record.
- The other AJ11 arms of 02902 (v7k23t, v7k25) timed out with no files (F21-06 "timeout, no files"). No later link names them.

## Repeat references versus distinct certificates

| | 02498 | 02902 |
|---|---|---|
| AJ11 arms, all timed out | 3 | 3 |
| Arms that left files | 3 (v7k23, v7k23t, v7k25) | 1 (v7k23) |
| References per link (F21-06, manifest, bundle, crosswalk, I22-05) | **3 each** | 1 each |
| Dec 23 noon replay records | 1 | 1 |
| **Distinct certificates** | **1**: `daf0edaa3ba91655…` (2,588,854 bytes) | **1**: `01eb01e7a30d0cbc…` (11,518,401 bytes) |
| Distinct inputs | 1: `af3c9f481e48798b…` | 1: `9b8a248a82d9f3ad…` |
| Deposited bundle members | 2 (one per digest) | 2 |

**02498.** The three arms are three references to the same bytes: the manifest names `02498__v7k23.cert.json`, `__v7k23t` and `__v7k25`, all with digest `daf0edaa…`. The bundle stores that digest once, and H22-02 records `distinct_role_sets: 1`. So 02498 has three repeat references, not three certificates.

**Accepted checks, all on the same certificate:**

| Check | 02498 | 02902 |
|---|---:|---:|
| F21-06 `replay_now: ok` | 3 | 1 |
| Verifier texts in H22-02 and I22-05 ("v11 rc 0 ACCEPT; v4_fast rc 0") | 6 | 2 |
| Dec 23 noon replay | 1 | 1 |
| B25-05 complete copy | `ACCEPT` | `ACCEPT` |

These are repeated checks of one certificate per original, not independent certificates.

## Files the guide requires

The B25-08 guide covers these answers through its §2 row "the two timeout-only answers", its trace 2 and its §6 command. All five files below are tracked and cited in the guide:

| File | Role |
|---|---|
| `experiments/results/b25-05-timeout-only/timeout_only.json` | roles, statuses and check outcomes |
| `experiments/claude_b25_05_timeout_only.py` | the command that reruns the checks (cited as `python3 -m experiments.claude_b25_05_timeout_only`) |
| `experiments/results/g22-02-unlinked-successes/leftovers.tar.gz` | the only copy of both cnfs and both certificates |
| `verifier/verify_certificate_v11.py` | the unchanged checker |
| `research/opus-results/2026-12-25-B25-05-timeout-only.md` | the report |

The timeout status itself is carried by six record files: AJ11 `run.json`, F21-06 `run.json`, the G22-02 manifest, the H22-02 crosswalk, the I22-05 index and the Dec 23 noon `replay.json`. U24-08 carries the resulting credit decision. The guide reaches these through B25-05, which pins AJ11, F21-06, G22-02, I22-05 and U24-08. H22-02 and the Dec 23 replay are reached through I22-05's `ref` and the replay inventory.

## Controls (in memory, on disposable copies of the records)

| Control | Expected | Result |
|---|---|---|
| AJ11 `02498.v7k23t.result` changed to `certified` | the trace reports the status no longer agrees | "v7k23t: status ['certified', 'timeout', 'timeout', 'timeout leftover (no credit)', …]" |
| F21-06 certificate digest of `02498__v7k25` changed | two distinct certificates, one of them unavailable | "role digests differ along the chain" and "a role is in no deposited member (unavailable)" |

## Limits

- The arms' identical bytes show that the three 02498 files are one certificate, not that three processes produced it independently.
- Both answers remain timeout-only: no AJ11 arm finished within the clock, and no link gives timing credit.

Reproduce from the repository root: `python3 -m experiments.claude_c25_06_timeout_trace`.
