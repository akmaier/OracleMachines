# X157: a class-proof cache across a stream of presentations certifies 36 of 48 renamed k = 3 queries against 21 for v7k6 run cold (+17 −2), with every certificate v4-verified on the query's own bytes

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X157.

## Setup (`experiments/claude_x157_class_cache_stream.py`; X152's pipeline and transport, verifier v4, v7k6 from X153)

* **Stream (frozen in the module, committed in `996b6220` before the run):**
  * two X58 mixes used nowhere before: N1 (totalizer, bubble, adder, order) and N2 (order, sinz, commander, bubble);
  * k = 3, n = 24, 32, 40, 48, all UNSAT;
  * per (mix, n), the base bytes followed by 5 X75 renamings: **48 queries in that order**;
  * byte hashes checked against eight earlier panels.
* **Arms:**
  * **cached:** one persistent process with a 10 s CPU slice per query. Each query runs X152's pipeline, with ordering against the cache's forms as the known set. Per class, a cached proof keyed by `canon_signed` form is transported; otherwise V89 CDCL plus X54 trim, and the proof is stored. The oracle-cert-4 certificate is then **verified by v4 on the query's bytes.** Proofs solved during a query whose slice expires stay in the cache, and are verified only when used.
  * **cold:** v7k6, one cold process per query, RLIMIT_CPU = 10 s.
* **Results files:** `run.jsonl` (`e495c4c7…`), `run.json` (`f8d879b8…`).

## Result: 0 rejected certificates

| | cached | cold v7k6 |
|---|---|---|
| certified | **36 / 48** | 21 / 48 |
| only this arm | **17** | 2 (`N1_k3_n32_base`, `N1_k3_n40_base`) |
| CPU on the 19 both certify | 61.4 s | 116.0 s |
| class cache | 134 hits / 10 misses | — |

**By position in the stream:**

| position | cached | cold |
|---|---|---|
| base bytes | 4 / 8 | **6 / 8** |
| renaming 1 | 5 / 8 | 3 / 8 |
| renaming 2 | 6 / 8 | 3 / 8 |
| renamings 3–5 | 7 / 8 each | 3 / 8 each |

**By n:**

| n | cached | cold |
|---|---|---|
| 24 | 12 / 12 | 12 / 12 |
| 32 | 11 / 12 | 7 / 12 |
| 40 | 10 / 12 | 2 / 12 |
| 48 | 3 / 12 | 0 / 12 |

* **Renamings with a filled cache take 2–8.5 s:** ordering against known forms, transport and v4 verification. Cold v7k6 times out on every renamed k = 3 input from n = 32 (N1) or n = 40 (N2).
* **The base query pays to fill the cache.** In the cached arm it runs full canonical ordering and all class CDCLs (4.9–9.4 s, timing out at N1 n = 32 / 40). Cold v7k6 certifies those bases by `shape_first` without canonical ordering. Those are the two cold-only inputs.
* **Fills that time out still help:**
  * N1 n = 40: the base and the first renaming time out, but they fill the cache, and renamings 2–5 certify at 6.4–6.5 s;
  * N2 n = 48: the base and renamings 1–2 time out while filling, and renamings 3–5 certify at 8.5 s;
  * N1 n = 48: no query certifies in either arm.
* **Per-query CPU on the 19 both certify is halved** (61 vs 116 s).

## Consequence

* **Cross-query reuse of class proofs pays on streams of presentations,** unlike AA15's compile-all component reuse. The first query is only slightly dearer; every later presentation is much cheaper and certifies where cold solving cannot. All certificates were checked on the actual query bytes.
* **The two lost bases are recoverable by order:** try v7k6's `shape_first` (no canonical ordering) on a base query, and fill the cache only when the classes are split. The union of the arms would certify 38 / 48.
* **The remaining wall is n = 48** (ordering plus verification near 8.5 s even with full hits) and cache filling at N1 n = 48.

## Files

* Code: `experiments/claude_x157_class_cache_stream.py`
* Results: `experiments/results/x157-class-cache-stream/run.jsonl`, `run.json`
