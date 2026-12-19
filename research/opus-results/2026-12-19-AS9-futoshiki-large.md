# AS9 — Futoshiki n = 9–11 through the frozen union: 10 / 12 decided (0 wrong); first misses at n = 11 (one SAT, one UNSAT member)

Task (todo.md AS9, AR4 continuation): Futoshiki n = 9, 10, 11, seeded as AR4, with the truth from AR4's search or, where
that hits its cap, from checked solving, through the frozen union up to a first miss.

**Verdict: first misses at n = 11.** v7k23 decides 10 of the 12 blinded sources, 0 wrong, with every replay ok.

| n | SAT members | UNSAT members |
|---|---|---|
| 9, 10 | all decided: v67 in 4.9–6.4 s, one by the final CDCL at 8.4 s | all decided by v67, 4.7–6.1 s |
| 11 | k = 1 by CDCL at 8.1 s; **k = 0 times out** | k = 0 by v67 at 6.4 s; **k = 1 times out** |

The missed UNSAT member (n = 11, k = 1) is the one AT1's Latin route also could not decide: 37 cumulative reversals, with a 4,634-line refutation. The missed SAT member (n = 11, k = 0) is decided by AS2's Latin route in 0.78 s (AT1).

## Protocol (`experiments/claude_as9_futoshiki_large.py`, manifest committed before evaluation)

**Instances.** AR4's generator with seeds `ar4:<n>:<k>`, n = 9, 10, 11 and k = 0, 1.

**Truth for each candidate reversal.**

- First, AR4's exhaustive count with a node cap of 200,000.
- If the cap is hit, V89 decides, and is checked: a model on every clause, or a proof by `verify_rup_array`.
- The method is recorded per source:

  | Member | Truth by |
  |---|---|
  | n = 11, k = 1 | checked V89, after 54 of 143 tests were capped |
  | all others | exhaustive search |

**Blinding and protocol:**

- blinding with seed `as9:blind:<canonical hash>`;
- AG6's uniqueness check;
- one 10 s clock per source, with v11 replay.

## Results

Results are in `experiments/results/as9-futoshiki-large/` (`manifest.json`, `eval.json`, `eval.jsonl`). Load average was about 23–27.

| n | clauses | SAT (true clues) | UNSAT (reversed clue) |
|---|---|---|---|
| 9 | 12,141–12,231 | v67, 4.94 / 5.17 s | v67, 4.70 / 6.14 s |
| 10 | 18,585–18,915 | v67 6.37 s / cdcl 8.43 s | v67, 5.71 / 5.65 s |
| 11 | 27,324–29,370 | **timeout** / cdcl 8.15 s | v67 6.39 s / **timeout** |

## Conclusion

AS9 finds the union's first Futoshiki misses at n = 11. Up to n = 10 v67 carries the family, with the final CDCL as a backstop.

AS2's Latin route (AT8: n = 11 and 12 SAT in ≤ 3.2 s) would close the SAT miss. The hard UNSAT member needs CDCL time; V89 refutes it in 2.1 s on the canonical source (AS3), so a CDCL-first variant would likely decide it too.
