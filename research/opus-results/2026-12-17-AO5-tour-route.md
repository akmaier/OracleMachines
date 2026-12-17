# AO5 — a knight's-tour route from blinded clauses fires only on AM4's three SAT tours (224 sources, 0 wrong); the magic-square route was not built

Task (todo.md AO5, a complement audit): AN3's tour route and AO3's magic route, added as union routes, should fire only
on their own families across all of today's panel sources (AM9's 196 + AM4, AM10, AN4, AN11), with 0 wrong and declines
under 0.1 s.

**Verdict: partly confirmed.**

| Part | Result |
|---|---|
| **Tour route** | Fires exactly on AM4's three SAT members (n = 5, 6, 7) with checked models in 0.05–0.32 s. Declines the two UNSAT members (n = 3, 4) and all 219 other sources. 0 wrong. |
| Decline time | at most 0.113 s; 1 of 221 declines exceeds 0.1 s |
| **Magic route** | **Not built** |

**Why no magic route.** Turning AN11's encoding back into numeric cell values from blinded clauses requires decoding the partial-sum gadgets, i.e. which value group means which number. That was not attempted. AO3's constructions work only through the known blinding map, not as a route from blinded clauses.

## Tour route (`experiments/claude_ao5_tour_route.py`, frozen before the run)

It uses literal space only.

1. **Groups.** The width class with exactly 2N clauses of width N is the exactly-one family; every literal lies in exactly two groups.
2. **Successor clauses** (¬h ∨ tails, the tails sharing one group):
   - A group whose literals, as heads, all point to one tail group is a step group; the last step has none. A group whose literals point to many tail groups is a cell group.
   - The steps form a chain.
3. **Knight graph and search.** Head cell → tail cells gives the knight graph. Warnsdorff (seeded ties, up to 200 restarts) finds a Hamiltonian path.
4. **Model.** Each (cell, step) literal is set and the model checked on every clause.

The first version mis-identified step 0 (never a tail group) and declined everything. It was fixed before the panel ran.

## Results

Results are in `experiments/results/ao5-tour-route/` (`run.json`, `run.jsonl`). Load average was about 22.

| sources | fired | wrong | decline max |
|---|---|---|---|
| AM4 knight's tours (5) | **3** (n = 5, 6, 7: SAT, checked, 0.048 / 0.126 / 0.316 s) | 0 | 0.015 s (n = 3, 4) |
| 219 others (AM9's 196, AM10, AN4, AN11) | 0 | 0 | 0.113 s |

## Conclusion

AO5 is **partly confirmed**. The knight's-tour route recovers the tour structure from blinded clauses and fires only on AM4's SAT members, including the union's misses n = 6 and 7, with checked models and no wrong answer. One decline took 0.113 s, just over the 0.1 s target.

The magic-square route was not built, because value decoding from the sum gadgets is still missing. That half of the row is open.
