# F21-05: full membership behind E21-05's displayed examples

Written by Opus (Claude Opus 5.5) for todo.md task F21-05. Base `d23495934`. Module `experiments/claude_f21_05_full_membership.py`; the machine-readable list of **every contributing call of every original** is `experiments/results/f21-05-full-membership/members.json`.

## The ambiguity

For each original, E21-05's `run.json` stored the full count (`n_records`) but only the **first six** contributing records (`records`, capped). Its doc's outside-W6 table showed those six for R19-01's pebbling source, although nine records contribute.

## Reconciliation

The full membership was rebuilt as E21-05 built it: D20 units with a recorded success, plus certified Y20-18 records, grouped by source SHA-256. It was then compared with E21-05's stored values for each original.

| Check | Result |
|---|---|
| Originals | 218 |
| Contributing calls | 280 (81 D20 + 199 Y20-18) |
| Full count = E21-05's `n_records` | 218 / 218 |
| E21-05's displayed list is a prefix of the full list | 218 / 218 |
| Originals with calls not displayed | 5 |

| Original | W6 ID | Contributing calls | Displayed | Not displayed |
|---|---|---:|---:|---:|
| `d9748eb3…` (AC17 pebbling, R19-01) | – | **9** | 6 | 3 |
| `1eff9688…` | 02807 | 10 | 6 | 4 |
| `13392f92…` | 02903 | 8 | 6 | 2 |
| `92c5ef9a…` | 02583 | 8 | 6 | 2 |
| `e1087bfa…` | 02871 | 7 | 6 | 1 |

**R19-01's nine records:** v7k23, v7j and v7k23t in rounds 0, 1 and 2. The six displayed in E21-05 were the first six in index order: v7k23 / v7j / v7k23t of round 0, then v7j / v7k23t / v7k23 of round 1. The three not displayed are round 2's v7k23t, v7k23 and v7j.

E21-05's counts were therefore correct, and only its displayed examples were truncated. `members.json` lists every call for every original, so no count depends on a displayed sample.

## Reproduce

```sh
python3 -m experiments.claude_f21_05_full_membership   # asserts counts and prefixes
```
