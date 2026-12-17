# AM4 — open knight's tours (untouched family): the union decides n = 3, 4, 5; first SAT miss n = 6; no UNSAT miss

Task (todo.md AM4): open knight's tours on n × n boards, a family no file mentions. There are none for n = 2–4 and tours
for n ≥ 5. The frozen union should decide n = 3–7 up to a first miss. Protocol frozen first.

**Result:** v7k23 decides 3 of 5 blinded sources, all replayed by v11, none wrong.

- **UNSAT members:** both refuted (n = 3 in 0.64 s, n = 4 in 1.46 s), so there is no UNSAT miss.
- **SAT members:** n = 5 is found in 0.87 s.
- **First SAT miss: n = 6** (46,692 clauses). n = 7 (117,698 clauses) also times out.

## Protocol (frozen at `cf132f45c`, before the union run)

All code is in `experiments/claude_am4_knights_tour.py`.

- **Encoding:** a Hamiltonian path in the knight graph, position-time.
  - p(v, t): cell v is visited at step t.
  - Exactly one cell per step and exactly one step per cell (at-least-one + pairwise at-most-one).
  - Successor clauses (¬p(v, t) ∨ OR of p(w, t+1) over knight neighbours w).
- **Truth:** a tour exists iff n = 1 or n ≥ 5.
- **Instances:** n = 3–7 (3 and 4 UNSAT, 5–7 SAT), 5 sources with 738–117,698 clauses.
- **Blinding:** as AC17, with seed `am4:blind:`. AG6's uniqueness check passed. The manifest (`308514f5…`) was committed first.
- **Arm:** v7k23 with one 10 s CPU clock and v11 replay. Load average was about 23–25.

## Results

Results are in `experiments/results/am4-knights-tour/eval.json` (`4ff94f30…`) and `eval.jsonl`.

| n | truth | clauses | v7k23 | route | CPU | replay |
|---|---|---|---|---|---|---|
| 3 | UNSAT | 738 | certified | cdcl_first | 0.64 s | cert ok |
| 4 | UNSAT | 4,112 | certified | cdcl_first | 1.46 s | cert ok |
| 5 | SAT | 15,650 | certified | cdcl_first | 0.87 s | model ok |
| **6** | **SAT** | 46,692 | **timeout** | — | 10.0 s | — |
| 7 | SAT | 117,698 | timeout | — | 10.0 s | — |

**Notes.**

- The position-time encoding grows as n⁶ clauses, through the pairwise at-most-one constraints over n² cells and n² steps. From n = 6 on, the union's generic routes spend most of the clock just on the formula's size.
- The UNSAT members are easy: on 3 × 3 the centre cell is isolated, and 4 × 4 is refuted by CDCL in 1.5 s.
- A constructive SAT route would close the SAT misses, since Warnsdorff's heuristic finds tours on these boards instantly.

## Conclusion

On open knight's tours the union decides n = 3, 4 (UNSAT) and n = 5 (SAT) within 10 s. Its first miss is the SAT member n = 6, and n = 7 is missed too. There is no UNSAT miss in the panel.
