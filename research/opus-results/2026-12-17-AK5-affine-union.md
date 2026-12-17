# AK5 — complement audit: the frozen union decides none of AD4's 17 CDCL-timeout affine chains

Task (todo.md AK5): the frozen union v7k23 on AD4's 17 UNSAT sources where CDCL timed out (renamed as in AD4) decides
none, since no route has the reachability rule.

**Verdict: confirmed.** All 17 sources time out at 10 s, with no route firing, no decision and nothing wrong. AD4's
reachability rule decides each of them in at most 5.2 s, and AK2's linear rule would as well.

## Protocol (frozen at `15247d416`, before the run)

All code is in `experiments/claude_ak5_affine_union.py`.

- **Sources:** every AD4 panel row whose CDCL result was a timeout, regenerated with AD4's frozen build. The seed and signed permutation are the same, and the clause count was asserted equal.
- **Arm:** v7k23 (`experiments.claude_x257_cdcl_first`) with one 10 s CPU clock per source (`AE6.call`). Any decision would be replayed by v11.

## Results

Results are in `experiments/results/ak5-affine-union/` (`run.json`, `run.jsonl`). Load average was about 23–25.

| s | d | sources | clauses | v7k23 | AD4 rule |
|---|---|---|---|---|---|
| 10 | 6 | 2 | 3,274–3,914 | timeout ×2 | UNSAT |
| 12 | 4 / 6 | 4 | 6,316–7,276 | timeout ×4 | UNSAT |
| 14 | 2 / 4 / 6 | 5 | 8,926–11,230 | timeout ×5 | UNSAT |
| 16 | 2 / 4 / 6 | 6 | 15,892–17,360 | timeout ×6 | UNSAT |

That is 0 / 17 decided by the union: 17 timeouts, none of them with a route.

## Reading

The union's routes (w8, v67, probsat, structural capacity routes, CDCL-first) have neither a layered reachability rule nor GF(2) reasoning. On this family:

- its CDCL components behave like V89, which already timed out;
- its structure routes do not match XOR-chain layers.

The 17 sources are therefore a clean complement. They are decided by AD4's rule (v11 certificates) and AK2's linear rule (v14), and by nothing in the union. Adding either rule as a route would close them.
