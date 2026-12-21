# F21-04: per-original inventory of the four deposits

Written by Opus (Claude Opus 5.5) for todo.md task F21-04. Base `07f325a6a`. Module `experiments/claude_f21_04_original_inventory.py`; the inventory, with one entry per original and every trial in it, is `experiments/results/f21-04-original-inventory/inventory.json`. Only tracked records are read.

## Deposits and keys

| Deposit | Calls | Originals | Source of the call records |
|---|---:|---:|---|
| D20 (D20-05 index; ten tracked recoveries + D21-01) | 90 | 19 | E21-06 ledger |
| Y20-18 (D21-05) | 200 | 200 | E21-06 ledger |
| K20-22 y2018 (E21-01) | 200 | 200 | E21-01 index |
| K20-21 (E21-01) | 12 | 4 | E21-01 index |
| **All** | **502** | **220** | |

- **Original:** the source SHA-256. Y20-18's 02780 has no deposited source copy, so it is keyed by the noon manifest's original digest. It is therefore the same original as K20-22's 02780 and stays two separate trials.
- **Trial key:** (deposit, run, call tag). All 502 keys are unique.
- **Multiple deposits:** 203 of the 220 originals appear in more than one deposit (mostly Y20-18 and K20-22 on the same 200 IDs).

## Per-original fields

Each entry carries:

- the W6 join (manifest `byte_sha256` → ID and truth) and the X251-miss join (D21-10's 41 IDs);
- every trial, with its recorded status, its answer label (model = SAT, certificate = UNSAT, timeout = none), and each witness and sidecar digest together with **when that digest was first measured**.

| First measured | Witness / sidecar digests |
|---|---:|
| At execution (K20-21's `witness_sha256`) | 12 |
| At a later inventory: D20-01 / 02 / 03 / 04 / 10 | 45 / 9 / 8 / 18 / 21 |
| At inventory D20-15 (after the call) | 249 |
| After the call, measured on December 21 (E21-01: K20-22 witnesses and all rup sidecars) | 256 |

## Counts

| | Count |
|---|---:|
| Originals with a successful trial: SAT / UNSAT | **124 / 96** |
| Originals without any successful trial | 0 |
| W6 originals | **215** |
| Of these, X251 misses | 15 (02298, 02401, 02582, 02583, 02774, 02776, 02798, 02807, 02830, 02870, 02871, 02895, 02903, 02910, 03446) |
| Outside W6 | 5: AC17 pebbling `d9748eb3` and four R19-08 Skyscraper n = 9 sources (`abd18d3c`, `4779d39e`, `a2e7b373`, `992c071e`) |
| Label conflicts (SAT and UNSAT on one original, or a label against the W6 truth) | **0** |

- The W6 count is 215, against E21-05's 214. The difference is 02780: its only success is K20-22's later trial, while the Y20-18 trial of the same original remains a timeout with no file.
- The total of 220 matches the evening review's independent recount.

## Tests

| Fixture | Detected |
|---|---|
| A call row duplicated | yes (duplicate trial key) |
| A model attached to a W6-UNSAT source | yes (label conflict) |

## Reproduce

```sh
python3 -m experiments.claude_f21_04_original_inventory   # asserts the fixtures and no conflicts
```
