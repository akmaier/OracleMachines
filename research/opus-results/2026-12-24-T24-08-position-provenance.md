# T24-08 — Provenance per timing position

**Evening review.** This report adds the five qualifying K20-20 events to the prior inventory. The [extended check](2026-12-24-evening-review.md) also includes four over-budget events. Two on 02830 move one more original from a table check to a digest in the producing row. The counts across the archive become 70 and 10, or 7 and 4 for the subset of timed originals. The 282 qualifying positions are unchanged.

Task (todo.md T24-08): using T24-02, 04, 06 and 07, separate what the same timed call records from the best evidence anywhere on its input. Cross-tabulate by SAT and UNSAT, serial and pooled accounting, and input evidence. Retain the 30 missing matches, 41 X251 misses, two timeout-only files and AS9 limits. Report any changed claim or unresolved link with a concrete example.

Script: `experiments/claude_t24_08_position_provenance.py`. Output: `experiments/results/t24-08-position-provenance/provenance.json` (sha256 `41eafbeb…`, identical on rerun).

**Inputs, all read only and pinned:**

- T24-02, T24-04, T24-06 and T24-07;
- R24-08, S24-03, S24-04 and the noon review, from which S24-08's per-original class is rebuilt and asserted equal to S24-08's partition;
- P24-08's serial and replay properties and its 41 misses;
- S24-08's timeout files and AS9 limits;
- the eight logs, re-read at each position, and every producer at its log's commit, with snippets asserted.

No producer, solver or checker was run.

**Verdict:**

- **Every one of the 282 positions has some call-level input evidence.** Only the 25 T19-23 positions are as weak as the intended path alone.

  | Call-level input evidence | Positions |
  |---|---:|
  | digest in the call's own row | 14 |
  | pre-call table and check | 44 |
  | the worker's digest inside its per-call witness, measured later | 199 |
  | intended path only | 25 |
- **Witness evidence at the call is thinner.**

  | Call-level witness evidence | Positions |
  |---|---:|
  | digest written at execution | 12 (6 complete models; 6 certificates without their proof) |
  | per-call file first hashed after the call | 240 |
  | none | 30 |
- **One new finding moves three originals.** The five K20-20 rows keep the worker's final event, and that event reports the source `sha256`. With it, three originals (02583, 02871 and 02895) move from "table + check" to "input digest in the producing row". S24-08's partition becomes 69 / 11 instead of 66 / 14 among the 312, and 6 / 5 instead of 3 / 8 among the 215 timed. All totals are unchanged.
- **The other per-position facts sharpen earlier wording without moving a count:**
  - For the 199 K20-22 positions, the worker hashed the bytes it solved into the witness (T24-04).
  - The 282 positions are all individually keyed (T24-01, T24-02).
  - The D17-02 and S19-02 positions rest on a pre-call AG1 check rather than a row digest (T24-06).

## What the same call records

| Batch | Positions | Input evidence at the call | Where | Witness evidence at the call | Timing |
|---|---:|---|---|---|---|
| D17-01 | 8 | digest in own row (also checked before the run) | `$.sha256` written by the driver | per-call file hashed after the call | serial |
| R19-02 | 1 | digest in own row | `$.sha256` | per-call file hashed after the call | serial |
| K20-20 | 5 | digest in own row; AG1 check before the call | `$.exit.last_event.sha256`, the worker's `say(final=…, sha256=h)` kept by the driver | **none** | serial |
| D17-02 | 5 | pre-call table and check (AG1) | driver `assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']` | per-call file hashed after the call | serial |
| S19-02 | 27 | pre-call table and check (AG1), via T19-24 | same driver | per-call file hashed after the call | serial |
| K20-21 | 12 | pre-call table and check (R19-08 manifest) | `assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256'], m['name']` | digest written at execution (`r['witness_sha256'] = h`): 6 complete, 6 certificates without the proof | serial |
| K20-22 | 199 | worker digest in its witness, measured later | `cnf_sha256` written by the worker; file first hashed by E21-01 on Dec 21 | per-call file hashed after the call | **pooled** (`ThreadPoolExecutor(3)`) |
| T19-23 | 25 | intended path only | `scratch / 'w6' / 'src' / f'{i}.cnf'`; no hash; file not kept | **none** | serial |

## Cross-tables (positions; SAT / UNSAT)

| Timing \| input at the call | Total | SAT | UNSAT |
|---|---:|---:|---:|
| serial \| digest in own row | 14 | 14 | 0 |
| serial \| pre-call table and check | 44 | 24 | 20 |
| serial \| intended path only | 25 | 25 | 0 |
| pooled \| worker digest in its witness, measured later | 199 | 114 | 85 |
| **Total** | **282** | **177** | **105** |

| Input at the call \| witness at the call | Total | SAT | UNSAT |
|---|---:|---:|---:|
| digest in own row \| per-call file hashed after | 9 | 9 | 0 |
| digest in own row \| none (K20-20) | 5 | 5 | 0 |
| pre-call table and check \| digest at execution, complete | 6 | 6 | 0 |
| pre-call table and check \| digest at execution, certificate without proof | 6 | 0 | 6 |
| pre-call table and check \| per-call file hashed after | 32 | 18 | 14 |
| worker digest in witness \| per-call file hashed after | 199 | 114 | 85 |
| intended path only \| none (T19-23) | 25 | 25 | 0 |

**Replay:** 252 replayed (147 / 105), 30 not replayed (the 30 without a witness).

## The call against the best evidence on its input

The rows below give the input evidence at the call against the original's class in S24-08 (best anywhere, before the K20-20 change).

| Call records | Original's class (S24-08) | Positions | What this means |
|---|---|---:|---|
| intended path only | input digest: producing row | 10 | the input is named by digest in **other** calls' rows (D17-01); this call names it only by path |
| intended path only | table + check | 15 | the same, through other calls' pre-call checks |
| digest in own row | input digest: producing row | 11 | the call itself matches the best label |
| digest in own row | table + check | 3 | **the call is stronger than its original's label** (K20-20, below) |
| pre-call table and check | witness digest, every file identified | 8 | the witness is named by other calls, or by this K20-21 call's own digest |
| pre-call table and check | witness digest, not every file | 6 | K20-21 certificates without their proof |
| pre-call table and check | input digest: producing row | 4 | T24-06: D17-02 and S19-02 on 02807 and 02903 |
| pre-call table and check | table + check | 26 | the call matches its label |
| worker digest in witness | table only (W6 id, driver did not hash) | 199 | **the call is stronger than its original's label** (T24-04) |

Counting each original once, by its strongest call-level input evidence:

| Strongest call-level input evidence | Originals | SAT | UNSAT |
|---|---:|---:|---:|
| digest in own row | 6 | 6 | 0 |
| pre-call table and check | 10 | 3 | 7 |
| worker digest in witness | 199 | 114 | 85 |
| **Total** | **215** | **123** | **92** |

None of the 215 rests on the intended path alone. Each T19-23 input also has another timed call with stronger evidence.

## Changed claims

| Earlier claim | Now | n | Example |
|---|---|---:|---|
| P24-08 and S24-08 class the K20-20 rows only by witness ("no witness identified") | Each K20-20 row keeps the worker's final event, which reports `sha256` equal to the source. The driver also asserted the file against AG1 before the call. The witness is still unidentified. | 5 | `k20-20-exit-records/runs.jsonl line 10 $` |
| S24-08: 66 originals "input digest in the producing row", 14 "table + check" (timed: 3 and 8) | 02583, 02871 and 02895 move up through their K20-20 rows: **69 and 11** (timed: **6 and 5**). All other classes and both totals are unchanged. | 3 | `… line 10 $` (02583), `line 28 $` (02871), `line 31 $` (02895) |
| S24-08: 199 timed originals have their input only via a W6 id, "file opened by name, not hashed" | True of the driver. The worker hashed the bytes it solved, and all 199 per-call witnesses carry that digest, equal to W6 (first measured Dec 21). | 199 | `k20-22-replay-cpu/run.json $.y2018.rows[191]` (02156) |
| Noon review and S24-08: 262 timing keys | 282 positions, each keyed by (batch, producer tag) | 282 | `t19-15-23/run.json $.T19-23[0]`, tag `02583_0` |
| Per-original "input digest in the producing row" read as true of every timed call | The D17-02 and S19-02 positions rest on a pre-call AG1 check. Four of them are on originals labelled by D17-01 rows. | 32 | `s19-02-quiet/runs.jsonl line 32 $` (02903) |

## Unresolved links

| Link | n | Example | Row |
|---|---:|---|---|
| No witness identified for the call: no retained file, no own-batch reference | 30 (T19-23 25, K20-20 5) | `t19-15-23/run.json $.T19-23[0]`; `k20-20-exit-records/runs.jsonl line 10 $` | S24-01, T24-03 |
| Input fixed only by the intended path | 25 | `t19-15-23/run.json $.T19-23[0]` | S24-01, T24-01 |
| Witness digest first measured after the call | 240 | `k20-22-replay-cpu/run.json $.y2018.rows[175]` (02780, certificate `a5b4f0a7…`, E21-01 Dec 21) | T24-04, T24-07 |
| Certificate digest written at execution, separate proof not digested | 6 | `k20-21-r1908-fresh/run.json $.rows[11]` | P24-01 |
| Pooled timing: three calls at a time, so no serial checker CPU | 199 | `k20-22-replay-cpu/run.json $.y2018.rows[0]` | P24-08 |
| K20-20's work directory is an unnamed argument, so the last writer of the D20-01 files under its tags is not fully pinned | 5 | `k20-20-exit-records/runs.jsonl line 10 $` | T24-03 |

## Retained

| Item | Status |
|---|---|
| 30 positions without a match | kept with `witness: none`: T19-23 25, K20-20 5 |
| 41 X251 misses | P24-08 categories: 12 qualifying timing (in the 215), 5 other completed evidence, 2 files only after timeouts, 22 unavailable. The 12 timed inputs hold **71** of the 282 positions: 14 with a digest in the own row, 32 with a pre-call check, 25 with the intended path only (the T19-23 inputs). |
| Two timeout-only files | `02498__v7k23`, `02498__v7k23t`, `02498__v7k25`, `02902__v7k23`. Neither input is among the 282 positions. |
| AS9 limits | T19-15 contains all 72 AS9 calls within the eight logs. The 60 successes and 12 timeouts lie outside the 282 qualifying positions. No AS9 input receives replay credit. [December 25 review](2026-12-25-midnight-review.md) |

**Counts:** 282 positions (177 SAT, 105 UNSAT), 215 timed originals (123 / 92) and 312 checked originals are unchanged. The only class change is the K20-20 move above (66 → 69 and 14 → 11; timed 3 → 6 and 8 → 5).

Reproduce from the repository root: `python3 -m experiments.claude_t24_08_position_provenance`.
