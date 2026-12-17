# AS5 — complement audit: AR8's nonogram route fires only on AP4's 6 solvable members among 286 sources (0 wrong); declines are linear in input size, so 45 small-input declines exceed 0.1 s

Task (todo.md AS5): AR8's nonogram route on all panel sources (AN8's 220 plus AO4, AO11, AN11, AP4, AQ4 and AR4). It
should fire only on AP4's solvable members, with 0 wrong and declines under 0.1 s, except on inputs over 100k clauses.

**Verdict: firing confirmed; decline time refuted.**

- **Firing.** On 286 sources the route fires exactly 6 times, on AP4's 6 solvable members, each with a model checked on every clause. It declines everything else, including AP4's count-mismatch members, AQ4's Skyscrapers and AR4's Futoshiki. 0 wrong.
- **Decline time.** 45 of the 265 declines on inputs of at most 100k clauses take more than 0.1 s, at most 0.43 s:

  | Family | Slow declines | Input size |
  |---|---|---|
  | AK2 | 35 | 29k–92k clauses |
  | AO4 | 4 | |
  | AO11 | 4 | |
  | AM4 | 1 | |
  | AN11 | 1 | |

  Each of these inputs has at least 12k clauses.
- **Large inputs.** Declines on the 15 inputs over 100k clauses take 0.40–1.73 s.

**Cause.** The decoding first builds occurrence lists and the binary-clause set for the whole input, and only then looks for placement groups. Its decline cost is therefore about 4–5 µs per clause, whatever the family. A cheap pre-test would make declines constant-time on most families: AP4's encoding has binary at-most-one cliques under every long at-least-one clause, so the test could look for one such group before building anything.

## Protocol (`experiments/claude_as5_nonogram_audit.py`)

- **Sources:** regenerated with their frozen builds and blindings (`AM9.load`).
- **Run:** `AR8.route` in a 10 s slice (`AN8.slice_`), on 3 worker processes.

Results are in `experiments/results/as5-nonogram-audit/` (`run.json`, `run.jsonl`). Load average was about 22–23.

| family | sources | fired |
|---|---|---|
| AP4 nonograms | 12 | **6** (all solvable members, SAT) |
| the 17 other families | 274 | 0 |

## Conclusion

AS5 is **confirmed on firing**: the nonogram route is specific to AP4's encoding and never answers wrongly. It is **refuted on decline time**: a decline costs time proportional to input size, about 0.4 s at 90k clauses, so the route should sit behind a cheap structural pre-test before it joins a portfolio.
