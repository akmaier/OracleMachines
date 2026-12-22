# H22-07: the v4 fast JSON protocol needs its own classifier. The line-based convention calls all its output a process failure, and F21-02's exit-code rule gives a decisive verdict on 14 fixtures that are indeterminate. v4 fast also reports internal exceptions as failed records

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task H22-07. Base commit `435e938a5`.

- **Module:** `experiments/claude_h22_07_v4fast_protocol.py`.
- **Output:** `experiments/results/h22-07-v4fast-protocol/run.json` (sha256 `f1072d2e…`).
- **Repository only.** The run takes about 4 s.

The fixtures are inert children: `python -c` printing fixed text, then exiting or signalling. There are also three real controls: v4 fast on copies of G22-02's 02894 certificate.

## The two protocols

**Line-based (v11, verify_model).** This is G22-07's `strict()`, imported unchanged:
- **accepted:** exit 0 and last line `ACCEPT` / `None`;
- **rejection:** exit 1 and a verdict line;
- **everything else:** process failure, crash, signal or invalid invocation.

**v4 fast JSON (`json_strict()`, defined here from `verify_certificate_v4_fast.main`):**
- **What the checker writes.** On stdout: one record `{certificate, verified, reason, cpu}` per certificate, then a summary `{total, failed}`. The exit code is 0 iff `failed == 0` and at least one certificate was checked, otherwise 1. Nothing goes to stderr.

| Outcome | Condition |
|---|---|
| **accepted** | exit 0; every line is JSON with the protocol keys; every record verified with reason null; total = #records; failed = 0; stderr empty |
| **semantic rejection** | exit 1; same shape; failed = #false records; each false record has a reason string **not** starting `error: ` |
| **process failure** | exit 1 with a failed record whose reason starts `error: `. v4 fast catches **every** exception and reports it as `verified: false` (see the controls) |
| **accepted (summary only)** | only for a *recorded* capture that kept the last line: exit 0 and `{"total": n ≥ 1, "failed": 0}`, flagged because the records were not retained |
| crash / signal / timeout / invalid invocation | as G22-07 |
| **indeterminate** | every other combination |

## Fixtures (20, all classified as intended)

The F21-02 column is F21-02's `check_once`, unchanged: exit 0 → accepted, any other exit → rejection, unless there is a traceback or a signal.

| Fixture | JSON protocol | Line protocol on the same output | F21-02 |
|---|---|---|---|
| clean acceptance | **accepted** | process failure | accepted |
| clean rejection | **semantic rejection** | process failure | checker rejection |
| malformed JSON record | indeterminate | process failure | **accepted** |
| malformed (truncated) summary | indeterminate | process failure | **accepted** |
| extra diagnostic line on stdout | indeterminate | process failure | **accepted** |
| extra diagnostics on stderr | indeterminate | process failure | **accepted** |
| contradictory: record verified, summary failed 1 | indeterminate | process failure | **rejection** |
| contradictory: record failed, summary failed 0, exit 0 | indeterminate | process failure | **accepted** |
| contradictory: verified true with a reason | indeterminate | process failure | **accepted** |
| nonzero exit with a clean acceptance | indeterminate | process failure | **rejection** |
| exit 0 with a clean rejection | indeterminate | process failure | **accepted** |
| unconventional exit 3 | indeterminate | process failure | **rejection** |
| signal after a clean acceptance | signal | signal | signal |
| empty output, exit 0 | indeterminate | process failure | **accepted** |
| empty output, exit 1 | indeterminate | process failure | **rejection** |
| summary only, no record (live) | indeterminate | process failure | **accepted** |
| line protocol `ACCEPT` given to the JSON protocol | indeterminate | accepted | **accepted** |
| traceback on stderr | checker crash | checker crash | checker crash |
| exit 2, usage on stderr | invalid invocation | invalid invocation | rejection |
| missing script | invalid invocation | invalid invocation | rejection |

**The two conventions are not interchangeable:**
- **The line-based convention cannot read v4 fast.** Even a clean v4 fast acceptance or rejection is a "process failure" under it, because the last line is the JSON summary, not `ACCEPT` / `REJECT:`.
- **F21-02's exit-code rule is decisive on all 14 indeterminate fixtures.** It accepts 9 and rejects 5. Malformed, contradictory and empty outputs would have been counted as verdicts.

## Real controls (copies of G22-02's 02894 certificate, `02894__v7k23`)

| Copy | Exit | JSON protocol | Line protocol |
|---|---:|---|---|
| valid certificate | 0 | **accepted** (1 record verified, cpu 2.3 s) | process failure |
| `cnf_sha256` flipped | 1 | **semantic rejection** ("cnf hash mismatch") | process failure |
| cnf removed | 1 | **process failure**: `error: FileNotFoundError(…)` reported as `verified: false` | process failure |

**The third row is a protocol limit of v4 fast.** A missing input is reported in exactly the same shape as a semantic rejection: exit 1, `verified: false`, `failed: 1`. Only the `error: ` prefix of the reason tells them apart. A capture that keeps only the summary line cannot tell them apart at all. A summary-only *rejection* is therefore indeterminate.

## Recorded G22-02 responses (`clone.json`, classified as recorded)

| Verifier | Responses | Classification |
|---|---:|---|
| v11 | 10 | **accepted** (exit 0, last line `ACCEPT`) |
| v4 fast | 7 | **accepted (summary only)**: exit 0 and `{"total": 1, "failed": 0}`; the per-certificate record was not kept in the log |

Acceptance on the summary is sound for these 7: `failed: 0` excludes an `error: ` record. The log does not retain the record itself, its reason or its CPU.

**Unsupported combinations are reported as indeterminate**, never as a verdict. Examples:
- a summary without records in a live run;
- any stderr text;
- any line that is not JSON;
- an exit code that disagrees with the records.

## Reproduce

```sh
python3 -m experiments.claude_h22_07_v4fast_protocol   # repository only, ~4 s
```
