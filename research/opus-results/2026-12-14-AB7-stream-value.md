# AB7: a verified class proof keeps its value on the next source only where the source repeats the family: repeated streams certify 12 / 12 in both arms with 17–26 % less CPU (break-even at query 1); on independently drawn novel mixes every class is replayed from the cache after two queries, yet only 1 / 36 sources becomes certifiable (cold 0 / 36); a poisoned entry is invalidated once and costs nothing else

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB7.

## Setup (`experiments/claude_ab7_stream_value.py`, base `e292cf05`)

**Workload:** X58 pigeonhole instances with mixed at-most-one encodings: k = 3, n = 32, UNSAT, each renamed and sign-flipped by X75 with its own seed. 12 queries per stream and 3 seeds per stream (`ab7:<seed>`); every seed is reported. All 216 runs (108 queries × 2 arms) have SHA-256 hashes in `run.jsonl`.

**Arms.** Each query is a cold process with RLIMIT_CPU = 10 s including verification; both arms see the same order.

* **warm:** on split inputs, a class-cache route first: X152's pipeline (holes, split, X103 canonical ordering, classes). For each class:
  * a cached proof (keyed by its canonical form) is transported to this query's variables and **checked on its own** (`check_rup` on the class problem: local clauses + the verifier's tree counter);
  * a failing entry is **invalidated** (deleted, counted);
  * the class is then solved by V89 + X54 trim and stored (atomic rename).

  The whole certificate is verified by v4. On slice end or rejection, v7k6 runs on the remaining clock.
* **cold:** v7k6 alone.

**Budget:** both arms get the same 12 × 10 s per stream. Storage is the cache files (the cold arm stores nothing).

**Streams:**

* **repeated:** one fixed mix (bubble / totalizer / sinz / commander cycled), 12 renamings;
* **novel:** 12 independently drawn mixes, each hole's encoding uniform over six (sinz, totalizer, commander, order, bubble, adder), each renamed. Classes can repeat only through shared hole encodings;
* **poisoned:** the repeated stream, with the cache pre-seeded by one mismatching entry: the first class's form key (an all-bubble hole) holding an adder hole's class proof.

**Results files:** `run.jsonl` (`73dd4abc…`), `run.json` (`a71be26f…`).

## Result: 0 wrong, 0 rejected in either arm

| stream | seed | warm | cold | warm-only / cold-only | replays | misses | invalidations | CPU warm / cold | CPU break-even | cache at end |
|---|---|---|---|---|---|---|---|---|---|---|
| repeated | 0 | 12 | 12 | 0 / 0 | 44 | 4 | 0 | 70.7 / 95.9 s | query 1 | 4 files, 0.77 MB |
| repeated | 1 | 12 | 12 | 0 / 0 | 44 | 4 | 0 | 74.3 / 91.1 s | query 1 | 4, 0.85 MB |
| repeated | 2 | 12 | 12 | 0 / 0 | 44 | 4 | 0 | 77.9 / 93.0 s | query 1 | 4, 0.95 MB |
| poisoned | 0 | 12 | 12 | 0 / 0 | 44 | 4 | **1** | 70.3 / 95.3 s | query 1 | 4, 0.77 MB |
| poisoned | 1 | 12 | 12 | 0 / 0 | 44 | 4 | **1** | 74.9 / 91.0 s | query 1 | 4, 0.85 MB |
| poisoned | 2 | 12 | 12 | 0 / 0 | 44 | 4 | **1** | 77.7 / 92.4 s | query 1 | 4, 0.95 MB |
| novel | 0 | 0 | 0 | 0 / 0 | 64 | 7 | 0 | 120 / 120 s | — | 6, 1.65 MB |
| novel | 1 | 0 | 0 | 0 / 0 | 64 | 7 | 0 | 120 / 120 s | — | 6, 1.82 MB |
| novel | 2 | **1** | 0 | **1 / 0** | 63 | 7 | 0 | 119.3 / 120 s | query 5 | 6, 1.61 MB |

**repeated:**

* Query 0 costs the warm arm 8.3–8.9 s, against cold's 7.3–8.1 s: it solves and stores the 4 classes in-query.
* Every later query replays all 4 cached classes in 5.6–6.3 s, against cold's 7.1–8.1 s.
* Distinct sources certified are equal (12 = 12, because cold certifies these renamings too), so the cache's value here is **CPU**: −17 % to −26 % over the stream, recovered from query 1 on.

**poisoned:**

* The mismatching entry fails its own class check at query 0 and is deleted (1 invalidation per seed). The class is solved and stored.
* From then on the stream is identical to repeated: same replays, certificates, CPU within 0.5 s, and same cache bytes.
* No poisoned proof ever reached a certificate. v4 never had to reject one, because the per-class check stops it first.

**novel:**

* After two queries all six encodings' classes are cached, and every later query **replays every class (6 / 6, 0 misses)**.
* Still both arms time out on 35 / 36. These mixes with all six encodings (adder and order holes included) are larger, and with every class cached the query still spends its clock in canonical ordering and the v4 check of the full certificate (as X179 measured on cached queries).
* One source (seed 2) is certified by the warm arm alone.

## Reading

* **Value on an independently drawn next source** exists in a narrow form: proofs transfer whenever a hole encoding recurs (novel streams hit every class from query 2), and reuse is safe because each transported proof is checked on its own before use.
* **Certifications gained beyond the cold portfolio: 1 / 36 on novel streams.** At this size the remaining cost is not class solving but ordering and verification of the whole certificate (X179 / X180).
* **Where the family repeats,** the cache pays for itself after the first query in CPU, not in coverage.
* **A poisoned or mismatching entry costs one class check and one re-solve,** and it cannot produce a wrong or rejected answer.

## Files

* Code: `experiments/claude_ab7_stream_value.py` (`… summary` recomputes `run.json`)
* Results: `experiments/results/ab7-stream-value/run.jsonl`, `run.json`
