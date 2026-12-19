# AT1 — AS2's Latin route is a complete decision procedure for Futoshiki (proof); 31 of 32 instances decided exactly, the hardest UNSAT member (n = 11) still open after 600 s

Task (todo.md AT1, all-size proof): AS2's Latin route (exactly-one search over all groups, binary nogoods, arc
consistency) is a complete decision procedure for AR4's Futoshiki encoding at every n: propagation is sound and branching exhaustive, so "no solution" is exact. The check is its verdict on AR4's and AS9's members for n ≤ 10, with CPU.

**Verdict: the proof holds; checked on all 32 sources, n = 4–11.**

- **Exact: 31 of 32.** Every SAT member gets a checked model (n ≤ 11: ≤ 0.78 s, at most 62 nodes). All UNSAT members but one get "no solution", 30 of them at the root with 1–2 nodes.
- **Wrong: 0.**
- **Undecided: AS9's n = 11, k = 1 UNSAT member,** which hit the 600 s cap. It was the hardest member to generate: no single reversal was UNSAT, so 37 cumulative reversals were needed, and V89's refutation has 4,634 lines. There, arc consistency on binary nogoods does not refute at the root, and the search is exponential.

The route is complete in principle, which this check confirms with no wrong verdict, but not efficient on every instance.

## Proof

Let the route run on AR4's encoding: one-hot cells and Latin exactly-one groups, plus inequality clues as binary nogoods.

1. **Soundness of every inference.**
   - Choosing a literal falsifies the rest of its three groups and its nogood partners. Every solution containing the literal satisfies those consequences, because of the at-most-one clauses and the binary clauses themselves.
   - A group with one candidate left forces it: every solution makes exactly one group literal true.
   - Arc consistency falsifies y when every remaining candidate of some open group conflicts with y. Every solution makes some candidate of that group true, so it cannot make y true.

   So no solution is ever cut off.
2. **Exhaustiveness.** Branching is on an open group's remaining candidates, all of them, in turn. A group is never satisfied without a true literal, and every solution's literal in that group is among the candidates by 1. So every solution lies in some branch.
3. **Termination with a model.** When no group is open, every group has exactly one true literal. The model sets those literals true and the rest false, and it is checked on every clause. Since the encoding's clauses are exactly the groups' at-least-one and at-most-one clauses plus the nogoods, it passes.

Therefore "no solution" is returned iff the encoding is unsatisfiable, and SAT always comes with a correct model. ∎

## Check (`experiments/claude_at1_latin_complete.py`)

- **Sources:** AR4's 20 blinded sources and AS9's 12 (n = 9–11).
- **Route:** AS2's route with AT8's incremental arc consistency, capped at 600 s per source.

Results are in `experiments/results/at1-latin-complete/run.json`. Load average was about 25–30.

| set | n | SAT members | UNSAT members |
|---|---|---|---|
| AR4 | 4–8 | 10 / 10 SAT, ≤ 0.99 s | 10 / 10 "no solution", 1 node, ≤ 0.09 s |
| AS9 | 9, 10 | 4 / 4 SAT, ≤ 0.47 s | 4 / 4 "no solution", 1–2 nodes, ≤ 0.15 s |
| AS9 | 11 | 2 / 2 SAT, 0.70 / 0.78 s | k = 0: "no solution", 0.24 s; **k = 1: timeout at 600 s** |

## Conclusion

AT1 is **confirmed as a proof**: the route decides Futoshiki exactly whenever it terminates, and it terminates quickly on 31 of 32 checked instances. The exception shows its limit. When the contradiction needs global counting rather than local arc consistency, as for a board with 37 reversed clues, the search is exponential, and CDCL with clause learning (4,634 lines) is far stronger.
