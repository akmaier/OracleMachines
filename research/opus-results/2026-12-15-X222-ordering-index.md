# X222: verifier v10 (per-line reader, tautologies rejected at lookup) gives v8's verdicts on all 110 suite cases and verifies 15–18 % faster than v9, and the v10 route is 1.3–2.2 s faster at n = 120, but the frontier stays at n = 120: n = 140 needs ≈ 9.5 s for read + check alone

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X222.

## Why not index only the cited widths

The ordering formula is almost entirely width-3 transitivity clauses (n(n−1)(n−2) of them), and those are exactly the ones the certificate cites, so restricting the index saves nothing.

Readers measured at n = 140 (2,705,080 clauses):

| reader | CPU |
|---|---|
| v9's reader | 7.36 s |
| frozenset per line | 12.1 s |
| tuple(sorted(set)) per line without a tautology test | **4.41 s** |

## Change (base `a1da0929`)

**`verifier/verify_certificate_v10.py`** (v1–v9 unchanged; format oracle-cert-10; other formats delegated to v9):

* the per-line reader: a fast path when every line holds one clause ending in 0, otherwise v9's general reader;
* every clause indexed, tautologies included;
* v8's 'ordering' check, where an image clause is present only if it is non-tautological and in the index. v8 / v9 index exactly the non-tautological clauses, so the verdicts are identical.

**Route v7k12g** (`experiments/claude_x222_ordering_index.py`):

* one read with v10's reader;
* `fast_detect`: V95.detect's logic with one bucketing pass over the clauses. Its results equal V95.detect's on orderings n = 20 / 60 in three forms and at n = 140, at 0.92 s instead of 2.05 s for n = 140;
* oracle-cert-10 checked in process on that read.

**Comparator:** X218's v7k12f (v9 route).

**Results files:** `run.jsonl` (`5b70d51e…`), `run.json` (`80b0a3bd…`).

## Result

**Equivalence.** X192's suite plus a tautological-image tamper: **110 / 110 verdicts identical to v8** (33 accepted by both).

**Standalone verify CPU** (renamed / transformed):

| n | v9 | v10 |
|---|---|---|
| 120 | 6.68 / 7.23 s | 5.57 / 5.93 s |
| 140 | 11.13 / 11.87 s | 9.46 / 9.90 s |
| 160 | 16.45 / 17.63 s | 13.85 / 14.91 s |
| 180 | 24.33 / 25.83 s | 19.87 / 21.60 s |

**End to end** (10 s CPU; certificates re-verified by v10 in a separate process: 0 failures):

| n | v7k12g | v7k12f |
|---|---|---|
| 120 | **7.51 / 7.61 s** | 8.84 / 9.77 s |
| 140 | timeout | timeout |
| 160 | timeout | timeout |
| 180 | timeout | timeout |

**Largest n: 120 for both.** This run's timings are about 1.6 s above X218's at n = 120 (v7k12f 8.8–9.8 s vs 7.0–7.2 s there), so the machine was more loaded. The n = 120 margin of v7k12g (2.4 s) is what keeps it stable.

## Reading

* **v10 is exact and somewhat faster, but not enough for n = 140.** In process at n = 140: read 5.45 s, detect 0.92 s, check 2.97 s. Both read and check scale with n³ in pure Python.
* **A further step would be a certificate the check can stream against**, e.g. clause indices supplied by the route so the verifier tests only those lines, or a compiled reader. That is outside these constraints.
* **For v7k15 (X225):** adopt the v10 route (v7k12g) in place of v8's ordering8 for the extra margin at n = 100–120.

## Files

* Verifier: `verifier/verify_certificate_v10.py`
* Code: `experiments/claude_x222_ordering_index.py`
* Results: `experiments/results/x222-ordering-index/run.jsonl`, `run.json`
