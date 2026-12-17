# AK11 — complement audit: the Mycielski route fires only on Mycielski sources and changes exactly one decision (M6)

Task (todo.md AK11): a Mycielski route (AK6) added to v7k23 fires only on Mycielski sources. On AH4's 8 sources plus 20
random-graph colouring sources (k = χ − 1, χ), it changes no decision outside AH4's UNSAT sources, with 0 wrong.

**Verdict: confirmed.**

| Measure | Result |
|---|---|
| Route fired | 4 of 4 Mycielski UNSAT sources; 0 of 4 Mycielski SAT sources; 0 of 20 random-graph sources |
| Changed decisions | exactly one: AH4 M6 at 5 colours, from timeout to UNSAT in 3.19 s |
| Decided | union + route 28 / 28; union 27 / 28 |
| Wrong | 0 for both arms |
| Decline cost | at most 7 ms, so the route never pushes another decision past the clock |

## Protocol (frozen at the AK11 in-progress commit, before the run)

All code is in `experiments/claude_ak11_route_audit.py`. Both arms run on the same blinded sources.

**Arms.**

- **union:** v7k23 with one 10 s CPU clock (`AE6.call`) and v11 replay.
- **union + route:** AK6's frozen route first, inside the same clock, as a v13-checked UNSAT or a decline. On a decline, the union's own run follows, and the decline time is added to its CPU.

**Sources.**

- AH4's eight blinded sources (sha256 = AH4's manifest).
- 20 random-graph colourings:
  - 10 graphs G(n, 0.45) with n = 10–19 (seed `ak11:graph:i`);
  - χ by exact backtracking (4 or 5 here);
  - each graph at k = χ − 1 and k = χ, with AH4's encoding, blinded as AC17 (seed `ak11:blind:`).

Load average was about 20–22.

## Results

Results are in `experiments/results/ak11-route-audit/` (`run.json`, `run.jsonl`).

| source | colours | truth | route | union (route, CPU) | union + route | changed |
|---|---|---|---|---|---|---|
| M3 | 2 | UNSAT | UNSAT 0.001 s | w8 0.91 s | mycielski | no |
| M4 | 3 | UNSAT | UNSAT 0.016 s | v67 1.08 s | mycielski | no |
| M5 | 4 | UNSAT | UNSAT 0.16 s | v67 6.15 s | mycielski | no |
| **M6** | **5** | **UNSAT** | **UNSAT 3.19 s** | **timeout** | **mycielski** | **yes** |
| M3–M6 | χ | SAT | declined ≤ 0.007 s | probsat 0.56–0.60 s | probsat | no |
| 10 random graphs | χ − 1 | UNSAT | declined ≤ 0.002 s | v67 / cdcl_first 0.53–1.69 s | same | no |
| 10 random graphs | χ | SAT | declined ≤ 0.002 s | probsat / cdcl_first 0.53–0.66 s | same | no |

Notes:

- The decline reasons on random graphs are "no Mycielski peel at n vertices".
- The route also makes M5 about 37× cheaper: 0.16 s against v67's 6.15 s, with the same answer.

## Conclusion

AK11 is **confirmed**. As a union member, the Mycielski route:

- fires on exactly the Mycielski χ − 1 sources;
- declines in milliseconds everywhere else;
- changes one decision (M6, the union's AH4 miss), with no wrong answers.

On the 20 random-graph colourings the union's results are unchanged.
