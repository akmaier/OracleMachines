# AL10 — a parity route for graceful cycles: refutes all six UNSAT members from blinded clauses in ≤ 1.2 s; 4 of 10 controls are refuted too (validly)

Task (todo.md AL10): a parity route built on AL1 decides AK12's UNSAT graceful cycles (n = 9, 10, 13, 14) within 10 s
from blinded clauses, and declines on the SAT members and on 10 perturbed controls.

**Verdict: confirmed for the panel; the control prediction is partly refuted, with no wrong answer.**

- **Refutations.** The route refutes every UNSAT member of AK12's panel: n = 5, 6, 9, 10, 13 and 14. It works from AK12's exact blinded bytes, each certificate is checked by v13, and each takes 0.06–1.2 s. Recall that the union first misses at n = 9.
- **SAT members.** It declines all six (n ≡ 0, 3 mod 4).
- **Controls.** It declines 6 of 10. The other 4 are AK12 sources with one injectivity clause removed (n = 9, 10, 13, 14). For those the route still produces a **v13-accepted refutation**, which proves they remain UNSAT: Rosa's certificate never needed the removed clause. The fifth such control (n = 17) is declined.

## Route (`experiments/claude_al10_parity_route.py`, frozen at the AL10 in-progress commit)

It reads literal space only, using no variable numbers, signs or clause order.

1. **Widths.** There are n clauses of width n + 1 (vertex at-least-one) and 2n of width n (edge and label at-least-one). Every y literal lies in exactly two of the width-n clauses.
2. **Channel clauses** (¬x, ¬x′, y with x and x′ of two vertices).
   - **Edge or label groups.** A width-n group is an edge group if its channel clauses touch exactly two vertices, and a label group otherwise.
   - **Cycle.** The edge groups must form one cycle.
3. **Label classes.** Binary clauses (¬x ∨ ¬x′) across vertices group the x literals into n + 1 classes, each with one literal per vertex.
4. **Label numbers.** One difference group's label-class pairs must form a single path over all n + 1 classes; that is difference 1. The labels are the positions along the path (the reflection a ↦ n − a preserves differences). Every channel clause's difference is then checked against its group's value.
5. **Certificate.** For n ≡ 1, 2 (mod 4), AL1's certificate (`certificate(n, cnf, xl, yl)`, now taking literal maps) over the recognized literals, checked by v13. Everything runs in one 10 s CPU slice. Otherwise the route declines; it never answers SAT.

**Sources:**

- AK12's 12 blinded sources (sha256 = manifest);
- 10 controls for n = 9, 10, 13, 14 and 17: one channel clause removed, or one cross-vertex at-most-one clause removed (seeded), blinded with seed `al10:blind:`.

Load average was about 19–20.

## Results

Results are in `experiments/results/al10-parity-route/` (`run.json`, `run.jsonl`).

**AK12's sources:**

| n | truth | route | certificate | CPU |
|---|---|---|---|---|
| 5, 6 | UNSAT | **UNSAT** | 752 / 958 lines, v13 ok | ≤ 0.1 s |
| 9, 10 | UNSAT | **UNSAT** | 2,901 / 3,328 lines, ok | ≤ 0.42 s |
| 13, 14 | UNSAT | **UNSAT** | 6,798 / 7,498 lines, ok | ≤ 1.2 s |
| 7, 8, 11, 12, 15, 16 | SAT | declined (m even) | — | ≤ 0.02 s |

**Controls:**

| control | n | route | reading |
|---|---|---|---|
| channel clause removed | 9, 10, 13, 14, 17 | declined ×5 ("not RUP in edge") | an edge lemma needs the missing clause |
| at-most-one clause removed | 9, 10, 13, 14 | **UNSAT, v13-accepted** ×4 | still UNSAT; the certificate never uses that clause |
| at-most-one clause removed | 17 | declined ("not RUP in edge") | this one was needed |

The route never answers without a checked certificate. Its four answers on controls are therefore correct refutations, not wrong answers: the injectivity clause removed there is redundant for Rosa's argument on those edges.

**Why recognition tolerates a missing at-most-one clause.** The label classes are connected components, and one missing pair leaves each class connected. A missing channel clause, by contrast, breaks the certificate's per-edge lemma, so the route declines (as the RUP engine reports).

## Conclusion

AL10 is **confirmed for its main claim**. Recognizing AK12's encoding from blinded clauses and emitting AL1's Rosa certificate refutes every UNSAT graceful cycle in the panel, including the union's misses n = 9, 10, 13 and 14, within 1.2 s each. It declines every SAT member.

**The "declines on all controls" prediction fails on 4 of 10.** Those controls stay UNSAT after losing one injectivity clause, and the route proves it with checked certificates. There are 0 wrong answers.
