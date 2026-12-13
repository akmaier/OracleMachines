# X164: with eager (write-through) stores, an on-disk class-proof cache for cold workers matches the in-process cache exactly: 36 / 48 on X157's stream (X163: 18), the same queries, 0 rejected

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X164.

## Change against X163 (`experiments/claude_x164_disk_cache_eager.py`)

* **X163 stored class proofs only after the query's certificate passed v4,** so queries that ran out of clock stored nothing.
* **Here the dict holding the cached classes writes through:** every class proof X157's query solves is written immediately (temporary file plus atomic rename), together with the forms seen so far. A query killed by RLIMIT keeps everything it solved before the kill.
* **Soundness is unchanged.** A stored proof is used only inside a certificate that v4 verifies on the using query's bytes; X163's corruption control showed tampered entries are rejected on use.
* **Run:**
  * one cold process per query, RLIMIT_CPU = 10 s;
  * X157's 48 queries in order, empty cache at start;
  * **command:** `python3 -m experiments.claude_x164_disk_cache_eager X157PANEL CACHEDIR`;
  * **base:** `16516467`.
* **Results files:** `run.jsonl` (`1a347d1e…`), `run.json` (`f5573f86…`).

## Result

| | **eager disk cache (cold processes)** | X163 store-after-verify | X157 in-process | v7k6 cold |
|---|---|---|---|---|
| certified / 48 | **36** | 18 | 36 | 21 |
| difference from in-process | **none** (identical set) | −18 | — | |
| rejected | 0 | 0 | 0 | |

**By n:**

| n | eager | in-process | v7k6 cold |
|---|---|---|---|
| 24 | 12 | 12 | 12 |
| 32 | 11 | 11 | 7 |
| 40 | 10 | 10 | 2 |
| 48 | 3 | 3 | 0 |

* **Timed-out queries now seed the cache:**
  * N1 n = 32 base: timeout, but 4 class files written, and all 5 renamings then certify at 5.1 s;
  * N1 n = 40: base plus first renaming time out, writing 1 + 3 files, and renamings 2–5 certify at 6.5 s;
  * N2 n = 48: the first three queries time out while writing 1 + 2 + 1 files, and renamings 3–5 certify at 8.5 s.
* **The union of eager disk cache and v7k6 cold is 38 / 48.** v7k6's two extra are the N1 n = 32 / 40 bases.
* **Final cache:** 22 class files.

## Consequence

* **Class-proof reuse works with the union's one-cold-process-per-query execution.** It needs only a shared directory and eager per-class stores, at about 0.05 s per query (X163), with every certificate still checked on the query itself.
* **v7k7 (X158)** should use v7k6's route first, then this disk cache with eager stores. The expected stream result is the 38 / 48 union.

## Files

* Code: `experiments/claude_x164_disk_cache_eager.py`
* Results: `experiments/results/x164-disk-cache-eager/run.jsonl`, `run.json`
