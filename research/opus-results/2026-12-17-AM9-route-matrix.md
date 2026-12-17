# AM9 — complement audit of the four new routes together: each fires only on its own family; 0 wrong on 196 sources

Task (todo.md AM9): the four new routes together (AK2 linear, AK6 Mycielski, AL8 clique, AL10 parity) on every panel
source of today (AD4, AK2, AH4, AI4, AJ4, AK4, AK11, AK12, AL4). Each should fire only on its own family, combined
decisions should grow by exactly the per-family counts, and there should be 0 wrong answers.

**Verdict: confirmed.**

- **Every route runs on all 196 sources.** No route fires outside its family, and none of the 784 route runs gives a wrong answer.
- **Declines are cheap:** at most 0.13 s per route and source.
- **Combined decisions.** Over the frozen union's recorded decisions, the routes add exactly the known misses:
  - AH4's M6 (Mycielski route);
  - AK12's n = 9, 10, 13, 14 (parity route);
  - AD4's 17 CDCL-timeout chains, which AK5 recorded the union missing (linear route).

## Firing matrix

Number of sources on which each route returned a checked decision. Results are in `experiments/results/am9-route-matrix/` (`run.json`, `run.jsonl`).

| family (sources) | linear | Mycielski | clique | parity |
|---|---|---|---|---|
| AD4 affine chains (72) | **72** | 0 | 0 | 0 |
| AK2 affine chains (48) | **48** | 0 | 0 | 0 |
| AH4 Mycielski (8) | 0 | **4** (the UNSAT ones) | 0 | 0 |
| AI4 van der Waerden (12) | 0 | 0 | 0 | 0 |
| AJ4 van der Waerden (6) | 0 | 0 | 0 | 0 |
| AK4 queens (8) | 0 | 0 | **2** (Q5/4, Q7/6) | 0 |
| AK11 random graphs (20) | 0 | 0 | **7** (ω > k) | 0 |
| AK12 graceful cycles (12) | 0 | 0 | 0 | **6** (the UNSAT ones) |
| AL4 Golomb (10) | 0 | 0 | 0 | 0 |

**Wrong answers:** 0 for every route.

**Maximum decline CPU:** linear 0.03 s, Mycielski 0.13 s, clique 0.07 s, parity 0.06 s.

## Decisions added over the union

Where the panels recorded the frozen union's decisions on the same bytes (AH4, AI4, AJ4, AK4, AK12, AL4, AK11):

| family | union missed | routes add |
|---|---|---|
| AH4 | M6/5 | 1 (Mycielski) |
| AK12 | n = 9, 10, 13, 14 | 4 (parity) |
| AK4 | Q6/6, Q8/8, Q8/9 | 0. The clique route's two firings (Q5/4, Q7/6) were already decided by the union, slowly (4.5 s and 9.2 s); the misses need more than a clique (AL2: symmetry; AL3: TabuCol). |
| AK11 | none | 0 |
| AI4, AJ4, AL4 | several | 0 (no route covers these families) |

**AD4:** AK5 recorded the union on the 17 CDCL-timeout chains and it decided none. The linear route decides all 17.

## Protocol (`experiments/claude_am9_route_matrix.py`, frozen before the run)

- **Sources** are regenerated from their modules and blinding seeds; AD4 and AK2 are renamed by their frozen builds.
- **Each route** runs in its own 10 s CPU slice:
  - linear: `AK2.arm`;
  - Mycielski: `AK6.timed`;
  - clique: `AL8.route` in a slice;
  - parity: `AL10.timed`.
- **A route fires** when it returns a checked decision: v14, v13 or v4 certificates, or an evaluated model.

Load average was about 24–25.

## Conclusion

AM9 is **confirmed**. The four routes are disjoint in what they fire on, each matches only its own family, there are no wrong answers, and declines cost at most 0.13 s. Added to the union they decide exactly the misses in their families: M6, graceful n = 9, 10, 13, 14, and AD4's 17 chains. They leave every other decision unchanged.
