# AN5 — complement audit: the graceful pair (parity + SAT route) decides all 12 graceful cycles and fires on nothing else among 206 sources

Task (todo.md AN5): AL10's parity route and AM12's SAT route together decide all 12 graceful cycles, and fire on nothing
else among AM9's 196 sources plus AM4's and AM10's sources.

**Verdict: confirmed.**

| Sources | Result |
|---|---|
| AK12's 12 graceful cycles | all decided: 6 UNSAT by the parity route (v13-checked), 6 SAT by the SAT route (checked models) |
| The other 194 | neither route fires |
| Wrong answers | 0 |
| Decline cost | at most 0.062 s |

Among the 194 are AM10's graceful complete graphs, which use the same kind of encoding.

## Protocol (`experiments/claude_an5_graceful_routes_audit.py`, frozen before the run)

**Sources (206):**

- AM9's 196: AD4 72, AK2 48, AH4 8, AI4 12, AJ4 6, AK4 8, AK11 20, AK12 12, AL4 10;
- AM4's 5 knight's-tour sources and AM10's 5 graceful-complete sources.

All are regenerated with their frozen builds and blindings.

**Routes.** Each runs in its own 10 s slice:

- `AL10.timed` (parity route);
- `AM12.route` (SAT route).

A route fires when it returns a checked decision. Load average was about 25.

## Results

Results are in `experiments/results/an5-graceful-routes-audit/` (`run.json`, `run.jsonl`).

| family | sources | fired | outcomes (parity / SAT route) |
|---|---|---|---|
| AK12 graceful cycles | 12 | **12** | UNSAT / declined ×6; declined / SAT ×6 |
| AM10 graceful K_n | 5 | 0 | declined / declined ×5 |
| AD4, AK2, AH4, AI4, AJ4, AK4, AK11, AL4, AM4 | 189 | 0 | declined |

**Why AM10 is declined.** Its sources share the graceful encoding, but both routes recognize only *cycles*.

- The vertex clauses have width q + 1, not n + 1.
- There are q + q groups of width q, not 2n groups of width n.

So the recognizer's first test fails. Extending the routes to Eulerian graphs (AN1's certificate) would need a general graph recognizer.

## Conclusion

AN5 is **confirmed**. The two graceful routes decide every graceful cycle in the panel, 6 UNSAT and 6 SAT, all checked, including the union's five misses. They fire on none of the other 194 sources across 11 families, with no wrong answers and declines of at most 0.06 s.
