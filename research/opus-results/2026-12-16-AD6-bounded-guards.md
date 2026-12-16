# AD6: AC12's two fixes, as new guards AB1b / AB2b, remove both superlinear behaviours without changing any verdict. The colliding-ID family drops from 1.29 / 1.36 s to 0.3 ms (8,000 IDs), and AB2's divisor family drops from 63 × L to 1 × L scan literals (1.88 → 0.58 s). Verdicts are identical on every AC12 input, on 54 members and on all 3,500 W6 sources, with W6 total CPU within 2 %. AB1's Θ(B log B) rebuild on padded near-misses remains, as AC12 proved it must

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD6.

## The guards (`experiments/claude_ad6_bounded_guards.py`, base `82538d60`)

* **AB1b** = AB1.recognize_guarded plus one change. The first pass rejects as soon as a literal's ID exceeds 1.5m (m = clauses), *before* inserting it into any set. This rejects no member: AB1 members have n = (t + 1)s + t ≤ M(s, t) ≤ m.
* **AB2b** = AB2.recognize_guarded plus two changes:
  * the same ID bound, applied before hashing (AB2 members have n ≤ 1.5m; AB2 checked n > 1.5m only after hashing every ID);
  * AC12's indexed end-set scan: clauses are bucketed by variable set in one pass, and each candidate width reads only its own bucket.
* **Why the bound suffices against collisions:** after the bound, every hashed ID is an int ≤ 1.5m < 2⁶¹ − 1. CPython hashes such an int to itself, so distinct IDs collide only modulo the table size. Insertion is O(1) amortised, with no adversarial worst case from the IDs.

## Result

**AC12's families (work counters and CPU; host load ≈ 18 throughout):**

| family | input | AB1 → AB1b CPU | AB2 → AB2b CPU | AB2 → AB2b scan literals |
|---|---|---|---|---|
| collide (CPython-hash-colliding IDs) | k = 8,000, 203 KB | **1.291 s → 0.3 ms** | **1.360 s → 0.3 ms** | — |
| collide | k = 4,000 | 0.302 s → 0.2 ms | 0.319 s → 0.2 ms | — |
| divisor (many candidate widths) | n = 135,135, 4.2 MB | 0.110 → 0.116 s | **1.884 → 0.580 s** | **56,756,763 → 900,901 (= 63 × L → L)** |
| divisor | n = 10,395 | 7 ms → 7 ms | 70 → 33 ms | 2,148,331 → 69,301 |
| pad (AB1 near-miss rebuild) | s = 12, 492 KB | 0.705 → 0.729 s (rebuild 1,376,280 literals in both) | 50 → 82 ms | 196,656 → 98,329 |
| sparse IDs | 10^4000 | 0.13 → 0.03 ms | 0.11 → 0.03 ms | — |
| exclude (\|R\| = 2^s members) | AB1 s ≤ 6, AB2 s ≤ 8 | accepted by both, same work | accepted by both | ≤ 2 L (index pass + bucket) |

**Verdict equality** (asserted in the run):

* every AC12 family input: AB1b = AB1 and AB2b = AB2;
* 54 members (Y11 s = 1–5 and AA5 s = 2–12, clause order shuffled): 54 / 54 equal for both, 30 accepted by each guard;
* all 3,500 W6 sources: 3,500 / 3,500 equal. W6 total CPU: AB1 16.23 s vs AB1b 16.40 s; AB2 17.72 s vs AB2b 18.00 s (+1–2 %, within load noise).

**Results file:** `run.json` `d4a504ef…`.

## Bounds now (average-case caveat removed for IDs)

| guard | first pass | width loop | end-set scans | rebuild | total |
|---|---|---|---|---|---|
| AB1b | O(B), IDs ≤ 1.5m | ≤ log₂ m steps, O(log m)-bit arithmetic | ≤ log₂ m × O(L) | exactly m clauses, width ≤ log₂ m + 1 | **Θ(B log B)** (tight: pad) |
| AB2b | O(B), IDs ≤ 1.5m | ≤ 1.5m small-int steps | **O(L)** total (disjoint buckets) | O(m) per accepted count check (all inputs: ≤ 1) | **O(B log B)** |

The final multiset comparison hashes tuples of small ints. Tuple hashing is not attacker-proof in principle, but no collision attack is known here (AC12).

## Files

* Code: `experiments/claude_ad6_bounded_guards.py`
* Results: `experiments/results/ad6-bounded-guards/run.json`
