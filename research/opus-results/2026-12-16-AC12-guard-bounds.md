# AC12: The guards' worst-case recognition cost, in input bytes B. AB1 (table chains) is Θ(B log B) with average-case hashing; padded near-misses attain it, so O(B) is false. AB2 (adder chains) is not O(B log B) as its doc states: its end-set scan runs once per divisor-candidate width, Θ(d(n) · L), attained up to 63 × L. An indexed scan restores O(L). With adversarial integer IDs, every hash-based first pass is Θ(L²) (8,000 colliding IDs: 1.30 s vs 2.4 ms), so all bounds here hold only under average hashing

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC12.

## Notation and method (`experiments/claude_ac12_guard_bounds.py`, base `4b61cbcc`)

| symbol | meaning |
|---|---|
| B | DIMACS bytes |
| L | literal occurrences |
| m | clauses (m ≤ L ≤ B / 2) |
| n | largest ID |
| D | digits of n (D ≤ B) |

**Guards:** AB1.recognize_guarded and AB2.recognize_guarded, unchanged. Work is counted by instrumented copies of their bodies (same control flow plus counters); each copy is asserted to return the guard's own verdict on every input.

**Counted:** width-loop steps; end-set scans (each a pass over all clauses); rebuilds and rebuilt literals; literals entering the final multiset comparison.

**Results file:** `run.jsonl` `8d7f6343…`.

## Bounds

### AB1 (table chains: Y11.build, M(s, t) = s + t·s·2^{s+1})

1. **First pass:** O(L) set operations on IDs, plus O(B) digit work for abs and comparisons. With average-case hashing this is O(B).
2. **Width loop:** it stops at the first s with s·2^{s+1} > m, so it has ≤ ⌊log₂ m⌋ iterations. Each does O(1) arithmetic on n, costing O(D). Total O(D log m) ⊆ O(B log B).
3. **End-set scans:** a scan runs only if M ≤ m ≤ M + 2^s for the unique t determined by (n, s). There are at most log₂ m scans, each O(L). Total O(L log m).
4. **Rebuilds:** a rebuild runs only if |R| = m − M, so the rebuild has exactly m clauses of width ≤ s + 2 ≤ log₂ m + 1. Each rebuild is O(m log m) literals, with at most log₂ m rebuilds. Every input measured needs ≤ 1.
5. **Multiset comparison:** O(m log m) literal hashes.

**Total:** O(B log B) with average-case hashing. This matches AB1's doc.

**Tightness (`pad` family):** inputs with t = 1, width s, the units −1 … −s, one end clause, every variable present, and padding by duplicate units to M(s, 1) + 1 clauses. Every check passes, one rebuild of (s + 2)-wide clauses runs, and the comparison rejects.

| s | B | rebuilt literals | rebuilt literals / B | / (B log₂ B) |
|---|---|---|---|---|
| 3 | 262 | 246 | 0.94 | 0.117 |
| 6 | 3,890 | 6,156 | 1.58 | 0.133 |
| 9 | 46,163 | 101,394 | 2.20 | 0.142 |
| 12 | 491,633 | 1,376,280 | **2.80** | 0.148 |

Rebuilt literals per input byte grow by ≈ 0.2 per unit of s, and s ~ log₂ B. So **"O(B)" is false for AB1**, and Θ(B log B) is attained up to the slowly converging constant in the last column. The CPU follows: 0.72 s at s = 12.

### AB2 (adder chains: AA5.adder_build, M(s, t) = s + t(7s − 3))

1. **First pass:** O(B) with average-case hashing. Any input with n > 1.5m is rejected immediately, so n ≤ 1.5m afterwards.
2. **Width loop:** s = 1 … n, so ≤ 1.5m iterations of small-integer arithmetic: O(m log m) bit operations.
3. **End-set scans:** one full O(L) pass per **candidate**. A candidate is an s with s | n, n/s odd and ≥ 3, M(s, t) ≤ m, and units −1 … −s present. There are at most d(n) candidates (number of divisors), so the cost is **O(d(n) · L)**.
   * d(n) is not polylogarithmic: d(n) = n^{Θ(1/log log n)} infinitely often.
   * AB2's doc ("O(B log B) literal operations") omits this scan, so its stated bound is wrong.
4. **Rebuilds:** at most one per candidate whose |R| = m − M. Each is exactly m clauses of width ≤ 4, so O(m). Total O(d(n) · m); every input measured needs ≤ 1.
5. **Multiset comparison:** O(m) per rebuild.

**Attaining the scan cost (`divisor` family):** odd n with many divisors, units −1 … −n/3, every variable present, padded to m = 3.5n clauses so that M(s, t) ≤ m for every divisor.

| n | candidates | L | B | AB2 scan literals | = candidates × L | AB2 CPU | indexed scan literals | indexed CPU |
|---|---|---|---|---|---|---|---|---|
| 105 | 7 | 701 | 2,683 | 4,907 | 7.0 × | 0.3 ms | 701 | 0.35 ms |
| 3,465 | 23 | 23,101 | 98,804 | 531,323 | 23.0 × | 18 ms | 23,101 | 11 ms |
| 45,045 | 47 | 300,301 | 1.36 MB | 14,114,147 | 47.0 × | 0.51 s | 300,301 | 0.21 s |
| 135,135 | 63 | 900,901 | 4.18 MB | 56,756,763 | **63.0 ×** | **1.85 s** | 900,901 | 0.58 s |

**The fix (`ab2_indexed`, verdicts asserted equal to AB2's):** index the clauses by their variable set in one pass. Each candidate then reads only the bucket for its x_t, and the buckets of distinct candidates are disjoint (different variable sets). The scan becomes O(L) in total. Every row's scan literals equal L exactly.

### Hash tables: average vs worst case (both guards)

* **The attack:** CPython hashes ints modulo 2⁶¹ − 1 and does not randomize int hashes. So IDs v_i = 7 + i(2⁶¹ − 1) all collide, and the first pass's `set.add` costs Θ(k²) probes. Each such ID has ≥ 19 digits, so B ≥ 20k.

| k colliding IDs | B | AB1 / AB2 CPU | control (random IDs, same digit length) |
|---|---|---|---|
| 1,000 | 24 KB | 18 / 18 ms | 0.3 / 0.5 ms |
| 2,000 | 49 KB | 69 / 71 ms | 1.2 / 0.9 ms |
| 4,000 | 99 KB | 313 / 323 ms | 1.0 / 1.6 ms |
| 8,000 | 203 KB | **1,296 / 1,299 ms** | 2.4 / 2.6 ms |

The cost quadruples per doubling, i.e. Θ(L²) = Θ(B²) on this family. Both guards then reject (the support check fails), but only after the quadratic pass.

* **Consequence:** every bound above is an *average-case-hashing* bound. A worst-case O(B log B) guard must count distinct IDs and units without hashing attacker-chosen integers, for example:
  * by sorting the IDs: O(L log L) comparisons of O(D)-digit numbers, so O(B log B); or
  * by rejecting any ID > 1.5m before inserting it: members satisfy n ≤ (t + 1)s + t ≤ m for AB1 and n ≤ 1.5m for AB2, and IDs ≤ 1.5m < 2⁶¹ hash to themselves, so they cannot collide.

  The second is a one-line change to both guards; it is not applied here.
* **The final multiset comparisons** only ever see IDs ≤ n ≤ 1.5m, i.e. small ints. Their hashes are themselves and cannot be made to collide. Tuple hashes of clauses are not attacker-proof in principle, but no collision attack was built.

### Long literals and huge sparse IDs

* **Long literals (`long`):** `verify_model.read_dimacs` parses with int(). CPython's default `int_max_str_digits` = 4,300 rejects longer literals with a ValueError (4,301 digits: rejected in 0.3 ms). Up to the limit the parse costs 12–23 ns per byte (D = 100 … 4,300). The per-literal conversion is superlinear in D but capped by the limit, so parsing is O(B) with a constant set by 4,300.
  * If the limit is lifted (`sys.set_int_max_str_digits(0)`), the cost becomes O(B · D) in the worst case.
* **Sparse IDs (`sparse`, a member's largest variable renamed to 10^k):**
  * AB1 rejects after 4 width steps; AB2 rejects at the n > 1.5m test.
  * CPU grows only with the digit length: 0.06 ms at 11 digits, 0.14 ms at 4,001 digits. This is the O(D) big-integer arithmetic of (2), with no dependence on the magnitude of n.

### Maximal terminal exclusions (|R| = 2^s, `exclude`)

All are accepted, each with one rebuild of exactly m clauses:
* AB1 at s = 2 … 6 (t = 2): up to 1,606 clauses, 10 ms;
* AB2 at s = 2 … 8 (t = 4): up to 476 clauses, 2.7 ms. AB2 scans 1–3 candidates here.

The 2^s end clauses are part of m, so they add no cost beyond the stated bounds.

## Summary

| guard | stated bound | proven / attained here | counterexample to the stronger bound |
|---|---|---|---|
| AB1 | O(B log B) | O(B log B) average-hash; Θ(B log B) attained (pad) | O(B) fails: rebuilt literals / B grows with log B |
| AB2 | O(B log B) | O(d(n)·L + d(n)·m) average-hash; Θ(d(n)·L) attained (divisor, 63 × L) | the doc's O(B log B) fails; the indexed scan gives O(B log B) |
| both | — | Θ(B²) first pass with colliding int IDs | any hash-based "O(B)" is average-case only; rejecting IDs > 1.5m before hashing removes the attack |

## Files

* Code: `experiments/claude_ac12_guard_bounds.py`
* Results: `experiments/results/ac12-guard-bounds/run.jsonl`
