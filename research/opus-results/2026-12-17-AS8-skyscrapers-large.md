# AS8 — Skyscrapers n = 7, 8 (truth by checked solving): the frozen union decides all 8 (0 wrong), every one by the final CDCL at 7.7–9.6 s

Task (todo.md AS8, AQ4 continuation): Skyscrapers n = 7, 8, with the truth from checked solving instead of exhaustive search (V89 models, or RUP proofs checked by `verify_rup_array`), through the frozen union up to a first miss.

**Verdict: no miss, but at the edge.** v7k23 decides all 8 blinded sources (n = 7, 8; k = 0, 1; SAT and UNSAT), every one by its final CDCL step:

| n | CPU of 10 s |
|---|---|
| 7 | 7.7–7.9 s |
| 8 | 8.6–9.6 s |

All models and certificates replay ok under v11; 0 wrong.

The n = 8 SAT members are decided at 9.25 and 9.56 s, so a first miss is very likely at n = 9, or already at n = 8 under a higher load. The load here was about 25–30, higher than in AQ4's run.

## Protocol (`experiments/claude_as8_skyscrapers_large.py`, frozen in `ebed3771a` before evaluation)

- **Instances:** AQ4's generator and encoding with seeds `aq4:<n>:<k>`.
  - The SAT member uses all true clues.
  - The UNSAT member uses the first changed clue, in AQ4's seeded order, for which V89 refutes the encoding with a checked proof. The first candidate worked for every member, refuted with 3–11 lines.
- **Blinding:** seed `as8:blind:<canonical hash>`.
- **Checks:** AG6's uniqueness check, with the manifest committed before the run.
- **Run:** one 10 s clock per source, with v11 replay.

## Results

Results are in `experiments/results/as8-skyscrapers-large/` (`eval.json`, `eval.jsonl`).

| n | clauses | SAT (true clues) | UNSAT (changed clue) |
|---|---|---|---|
| 7 | 21,686 | cdcl, 7.92 / 7.74 s | cdcl, 7.89 / 7.87 s |
| 8 | 34,272 | cdcl, 9.25 / 9.56 s | cdcl, 8.56 / 8.65 s |

## Conclusion

AS8 reaches no miss at n = 7, 8. The union's reach on Skyscrapers rests entirely on its last-resort CDCL, which here starts after about 7 s of gates and structural routes.

This family is a natural beneficiary of AR6 / AS6's CDCL-first variants. The UNSAT members' refutations are tiny (3–11 lines), so a CDCL step placed earlier would decide them in well under a second.
