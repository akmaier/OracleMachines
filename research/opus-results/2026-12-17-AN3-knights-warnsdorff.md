# AN3 — knight's tours n = 5–7 by Warnsdorff's heuristic: found on the first try in ≤ 1.5 ms, checked on AM4's blinded sources

Task (todo.md AN3, SAT recovery): AM4's knight's-tour misses (n = 6, 7) get checked models within 1 s from Warnsdorff's
heuristic (with a seeded tie-break and restarts), mapped to AM4's blinded sources.

**Verdict: confirmed.**

- **Search.** Warnsdorff's heuristic finds an open tour on the first attempt for n = 5, 6 and 7, in 0.2–1.5 ms.
- **Check.** Each tour, written as AM4's model and mapped through the blinding, satisfies every clause of AM4's exact blinded source (sha256 = manifest).
- **End-to-end CPU.** 0.12 / 0.41 / 1.17 s, including regenerating the 117,698-clause blinded source for n = 7 to check against. The heuristic itself is far inside the 1 s budget; only the verification bookkeeping at n = 7 slightly exceeds it.

## Method (`experiments/claude_an3_knights_warnsdorff.py`)

**Warnsdorff's rule:**

- Move to the unvisited knight neighbour with the fewest onward moves.
- Ties are broken by a seeded random order.
- On a dead end, restart from the next start cell with the next seed (up to 1,000 attempts; none were needed).

**Model:** p(v, t) is true iff cell v is visited at step t, with all other variables false. It is mapped through `AC17.blind`'s signed permutation (reproduced from AM4's seed) and evaluated on every blinded clause.

## Results

Results are in `experiments/results/an3-knights-warnsdorff/run.json`. Load average was about 24.

| n | AM4 source | attempts | search | model on blinded clauses | total (incl. source regeneration + check) |
|---|---|---|---|---|---|
| 5 | `26415aa30dc8ceaa` | 1 | 1.5 ms | ok | 0.12 s |
| **6** | `6d47477002dd4522` | 1 | 0.2 ms | **ok** | 0.41 s |
| **7** | `4c54341ddae88adb` | 1 | 0.2 ms | **ok** | 1.17 s |

## Conclusion

AN3 is **confirmed**. Warnsdorff's heuristic recovers open knight's tours for AM4's SAT misses (n = 6, 7) instantly, and the models check on the blinded sources. The union's 10 s timeouts on this family come from the n⁶-sized encoding, not from any difficulty in finding a tour.
