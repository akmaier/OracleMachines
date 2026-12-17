# AM10 — graceful complete graphs: the union decides only K3 and K4 (SAT); Rosa's parity certificate refutes K5 and K7 (v13, ≤ 6.2 s); K6 stays open

Task (todo.md AM10): graceful complete graphs K_n (graceful iff n ≤ 4, Golomb's theorem). The union should decide
n = 3–7 up to a first miss, and AL1-style counting should certify n = 5.

**Result.**

- **Union:** v7k23 decides 2 of 5 blinded sources (K3, K4; both SAT), none wrong. **First miss: K5** (UNSAT), and K6 and K7 are missed too.
- **Parity certificate:** AL1's Rosa argument, generalised to graphs whose vertices all have even degree, refutes **K5** (3,353 lines) and **K7** (21,598 lines). Both are accepted by v13 in 0.48 s and 6.2 s.
- **K6 is not covered by parity:** each vertex has odd degree 5. Its UNSAT-ness is Golomb's ruler argument, which no route here encodes.

**On "untouched".** Graceful complete graphs had not been run before, but the encoding is AK12's generalised to any graph, so this is a sibling of the graceful-cycle family.

## Protocol (`experiments/claude_am10_graceful_complete.py`, frozen at `71cce8e97`)

**Encoding** (AK12's, for any graph with q edges):

- x(v, a), a ∈ 0..q: exactly one per vertex, at most one vertex per label;
- y(e, d), d ∈ 1..q: exactly one per edge, exactly one edge per label;
- channel clauses.

**Instances:** K3 to K7 (q = 3, 6, 10, 15, 21): 5 sources with 93–20,650 clauses.

**Blinding:** as AC17, with seed `am10:blind:`. AG6's uniqueness check passed. The manifest (`4b1f7132…`) and the certificate results were committed before the union run.

**Arm:** v7k23 with one 10 s CPU clock and v11 replay. Load average was about 24.

**Parity certificate** (`parity_certificate`, run as `certify`):

- AL1's per-edge facts, rows, columns and grid double count, with the number of edges = labels = q.
- The cycle sum is replaced by an **Eulerian accumulation**: S_k = Q(e₀) ⊕ … ⊕ Q(e_(k−1)), with the fact S_k ⊕ XOR of P(v) over the vertices of odd partial degree = 0.
- When all degrees are even, S = 0 at the end. The double count gives S = m mod 2, with m = #odd labels in 1..q.
- That contradicts when q(q + 1)/2 is odd: 55 for K5, 231 for K7.

## Results

Results are in `experiments/results/am10-graceful-complete/`: `eval.json` (`2995be0f…`), `eval.jsonl` and `certify.json`.

| n | truth | clauses | v7k23 | route | CPU | parity certificate (v13) |
|---|---|---|---|---|---|---|
| 3 | SAT | 93 | certified | probsat | 0.75 s | — |
| 4 | SAT | 574 | certified | cdcl_first | 0.55 s | — |
| **5** | **UNSAT** | 2,410 | **timeout** | — | 10.0 s | **accepted**: 495 defs, 3,353 lines, build 0.23 s + check 0.25 s |
| 6 | UNSAT | 7,746 | timeout | — | 10.0 s | not applicable (odd degrees) |
| 7 | UNSAT | 20,650 | timeout | — | 10.0 s | **accepted**: 2,419 defs, 21,598 lines, build 2.9 s + check 3.2 s |

## Conclusion

On graceful complete graphs the union decides only the two SAT members. **Its first miss is K5.**

Rosa's parity argument certifies K5 and K7, the odd n with q(q + 1)/2 odd, in at most 6.2 s. **K6** has odd degrees, so parity says nothing; it needs Golomb's perfect-ruler argument, which stays open here.
