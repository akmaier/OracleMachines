# AR4 — untouched family, Futoshiki: the frozen union decides all 20 sources (n = 4–8), 0 wrong, no miss

Task (todo.md AR4, untouched family): Futoshiki (Latin squares with inequality clues between adjacent cells), seeded
n = 4–8 with a solution (SAT) and with one inequality reversed so that no solution exists (UNSAT; truth by exhaustive
search), through the frozen union up to a first miss.

**Verdict: no miss on the frozen range.** The union v7k23 decides all 20 blinded sources (n = 4–8, k = 0, 1). Every model and certificate replays ok under v11; 0 wrong.

| Size | SAT members | UNSAT members |
|---|---|---|
| n ≤ 6 | probSAT in ≤ 0.94 s (except n = 6, k = 1, by v67) | v67 in 2.0–7.6 s |
| n = 7 | v67, 5.5–5.9 s | v67, 5.5–5.9 s |
| n = 8 | final CDCL, about 5.9 s | final CDCL, about 5.9 s |

## Protocol (`experiments/claude_ar4_futoshiki.py`, frozen in `d44b578ac` before evaluation)

**Instances**, seeded `ar4:<n>:<k>`:

- a random Latin square (AQ4's seeded backtracking);
- each adjacent pair gets its true inequality with probability ½, with no given digits. This is the SAT member, solvable by construction.
- The UNSAT member reverses the first clue, in seeded order, for which an exhaustive search finds no solution.

**Truth search.** The exhaustive search propagates domains (Latin constraints and inequality bounds) and branches on a smallest domain. Each search is capped at 5M nodes, and none hit the cap.

**Changes made before the freeze:**

- The first row-major search hit its node cap at n = 8, so it was replaced by the propagating search. That search agreed with CDCL on all 36 test reversals.
- For n = 7, k = 1, no single reversal leaves the puzzle unsolvable. For that case, clues are reversed cumulatively in the same order; three were needed.

**Encoding:**

- a one-hot cell for each value, with a Latin exactly-one per row and column;
- a clue a < b becomes (¬x(a, v) ∨ ¬x(b, w)) for every v ≥ w.

**Blinding and protocol:**

- blinding as AC17 with seed `ar4:blind:<canonical hash>`;
- AG6's uniqueness check;
- the manifest was committed before the run;
- one 10 s clock per source, with v11 replay.

## Results

Results are in `experiments/results/ar4-futoshiki/` (`eval.json`, `eval.jsonl`). Load average was about 22–23.

| n | clauses | SAT (true clues) | UNSAT (reversed clue) |
|---|---|---|---|
| 4 | 466–486 | probSAT, 0.61 / 0.68 s | v67, 2.09 / 1.99 s |
| 5 | 1,125–1,215 | probSAT, 0.65 / 0.72 s | v67, 7.55 / 4.97 s |
| 6 | 2,253–2,442 | probSAT 0.94 s / v67 6.54 s | v67, 5.89 / 6.37 s |
| 7 | 4,214–4,326 | v67, 5.86 / 5.80 s | v67, 5.77 / 5.45 s |
| 8 | 7,440–7,836 | cdcl, 5.93 / 5.92 s | cdcl, 5.89 / 5.97 s |

## Conclusion

AR4 reaches no first miss on n = 4–8: 20 of 20 decided, 0 wrong.

Futoshiki stays within the union's reach through its generic routes. probSAT finds the small SAT members, v67 handles n ≤ 7, and the final CDCL takes over at n = 8, at about 6 s of the 10 s clock. A first miss would likely come at n = 9–10, where CDCL's time grows past the clock.
