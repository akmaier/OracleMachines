# E21-09: shared-timer fields in the exposed paths and their downstream use

Written by Opus (Claude Opus 5.5) for todo.md task E21-09. Base `18674b089`. Module `experiments/claude_e21_09_exposed_fields.py`; results in `experiments/results/e21-09-exposed-fields/run.json`, including every downstream line found. The module is read-only, so the raw measurements are untouched.

## Field list per path

Which fields are affected:

- **affected:** `checker_cpu`, which is the K20-22 process-wide timer reading itself, and everything computed from it (`total` = worker + checker, `fits_10s` = total ≤ 10, and the summary counts built on them);
- **not affected:** worker CPU, which is the worker's own `process_time`.

| Path | Results file | Use | Records | checker_cpu | total | fits_10s | Worker CPU (unaffected) | Summary fields from affected fields | checker_cpu range (s) |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| K20-22 y2018 | `k20-22-replay-cpu/run.json` | 3 threads | 200 | 200 | 200 | 200 | 200 | `fits_10s` 199; checker min / median / max | 0.061–8.655 |
| K20-24 | `k20-24-sixty/run.json` | 3 threads | 24 | 3 | 3 | 3 | 24 | – | 0.081–**68.913** |
| L20-24 | `l20-24-v7k54-w6/run.jsonl` (+ `run.json`) | 3 threads | 3,500 | 3,447 | 3,447 | – | 3,500 | `fits_10s` **3,427** | 0.059–18.022 |
| L20-25 | `l20-25-v7k55-w6/run.jsonl` (+ `run.json`) | 3 threads | 3,500 | 3,455 | 3,455 | – | 3,500 | `fits_10s` **3,407** | 0.059–10.088 |
| L20-26 | `l20-26-v7k55-paired/run.json` (per arm) | 3 threads | 162 arm-calls | 73 | – | – | 162 | – (decision counts only) | 0.095–22.151 |
| L20-05 | `l20-05-v7k56/run.json` (per arm) | 3 threads | 162 arm-calls | 74 | – | – | 162 | – (decision counts only) | 0.110–23.533 |
| **K20-21 (serial control)** | `k20-21-r1908-fresh/run.json` | **serial** | 12 | 12 | 12 | 12 | 12 | – | 0.157–0.615 |

K20-21 uses the same helper serially. Its fields carry no sibling exposure (E21-07: the delta is exact when no other child is reaped in the window). Its range, 0.16–0.62 s, contrasts with the threaded paths' maxima of 8.7–68.9 s.

## Downstream use

The module searched every `research/opus-results/*.md` and `todo.md` line that cites one of these paths together with a fit, checker, total or budget word. It found 44 lines:

| Kind | Lines |
|---|---:|
| Mentions (route, decision or method; no budget figure) | 40 |
| Budget figure already marked withdrawn / diagnostic / exposed / mixed | 3 |
| Budget figure not marked | 1 |

The one unmarked line is D21-04's own trace table (`2026-12-21-D21-04-timer-trace.md`, line 19). It lists "199 / 200 fits" as a field **at risk**, not as evidence. No other doc or queue row accepts these fields as budget evidence:

- the December 21 review withdrew L20-24's 3,427 and L20-25's 3,407;
- E21-08 relabels K20-22's 199;
- L20-26 / L20-05 never derived a budget count from checker CPU; their docs count decisions only.

**Affected fields to treat as exposure-only until re-measured with a per-child timer (D21-03):** `checker_cpu`, `total` and `fits_10s` in the six threaded paths above. That is 7,252 `checker_cpu` readings, 7,105 totals, 203 `fits_10s` flags and the summary counts 199, 3,427 and 3,407.

## Reproduce

```sh
python3 -m experiments.claude_e21_09_exposed_fields
```
