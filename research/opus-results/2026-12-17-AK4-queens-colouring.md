# AK4 — queens-graph colouring (untouched family): the union decides 5 of 8; first misses Q6 UNSAT and Q8 SAT

Task (todo.md AK4): colouring of the n × n queens graph, a family no file mentions. The frozen union should decide
queen n at χ − 1 colours (UNSAT) and at χ colours (SAT) for n = 5–8, up to a first miss. Protocol frozen first.

**Result:** v7k23 decides 5 of 8 blinded sources, all replayed by v11, none wrong.

- **First UNSAT miss: Q6 with 6 colours.** It is the only UNSAT member here that a row-clique pigeonhole argument cannot settle, because χ(Q6) = 7 exceeds the clique size 6.
- **First SAT miss: Q8 with 9 colours.**
- **Q8 with 8 colours** (UNSAT, the DIMACS benchmark queen8_8) also times out.

## Protocol (frozen at `d5cc9da80`, before the union run)

All code is in `experiments/claude_ak4_queens_colouring.py`.

- **Graph Q_n:** cells of the n × n board, adjacent iff a queen moves between them. The edge counts (160, 290, 476 and 728 for n = 5–8) equal the DIMACS queen benchmarks.
- **Chromatic numbers:** χ = 5, 7, 7 and 9 for n = 5, 6, 7 and 8.
- **Encoding:** AH4's `colouring` (ALO, pairwise AMO, an edge-colour conflict).
- **Instances:** k = χ − 1 and k = χ, 8 sources in all.
- **Blinding:** as AC17, with seed `ak4:blind:` + canonical hash. AG6's uniqueness check passed. The manifest (`2b206562…`) was committed before evaluation.
- **Arm:** v7k23 with one 10 s CPU clock per source, and v11 replay.

## Result

Results are in `experiments/results/ak4-queens-colouring/eval.json` (`09bf8170…`) and `eval.jsonl`.

| graph | colours | truth | clauses | v7k23 | route | CPU | replay |
|---|---|---|---|---|---|---|---|
| Q5 | 4 | UNSAT | 815 | certified | v67 | 4.54 s | cert ok |
| Q5 | 5 | SAT | 1,075 | certified | cdcl_first | 0.73 s | model ok |
| **Q6** | **6** | **UNSAT** | 2,316 | **timeout** | — | 10.0 s | — |
| Q6 | 7 | SAT | 2,822 | certified | cdcl | 8.99 s | model ok |
| Q7 | 6 | UNSAT | 3,640 | certified | cdcl | 9.16 s | cert ok |
| Q7 | 7 | SAT | 4,410 | certified | cdcl_first | 0.76 s | model ok |
| Q8 | 8 | UNSAT | 7,680 | timeout | — | 10.0 s | — |
| **Q8** | **9** | **SAT** | 8,920 | **timeout** | — | 10.0 s | — |

**First miss.** UNSAT at Q6 (6 colours); SAT at Q8 (9 colours).

## Observations

- **The decided UNSAT members are pigeonhole instances in disguise.** In Q5 (4 colours) and Q7 (6 colours), any row is a clique larger than k. Even so, they took v67 4.5 s and CDCL 9.2 s. No pigeonhole or capacity route fired, because the row cliques are hidden among about 3,000 other clauses of the same shape.
- **Q6 with 6 colours has no such clique** (the cliques are of size 6 = k). Its refutation needs the global structure, which is why it is the first miss.
- **Two decisions sat at 9.0 and 9.2 s** with load 22–35 from other host processes (20 cores). At a quieter load they might be safe, or might not; the margins are too thin to call the Q6 SAT / Q7 UNSAT boundary stable.
- **Follow-ups this suggests:**
  - a clique-pigeonhole route (find a k + 1 clique in the recovered graph; the capacity certificates already exist), for the disguised members;
  - DSATUR-style colouring as a SAT route for Q8 with 9 colours.

## Conclusion

On queens-graph colouring the union decides 5 of 8 within 10 s. It misses Q6 with 6 colours (UNSAT, the first non-clique member), Q8 with 8 colours, and Q8 with 9 colours (the first SAT miss).
