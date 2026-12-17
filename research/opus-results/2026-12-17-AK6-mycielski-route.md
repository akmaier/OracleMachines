# AK6 — a Mycielski recognition route: refutes AH4's four UNSAT sources from blinded clauses; declines 4 SAT + 20 controls; M7 needs 65 s

Task (todo.md AK6): a route recognizes the Mycielski structure from blinded colouring clauses and emits AI8's v13
certificate. It should decide AH4's four UNSAT sources and M7, and decline on 20 perturbed controls (one edge added or
removed).

**Verdict: confirmed, except M7 within the clock.**

- **AH4's sources:** the route recognizes the structure on all four UNSAT sources (M3–M6 at χ − 1 colours, AH4's exact blinded bytes, sha256 = manifest). It refutes them with a v13-checked certificate in 0.001 / 0.011 / 0.23 / 4.54 s.
- **SAT and controls:** it declines AH4's four SAT sources and all 20 controls. Nothing is wrong.
- **M7 (6 colours):** recognized and refuted correctly, but only uncapped: 65.4 s, almost all of it the v13 check of 126,289 lines (AI8: 52 s). Within the 10 s clock it times out.

## Route (`experiments/claude_ak6_mycielski_route.py`, frozen at `18cab8d76`)

It uses no variable numbers, signs or clause order.

1. **Colouring structure.**
   - **Clauses:** every clause of width ≥ 3 is a vertex's at-least-one (ALO) clause. Its literals are that vertex's colour literals, and all vertices must have the same k. Every binary clause is either an AMO clause within a vertex (all C(k, 2) pairs must be present) or an edge-colour conflict.
   - **Two colours (k = 2):** ALO and AMO are a complementary width-2 pair. The colour literals are read as the negations of the vertex's literals in edge clauses.
   - **Edges:** an edge must pair the two vertices' colour literals as a bijection.
   - **Colour indices** are propagated along these bijections by BFS. Any inconsistency declines.
2. **Mycielski peel.**
   - Find an apex z whose neighbourhood U is independent and of size (|V| − 1)/2.
   - Let the copy C be the remaining vertices other than z. Match each c ∈ C to a shadow u ∈ U with N(u) = N_C(c) ∪ {z}.
   - Recurse on C down to K₂.
   - The route answers only when k = depth − 1, which is χ − 1. Otherwise it declines; it never answers SAT.
3. **Certificate:** AI8's construction on the recognized vertex and colour literals and the recognized nesting, checked by v13's `check_extended`, all inside one 10 s CPU slice.

**Panel.**

- AH4's eight blinded sources, regenerated (sha256 matches the manifest);
- M7 at 6 colours, blinded with seed `ak6:blind:<canonical sha256>`;
- 20 controls: for each of M5 and M6 at χ − 1 colours, five with one edge's k clauses removed and five with one non-edge's k clauses added (seeded), each blinded.

A harness fix was made after the freeze: `V93.run_slice` returns None on expiry, which crashed the first run at M7. The route itself was not changed.

## Results

Results are in `experiments/results/ak6-mycielski-route/` (`run.json`, `run.jsonl`). Load average was about 23–25.

| source | colours | truth | route | CPU | certificate |
|---|---|---|---|---|---|
| AH4 M3 | 2 | UNSAT | **UNSAT** | 0.001 s | 8 defs, 13 lines, v13 ok |
| AH4 M4 | 3 | UNSAT | **UNSAT** | 0.011 s | 84 / 190, ok |
| AH4 M5 | 4 | UNSAT | **UNSAT** | 0.23 s | 600 / 1,921, ok |
| AH4 M6 | 5 | UNSAT | **UNSAT** | 4.54 s | 3,920 / 16,051, ok |
| AH4 M3–M6 | χ | SAT | declined ("route only refutes χ − 1") | ≤ 0.01 s | — |
| M7 | 6 | UNSAT | timeout at 10 s; **UNSAT uncapped** | 65.4 s | 26,340 / 126,289, ok |
| 10 controls, M5 ± one edge | 4 | ? | declined ("no Mycielski peel at 23 vertices") | ≤ 0.01 s | — |
| 10 controls, M6 ± one edge | 5 | ? | declined ("no Mycielski peel at 47 vertices") | ≤ 0.01 s | — |

The controls' truth is unknown; some may still be UNSAT. The route declines them because the structure no longer matches exactly. One removed or added edge breaks the neighbourhood equality N(sh(c)) = N_C(c) ∪ {z} at the top peel. Removing a copy edge v–w leaves its shadow edges v–sw and sv–w in place, so a shadow's neighbourhood no longer matches its copy's.

## Conclusion

AK6 is **confirmed for AH4's sources and the controls**:

- The route recovers the Mycielski structure from blinded clauses and refutes AH4's four UNSAT sources within the clock, including M6, the union's first miss.
- It declines all 24 non-matching sources (4 SAT, 20 perturbed).

**M7 is refuted correctly but needs 65 s.** The cost is the v13 RUP check, not recognition. A faster checker (AK9: v13 with the array RUP checker) is the lever there.
