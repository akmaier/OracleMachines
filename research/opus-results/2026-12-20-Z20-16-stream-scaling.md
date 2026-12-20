# Z20-16 — v23's streamed check scales linearly in lines: 17.3–18.5 µs per line from 1.0M to 12.8M lines across the merged-lift (M10, M11) and AK6 (M8, M9) certificates. M12 (about 47M lines) was not run. The binding limit is generation, not checking: about 9 GB of hash dict (Y20-07's question) and a 6 GB file against 20 GB of free disk on this host. The projected v23 check of M12 is about 15 min and about 2 GB

Task (todo.md Z20-16): does v20 / v24's streaming check of the full M11 / AK6 M9 certificates scale linearly (W20-07 / Y20-06: 237 / 140 s)? A v23 check of M12 at 47M lines would test it. Report generation (Y20-07) and a v23 check of M12 if feasible, else the limit.

## Data (all v23 checks run in separate processes under `/usr/bin/time -l`, load 23–26; committed results)

| Certificate | Lines | Bytes | v23 user CPU | µs / line | v23 max RSS | Generation peak RSS |
|---|---|---|---|---|---|---|
| AK6 M8 (Y20-06) | 1,009,744 | 85 MB | 17.48 s | **17.3** | 179 MB | 348 MB |
| merged M10 (W20-07) | 3,464,077 | 388 MB | 60.88 s | **17.6** | 221 MB | 736 MB |
| AK6 M9 (Y20-06) | 8,572,225 | 854 MB | 139.52 s | **16.3** | 1,304 MB | 2,872 MB |
| merged M11 (W20-07) | 12,802,600 | 1.63 GB | 236.6 s | **18.5** | 571 MB | 2,495 MB |

**Linear in lines.** Over a 12.7× range of line counts, the cost per line stays within 16.3–18.5 µs, and the spread follows the hint density (AK6's lines carry fewer hints than the merged lift's). Checker memory follows the clause store, about 45 B per stored literal in v23's `array`: 571 MB at M11, and 1.3 GB at AK6 M9 because of its 1.56M definitions.

**M12 projection** (merged lift, about 47M lines, V20-08's count; about 6.0 GB at M11's 127 B / line):

- **v23 check:** about 47M × 18.5 µs ≈ **14–15 min user**, and about 2.1 GB RSS (M11's 571 MB × 3.7).
- **Generation:** the two-pass streamed generator (W20-07) keeps one hash dict per level for hint ids. That is 2.5 GB at M11, and about 9 GB projected at M12 (W20-07's estimate, Y20-07's premise). The host had 20 GB of free disk at 14:40 (98 % used), and other jobs were running (U19-20, AT4).

**Why M12 was not run.**

- A 9 GB generator alongside the running jobs risks memory pressure. X32 was stopped for exactly that reason on December 11.
- The 6 GB output would leave 14 GB of free disk.
- Y20-07, the arithmetic hint-id variant that removes the dict, is the prerequisite and remains Ready.

**Answer: yes, linear.** v23's streamed check costs about 17–18.5 µs per line from 1M to 12.8M lines, so M12's check would take about 15 min. The limit for M12 is the generator's memory and this host's free disk. Y20-07's dict-free generation is the step that unlocks it.

Data: `experiments/results/w20-07-m11-stream/run.json`, `experiments/results/y20-06-ak6-m9-stream/run.json`.
