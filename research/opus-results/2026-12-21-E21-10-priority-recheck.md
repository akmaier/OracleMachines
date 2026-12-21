# E21-10: priority-one V20 files rechecked against the D21-13 baseline

Written by Opus (Claude Opus 5.5) for todo.md task E21-10. Base `2310773dd`. Module `experiments/claude_e21_10_priority_recheck.py`; results in `experiments/results/e21-10-priority-recheck/run.json`. The module only reads scratch, and the large logs stay local.

## Method

- **Baseline:** D21-13's `objects.json`, which gives the full SHA-256 of every object and the paths it was seen at.
- **Scope:** the priority-one rows, i.e. the union artifacts with load-dependent outcomes (V20-01, V20-15, V20-19, V20-22).
- **Comparison:** every listed path was hashed in full today and compared with the baseline digest. A matching size alone is not accepted as unchanged.

## Result

| | Count |
|---|---:|
| Priority-one objects (distinct digests; witnesses and their sources) | 372 (230 witnesses) |
| Baseline paths compared | 658 |
| Unchanged (same SHA-256) | **658** |
| Lost (absent now) | **0** |
| Changed (different digest) | **0** |

**Shared vs per-row counts.** An object shared by several paths or rows is counted once above. Counted per row it appears again, so the row counts sum to more than 372:

| Row | Objects | Witnesses | Paths | Unchanged paths |
|---|---:|---:|---:|---:|
| V20-01 | 269 | 166 | 482 | 482 |
| V20-15 | 73 | 49 | 130 | 130 |
| V20-19 | 12 | 6 | 44 | 44 |
| V20-22 | 22 | 11 | 22 | 22 |

247 of the 372 objects are shared, meaning they were seen at several paths or under several rows (`shared_objects` in `run.json`).

**Baseline limit.** D21-13 listed at most five paths per object. Five objects were seen at more paths (19, 8, 8, 6 and 6), so **22 paths have no baseline entry** and could not be compared. Their objects were compared at their five listed paths, all unchanged.

## Same-size control

A temporary copy of `v2001a/certs/8d98fc83f2df92e5__v7k36.cert.json` had one byte changed, keeping its size. The size comparison does **not** detect the change; the digest comparison **does**. The copy was deleted afterwards. This is why the recheck compares digests, not sizes.

## Tracked duplicate locations (12, verified now)

Each tracked copy was read again (raw file, decompressed `.gz`, or `.tar.gz` member) and hashed. All 12 equal their scratch object:

| Object (prefix) | Tracked location |
|---|---|
| `082f1b30` | `cnf-opus-dec18-review/evidence/b742c87240b045cb_as10_v7k23.rup.gz` (gunzip) |
| `1798322b`, `63d05239` | `cnf-opus-dec14-review/source-witnesses.tar.gz` (`02582__v7.cert.json`, `02582.cnf`) |
| `37c1e761` | `cnf-opus-dec17-review/evidence/37c1e761….cnf.gz` (gunzip) |
| `4779d39e`, `7e133426`, `992c071e`, `a2e7b373`, `ef9ffc61`, `f44b0650`, `f551d1e1` | `d21-01-deposit/objects.tar.gz` members |
| `fd052689` | `w44-bubble-proof/certs/bubble_3_64.cnf` |

## Reproduce

```sh
python3 -m experiments.claude_e21_10_priority_recheck SCRATCH   # local only
```
