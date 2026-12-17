# AN6 — a watch-literal hint generator cuts M7's hint generation from 727 s to 59 s; the hinted checker accepts every output

Task (todo.md AN6): a watch-literal hint generator (AL7's semantics, a new module) cuts M7's hint generation from 727 s to
under 60 s, with identical hint lists or hinted certificates that the hinted checker accepts.

**Verdict: confirmed, narrowly at M7.** Generation takes 59.45 s, against AL7's 726.7 s (12× faster), at load about 25.

- `verify_certificate_v13_hints.check_hinted` accepts the generated hinted certificates for M3–M7. M7's check takes 1.35 s.
- The hint lists differ slightly from AL7's (632,863 against 680,959 hints for M7), because propagation order differs. The claim allows that.

## Generator (`experiments/claude_an6_fast_hints.py`)

**Representation**, after `verify_rup_array` (AG4):

- literals as array indices, with two watched literals per clause;
- for every true literal, its reason clause id and its trail position.

**Clause ids** are the hinted checker's: source clauses, then the v13 definition clauses, then each proof line.

**Per line:**

1. Assume the negated literals.
2. Propagate to the first conflict.
3. Collect the conflict's antecedents by a reason DFS, emitted in trail order, with the conflict clause last.
4. Undo the line's assignments; level-0 assignments and their reasons persist.

**Two details** make the output acceptable to the hinted checker, which starts every line from scratch:

- **Level-0 reasons are emitted.** The DFS follows reasons into level 0, including unit clauses.
- **The checker's assumptions stop the DFS.** If a line contains a literal that is already false at level 0, the checker still assumes that literal's negation directly. Its level-0 reason must then not be emitted, or the checker sees that reason as already satisfied. The first version made this mistake and was rejected ("hint is satisfied"); fixed before the run.

A literal repeated in a clause counts once, as in the hinted checker.

## Results

Results are in `experiments/results/an6-fast-hints/run.json`. Load average was about 25.

| graph | lines | hints | AN6 generation | AL7 generation | hinted check |
|---|---|---|---|---|---|
| M3 | 13 | 91 | 0.00 s | 0.00 s | ACCEPT |
| M4 | 190 | 955 | 0.01 s | 0.01 s | ACCEPT |
| M5 | 1,921 | 9,481 | 0.24 s | 0.23 s | ACCEPT 0.017 s |
| M6 | 16,051 | 79,854 | 3.14 s | 9.97 s | ACCEPT 0.135 s |
| **M7** | 126,289 | 632,863 | **59.45 s** | 726.7 s | **ACCEPT 1.35 s** |

## Conclusion

AN6 is **confirmed**. Watch-literal propagation with reason tracking brings hint generation for AI8's M7 certificate to 59 s, about 12× faster than AL7's scan-based generator. Every generated certificate is accepted by the hinted checker, which checks M7 in 1.35 s. The margin under 60 s is thin at load about 25.
