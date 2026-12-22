# J22-01 · Repeat recount with arm names derived from the receipts

Opus (Claude Opus 5.5), 2026-12-22. Base `85052eceb`. Records only: no solver run, no timing.

```sh
python3 -m experiments.claude_j22_01_repeat_recount     # < 1 s; a rerun is byte-identical
```

Output: [`recount.json`](../../experiments/results/j22-01-repeat-recount/recount.json), sha256 `f9182c06…`.

This corrects [I22-09](2026-12-22-I22-09-repeat-audit.md) separately. I22-09's module and its [`repeats.json`](../../experiments/results/i22-09-repeat-audit/repeats.json) are unchanged. The original flag `candidate_arms_never_repeat_across_ledgers: true` remains there for traceability.

## What changed

I22-09 wrote the flag as a literal `True`. It never compared anything.

This recount derives every arm from the receipt row itself:
- **Arms in a row.** These are the keys whose value is a dict with a `result` field. Every row has exactly two.
- **Reference.** The reference is the one arm name common to every row of all four panel ledgers. That is derived, then checked to be `v7k22g`.
- **Candidate.** The other arm in each row.

A receipt label is only an alias. The module that ran it is read from the ledger's harness text:
- **Panels:** the label rewrite in `pair()` (`'v7k22s'` → own label, X249 module → own module).
- **W6:** the `W.ARMS.update` binding.

Repeats are counted per original digest. Panel digests come from I22-08's key map; W6 rows carry `bytes_sha256`.

## Panels (four ledgers, 978 rows)

| Kind | Count |
|---|---:|
| Rows | 978 (X255 grid 94, X255 278, X259 330, X260 276) |
| First rows | 900 (90 + 270 + 270 + 270) |
| Selective rows (`_r0`/`_r1`) | 78 (4 + 8 + 60 + 6) |
| Duplicate first rows | 0 |
| Distinct inputs | 270; 180 in three ledgers, 90 in four |
| **Repeated input** (first rows in ≥ 2 ledgers) | 270 |
| **Repeated candidate and input**, by label | **90**, all in X255 grid + X255 |
| **Repeated candidate and input**, by module | **90** (`v7k22c` = `experiments.claude_x255_canon_shape_first` in both) |
| Distinct candidate and input pairs | **810** in 900 first rows |
| Repeated reference and input (label and module) | 270 |
| **Repeated trial within one ledger** | 78 rows on 39 (ledger, input) pairs: 39 discordant first rows on 32 inputs, two follow-ups each, and no follow-ups elsewhere |

In the 90 shared grid inputs, the two X255 logs agree on every first row:
- the candidate's certified/not status agrees on 90/90;
- the reference's status agrees on 90/90.

The review's other observations are its own and are not recounted here:
- 94 candidate outcomes, including the selective repeats;
- CPU differences on 57 rows;
- one reference status change on a repeat.

These are taken up in J22-05.

**Comparison** (`comparison` in the output, all asserted):

| | I22-09 | Noon review | J22-01 |
|---|---:|---:|---:|
| Candidate never repeats across ledgers | `true` | false | **false** |
| First rows | 900 | 900 | 900 |
| Selective rows | 78 | 78 | 78 |
| Distinct candidate and input pairs | (not counted) | 810 | 810 |
| Selectively repeated inputs | (not counted) | 32 | 32 |

## W6 (X255 and X260): the labels repeat, the modules do not

Both W6 ledgers label their arms `v7k18a` / `v7k17`, the X238 harness aliases.

The bindings:
- **X255:** `v7k18a` → `claude_x255_canon_shape_first`.
- **X260:** `v7k18a` → `claude_x260_lazy_split`.
- **Reference:** `v7k17` → `claude_x248_gate_slice` in both.

Counts:
- 7,000 first rows on 3,500 digests, each in both ledgers. There are 6 replay rows: 4 + 2, on 3 discordant first rows, two each.
- Repeated candidate and input: **3,500 by label, 0 by module**.
- Repeated reference and input: 3,500 by label and by module.

So a label-only count would call every W6 candidate trial a repeat. The resolved module shows none. The X259 W6 run remains unknown: it was stopped, its log was deleted, and it enters no count.

## Fixtures (temporary copies only)

| Fixture | Repeated input | Candidate and input (label / module) | Reference and input | Duplicate first rows |
|---|---:|---:|---:|---:|
| Two X255 logs as stored | 90 | 90 / 90 | 90 | 0 |
| X255 grid copy with the candidate renamed to a disjoint `zz_disjoint` (bound to an inert module name) | 90 | **0 / 0** | 90 | 0 |
| X255 grid copy with one first row duplicated | 90 | 90 / 90 | 90 | **1** (first rows unchanged at 360) |
| W6 as stored (shared aliases) | 3,500 | 3,500 / **0** | 3,500 | 0 |

The renamed copy separates "same input" from "same candidate on the same input". The duplicated row is reported as a within-ledger duplicate rather than as an extra first row.

## Limits

- **Module identity is by import path only.** The receipts carry no module digest or commit. Whether the two X255 logs ran byte-identical `v7k22c` code is not established by the records.
- **Panel digests come from manifests.** They are taken from I22-08's manifest map, not from the receipts (J22-04 checks that binding).
- **Statuses, not CPU.** Outcome agreement is compared on the certified/not status of first rows only. CPU values are not compared here.
