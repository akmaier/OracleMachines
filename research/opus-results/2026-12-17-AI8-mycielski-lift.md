# AI8 — Mycielski M6 (5 colours) refuted by lifting, in 3 s with a checked certificate

Task (todo.md AI8): AH4's Mycielski M6 with 5 colours is refuted with a checked certificate via a structural argument
(lifting the M5 refutation through the shadow / apex construction), within 10 s.

**Verdict: confirmed, and for every size.**

- **The certificate is fully constructive:** no search, built in 0.01 s.
  - It refutes M_i with i − 1 colours recursively from K₂ with one colour.
  - For M6 with 5 colours it has 3,920 definitions and 16,051 RUP lines.
- **The check passes in 2.9–3.5 s:**
  - in-process, and through the new verifier v13's CLI;
  - on the canonical source, and on AH4's exact blinded source `55935dea72a4d565` (the union's only miss, whose sha256 matches AH4's manifest).
- **M7 with 6 colours** (95 vertices, 6,050 clauses) is refuted the same way: 126,289 lines in 52.7 s.

## The argument

The graph and encoding are AH4's own:

- `mycielski(i)`: copy vertices 0..m−1, shadow m + v adjacent to every neighbour of v, apex 2m adjacent to every shadow;
- `colouring`: at-least-one (ALO), pairwise at-most-one (AMO), and an edge conflict per edge and colour.

**Mycielski's theorem.** Take an (i − 1)-colouring of M_i whose apex has colour c, and recolour the copy of M_(i−1) by

  g(v) = a  ⇔  x(v) = a, or x(v) = c and x(shadow v) = a      (a ≠ c).

The result is a proper (i − 2)-colouring of M_(i−1).

**As a certificate** (`experiments/claude_ai8_mycielski_lift.py`), for each apex colour c, with the guard ¬x(apex, c) appended to every line along with the guards of all enclosing levels:

- **Definitions:** p(v,a) = x(v,c) ∧ x(shadow v, a), and y(v,a) = x(v,a) ∨ p(v,a), for every v in M_(i−1) and every a ≠ c.
- **Lemmas.** M_(i−1)'s colouring clauses over y, each one RUP step:
  - **ALO:** one line. It uses ALO(v), ALO(shadow), and the edge shadow–apex in colour c.
  - **AMO** (three lines per pair): ¬x(v,a) ∨ ¬y(v,b), then ¬p(v,a) ∨ ¬y(v,b), then ¬y(v,a) ∨ ¬y(v,b).
  - **Edge** (three lines per edge and colour, the same pattern): these use the shadow edges v – shadow(w) and shadow(v) – w.
- **Recursion:** the same construction on the y literals with colours K − {c}, down to M₂ = K₂ with one colour.
- **Closing:** after all c, ALO(apex) closes the level. At the top level this gives the empty clause.

The lines are 1–2 literals plus the guard literals. Every line is checked as RUP over the source, the definitions and the earlier lines.

## Verifier v13 (new file; v1–v12 unchanged)

`verifier/verify_certificate_v13.py` adds `oracle-cert-13` / `extended_rup`: a RUP refutation over the source plus fresh AND / OR definitions.

- **Freshness rules:** each defined variable y must be larger than every source variable and every earlier definition. Its literals must lie over smaller variables.
- **Clauses added per definition:** y ↔ AND / OR of its literals.
- **The proof** is checked by `verify_certificate.check_rup`.
- **Soundness:** every model extends to the definitions in order, so the RUP refutation shows the source has no model.
- **Other formats** go to v12 unchanged.

No earlier verifier admits extension variables. That is why the plain-RUP route was blocked, and why AH4's union (v67's learned clauses) timed out at M6.

## Results

Results are in `experiments/results/ai8-mycielski-lift/run.json`. Certificates and sources are in the scratchpad (`ai8/`), with their sha256 values recorded.

| graph | colours | clauses | defs | RUP lines | build | check (in-process) | v13 CLI |
|---|---|---|---|---|---|---|---|
| M₃ | 2 | 20 | 8 | 13 | 0.00 s | 0.00 s | ACCEPT 0.07 s |
| M₄ | 3 | 104 | 84 | 190 | 0.00 s | 0.01 s | ACCEPT 0.07 s |
| M₅ | 4 | 445 | 600 | 1,921 | 0.00 s | 0.17 s | ACCEPT 0.23 s |
| **M₆** | **5** | 1,697 | 3,920 | 16,051 | 0.01 s | **2.90 s** | **ACCEPT 3.01 s** |
| M₇ | 6 | 6,050 | 26,340 | 126,289 | 0.11 s | 52.7 s | ACCEPT 52.2 s |

**AH4's blinded sources.** Each was regenerated with `AC17.blind` and seed `ah4:blind:<canonical sha256>`, and its sha256 equals AH4's manifest entry. The certificate was mapped through the same signed permutation; definition variables lie above the source's variables and keep their numbers.

| graph | AH4 source | v13 CLI |
|---|---|---|
| M₃ | 460c688a68f098e7 | ACCEPT 0.07 s |
| M₄ | ccebc2b3c1e5b026 | ACCEPT 0.08 s |
| M₅ | f4e49c6374597e81 | ACCEPT 0.26 s |
| **M₆** | **55935dea72a4d565** | **ACCEPT 3.48 s** |

**Tamper checks on M6:**

| Change | v13 verdict |
|---|---|
| Definition variable not fresh | REJECT ("variable not fresh") |
| Definition literal over a later variable | REJECT |
| AND definition flipped to OR | REJECT ("lemma not RUP") |
| One edge clause removed from the source | REJECT ("lemma not RUP") |
| One lemma dropped (the sixth) | **ACCEPT** |

The dropped-lemma case is not a soundness problem: that lemma is redundant for RUP, because the next combined line still follows by propagation.

**Growth.** Per level, the size is (colours) × (the lemmas of the level below plus O(|V|·k² + |E|·k) local lines). From M5 to M6 to M7, lines grow by about 8×, and the check by about 17× per level. The check is the cost; the build is negligible.

Load average was about 20 (other host processes).

## Conclusion

AI8 is **confirmed**:

- M6 with 5 colours, the source on which AH4's frozen union first missed, is refuted with a checked certificate in about 3 s, built by Mycielski's recolouring argument and nothing else.
- The construction is recursive, so it gives an all-size refutation of M_i with i − 1 colours (checked here through M7).
- It needs extension variables. The new verifier v13 adds them as fresh AND / OR definitions.
