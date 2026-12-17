# AK12 — graceful cycles (untouched family): the union decides 7 of 12; first misses n = 9 (UNSAT) and n = 16 (SAT); the parity certificate was not built

Task (todo.md AK12): graceful labelling of cycles C_n, a family no file mentions. C_n is graceful iff n ≡ 0 or 3 (mod 4).
The frozen union should decide n = 5–16 (SAT and UNSAT) up to a first miss, and a parity argument should certify the
UNSAT cases for all n.

**Result.**

- v7k23 decides 7 of 12 blinded sources, all replayed by v11, none wrong.
- **First UNSAT miss: n = 9.** The union refutes only n = 5 and 6, then misses all of 9, 10, 13 and 14.
- **First SAT miss: n = 16.** It finds labellings for 7, 8, 11, 12 and 15.
- **The parity certificate (the "all n" half) was not built.** See below.

## Protocol (frozen at the AK12 in-progress commit, before the union run)

All code is in `experiments/claude_ak12_graceful_cycles.py`.

**Family.** C_n with vertex labels in 0..n, distinct, whose edge differences are exactly 1..n. Truth is by Rosa's theorem, and a brute-force search confirmed it for n = 5–10.

**Encoding.**

- x(v, a): at-least-one and pairwise at-most-one per vertex, and at-most-one per label (injective).
- y(e, d): at-least-one and at-most-one per edge, and also per label, so the edge labels are a bijection onto 1..n.
- Channel clauses: (¬x(u,a) ∨ ¬x(v,b) ∨ y(e, |a−b|)).

**Instances:** n = 5–16, 12 sources with 400–12,456 clauses.

**Blinding:** as AC17, with seed `ak12:blind:`. AG6's uniqueness check passed. The manifest (`0af61c81…`) was committed first.

**Arm:** v7k23 with one 10 s CPU clock and v11 replay. Load average was about 20–22.

## Results

Results are in `experiments/results/ak12-graceful-cycles/eval.json` (`89921ef6…`) and `eval.jsonl`.

| n | truth | clauses | v7k23 | route | CPU | replay |
|---|---|---|---|---|---|---|
| 5 | UNSAT | 400 | certified | cdcl_first | 0.66 s | cert ok |
| 6 | UNSAT | 681 | certified | cdcl_first | 1.06 s | cert ok |
| 7 | SAT | 1,071 | certified | cdcl_first | 0.56 s | model ok |
| 8 | SAT | 1,588 | certified | cdcl_first | 0.56 s | model ok |
| **9** | **UNSAT** | 2,250 | **timeout** | — | 10.0 s | — |
| 10 | UNSAT | 3,075 | timeout | — | 10.0 s | — |
| 11 | SAT | 4,081 | certified | cdcl_first | 0.97 s | model ok |
| 12 | SAT | 5,286 | certified | cdcl_first | 1.49 s | model ok |
| 13 | UNSAT | 6,708 | timeout | — | 10.0 s | — |
| 14 | UNSAT | 8,365 | timeout | — | 10.0 s | — |
| 15 | SAT | 10,275 | certified | v67 | 7.22 s | model ok |
| **16** | **SAT** | 12,456 | **timeout** | — | 10.0 s | — |

## The parity certificate (not built)

**Rosa's argument.** Every vertex lies on two edges, so the edge labels sum to an even number. But 1 + … + n is odd for n ≡ 1, 2 (mod 4).

**No existing verifier kind can state it on this encoding:**

- **`eo_xor`** sums exactly-one groups. The label side, "each odd d is used by exactly one edge", is such a group. The vertex side, "an edge's label parity is the XOR of its endpoints' label parities", is not; it links x and y only through the channel clauses.
- **`gf2_cover` (v14)** needs the parity expansions as source clauses, and the encoding has none.
- **v13 extended RUP** can express it:
  - **Parity definitions.** Define P(v) = OR of x(v, a) over odd a, and Q(e) = OR of y(e, d) over odd d.
  - **Per edge.** Q(e) ↔ P(u) ⊕ P(v) takes O(n) helper lines per clause.
  - **Around the cycle.** The cycle sum of the Q(e) is 0, via XOR accumulators with case splits.
  - **Grid double counting.** Equating that sum with the number of odd labels means reassociating XOR over the n × n/2 grid of y variables. With bounded-width steps, this is the expensive part.

That last step was not attempted in this round.

**What the misses show.** The union refutes only n = 5 and 6. From n = 9 on, the parity structure is invisible to its routes, so the UNSAT half of this family is a clean target for a parity / double-counting route.

## Conclusion

On graceful cycles the union:

- decides 7 of 12 within 10 s, 0 wrong;
- first misses UNSAT at n = 9 (and every UNSAT member after it);
- first misses SAT at n = 16.

The all-n parity certificate remains open. It needs extension variables and an XOR double-counting step that no verifier kind here supports cheaply.
