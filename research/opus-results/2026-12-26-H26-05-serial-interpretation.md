# H26-05 — Do repeated calls change the interpretation of the serial subset?

**[08:00 review](2026-12-26-morning-review.md).** The summary key “252 matched positions” is incorrect for the filter used here. That filter includes 246 positions with the selected files. Counting all 252 positions with verified files also includes six with different evidence. The number of serial originals with repeated positions changes from 13 to 15 under the broader rule. Both give 16 serial originals and 199 pooled originals.

Task (todo.md H26-05): compare all qualifying positions against F25-08's selected 16 serial and 199 pooled readings. Count inputs with both kinds, serial only or pooled only. Identify a receipt from the same call separately from matches by content. For each verdict, list any change if serial evidence is required. Check one omitted match and one duplicate position.

**Module and base.** [`experiments/claude_h26_05_serial_interpretation.py`](../../experiments/claude_h26_05_serial_interpretation.py) (`b9c7302c…`), base `c2c8e6374`. It runs in about 1 s, and two runs gave byte-identical outputs.

**Inputs**, each pinned by full sha256:

- E25-05 `positions.csv` (`44a78233…`): all 282 qualifying positions;
- the F25-08 `companion.csv` (`1f4c2073…`): the 215 selected readings;
- H26-04's `log_originals.csv` (`56141114…`);
- the five logs that record arms, read with F25-02's parser (imported unchanged).

**Outputs**, in `experiments/results/h26-05-serial-interpretation/`:

| File | sha256 | Holds |
|---|---|---|
| [`positions.csv`](../../experiments/results/h26-05-serial-interpretation/positions.csv) | `45de56d7…` | the 282 positions: kind, relation to the receipt, whether it is the selected one, clock + checker as printed |
| [`originals.csv`](../../experiments/results/h26-05-serial-interpretation/originals.csv) | `77527229…` | the 215 originals: kinds at each level, serial positions by relation, the spread of serial readings, and not-qualifying rows in the same arm or another arm |
| [`interpretation.json`](../../experiments/results/h26-05-serial-interpretation/interpretation.json) | `4b30f79f…` | the counts, the readings per verdict, the repeated serial calls and the controls |

## Kinds and relations

Each position is given a **kind** from its clock class:

| Kind | Clock class | Positions |
|---|---|---:|
| pooled | K20-22, `pooled, no exit` | 199 |
| serial | `serial, no exit` | 78 |
| serial with exit | K20-20, `clean exit` | 5 |

Each position also has a **relation** to its original's selected receipt (F25-08 `receipt_run`, `receipt_call`):

| Relation | Rule | Positions |
|---|---|---:|
| **same call** | the position's run and tag are the receipt's call (E25-05 `exact`; asserted against the receipt) | 213: 199 pooled, 14 serial |
| **by content** | another call with the same set of role digests (`same_run_tag`, `other_run_bytes`) | 33, all serial |
| different set | verified, but another set of role digests; not a match | 6, serial |
| unmatched | no verified record | 30: 25 serial, 5 serial with exit |

## Both kinds, serial only, pooled only

| Level | Both kinds | Serial only (SAT / UNSAT) | Pooled only (SAT / UNSAT) |
|---|---:|---:|---:|
| All 282 qualifying positions | **0** | 16 (9 / 7) | 199 (114 / 85) |
| 252 matched positions | **0** | 16 (9 / 7) | 199 (114 / 85) |
| F25-08 selection | — | 16 serial (9 / 7) | 199 pooled (114 / 85) |

**No original has both a pooled and a serial position**, even counting unmatched and different-set positions. The serial-only originals are exactly F25-08's 16 serial selections, so repeated calls cannot move an original between the two subsets.

**Same call versus content, for the 16 serial selections.** Fourteen originals are selected from the receipt's own call. The other two, UNSAT 02582 and 02830, are selected by content: their receipts are D17-02 calls, and the timing is from S19-02 calls with the same bytes. Their own D17-02 calls are certified but over 10 s (H26-04).

## Repeated serial calls

Thirteen of the 16 have more than one matched serial position. Every repeated reading is at most 10 s, as qualification requires, so **no repeated call changes a verdict's timing reading**. The spread is wide for some:

| Original | Verdict | Matched serial (same call + by content) | Clock + checker, min – max |
|---|---|---:|---|
| 02582 | UNSAT | 0 + 2 | 8.317 – 9.279 |
| 02583 | SAT | 1 + 1 | 2.862 – 4.054 |
| 02774 | UNSAT | 1 + 2 | 6.693 – 6.717 |
| 02776 | UNSAT | 1 + 2 | 6.465 – 6.739 |
| 02807 | SAT | 1 + 5 | 3.400 – 5.405 |
| 02830 | UNSAT | 0 + 3 | 8.547 – 9.644 |
| 02871 | SAT | 1 + 2 | 3.819 – **9.835** |
| 02895 | SAT | 1 + 3 | 3.564 – 8.659 |
| 02903 | SAT | 1 + 5 | 4.196 – 6.777 |
| 02910 | UNSAT | 1 + 2 | 9.253 – 9.263 |
| 03446 | SAT | 1 + 2 | 9.255 – 9.300 |
| 4779d39ea2f2b052 | SAT | 1 + 2 | 9.470 – 9.501 |
| abd18d3ca409479a | SAT | 1 + 2 | 9.700 – 9.794 |

Three have a single matched serial position: 02401 (4.902), 992c071e4b8fe218 (9.678) and a2e7b37318bada8d (9.525). For the last two, the other K20-21 positions are in a different set.

## Stricter readings, per verdict

| Reading | Kept: total (SAT / UNSAT) | Lost |
|---|---|---|
| Any qualifying timing, pooled or serial | **215 (123 / 92)** | — |
| Serial required | **16 (9 / 7)** | the 199 pooled-only originals: 114 SAT, 85 UNSAT (`originals.csv`) |
| Serial, receipt from the same call | **14 (9 / 5)** | UNSAT 02582, 02830 |
| Serial, recorded exit | **0** | all 16: no matched serial position records an exit; the five `clean exit` positions (K20-20) are unmatched |
| Serial, every logged call of the original qualifying | **4 (2 / 2)** | SAT 02401, 02583, 02807, 02871, 02895, 02903, 03446; UNSAT 02582, 02774, 02776, 02830, 02910 |
| Serial, every logged call **in the selected call's arm** qualifying | **9 (7 / 2)** | SAT 02401, 03446; UNSAT 02582, 02774, 02776, 02830, 02910 |

**What the last two readings show.** "Every logged call" uses H26-04's not-qualifying rows: over 10 s, or runs that did not finish. For SAT 02583, 02807, 02871, 02895 and 02903, every such row is in another arm. The selected arm is `v7k25`, and the failures are `v7k23` or `v7k23t`. Restricted to the selected arm, those five stay.

**The seven that are lost either way** have not-qualifying rows in the selected arm itself:

| Original | Selected arm | Not-qualifying rows in that arm |
|---|---|---:|
| 02401 | `v7k23` | 10 |
| 02582 | `v7k23t` | 2 (certified, over 10 s) |
| 02774 | `v7k23` | 2 |
| 02776 | `v7k23` | 2 |
| 02830 | `v7k23` | 2 (certified, over 10 s) |
| 02910 | `v7k23` | 2 |
| 03446 | `v7k23` | 2 |

**Survivors of the strictest reading.** The four K20-21 originals keep every reading except the recorded exit: 4779d39ea2f2b052 and abd18d3ca409479a (SAT), and 992c071e4b8fe218 and a2e7b37318bada8d (UNSAT). Each has one qualifying call from its receipt and no not-qualifying row.

## Controls on copies of `positions.csv`

The check rejects duplicate positions, and it requires each selected reading to be present and to belong to its original.

| Copy | Error | Naive position count |
|---|---|---|
| **Omitted match:** 02401's only matched position (`r19-02-low-load/runs.jsonl line 1 $`) removed | `companion 02401: selected position r19-02-low-load/runs.jsonl line 1 $ is not among the positions` | serial 77 instead of 78 |
| **Duplicate position:** 02582's selected reading (`s19-02-quiet/runs.jsonl line 6 $`) listed twice | `positions: s19-02-quiet/runs.jsonl line 6 $ appears 2 times` | serial 79 instead of 78 |

A naive count of either copy would shift the serial positions by one without changing any original count. The check names the exact position instead.

## Limits

- **Readings are historical.** Clock + checker uses the printed fields in `positions.csv`. Nothing was run or timed.
- **"Every logged call" covers these eight logs only.** Its failed rows include runs that did not finish under the logs' own limits (timeout or deadline), which are not the ten-second budget.
- **Arms are recorded in five logs.** D17-01, D17-02, K20-20, R19-02 and S19-02 record arms. K20-21, K20-22 and T19-23 have no not-qualifying rows for the 16.

Reproduce from the repository root: `python3 -B -m experiments.claude_h26_05_serial_interpretation`.
