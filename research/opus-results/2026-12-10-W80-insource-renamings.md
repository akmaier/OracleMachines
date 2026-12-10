# W80: in-source renamings that are not positional isomorphisms

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W80.

* **Code:** [`experiments/claude_w80_insource_renamings.py`](../../experiments/claude_w80_insource_renamings.py)
* **Command:** `python3 -m experiments.claude_w80_insource_renamings`
* **Output:** [`run.json`](../../experiments/results/w80-insource-renamings/run.json)
* **Checker:** `verifier/verify_certificate_v2.py` (W75).

## Premise and why it matters less than it seemed

W75's four mutants all left the source, so v1's canonical-form comparison
was never exercised. This task builds renamings whose images stay inside
the source.

**Soundness of an in-source image (argued, not run).** Suppose a reference
hole's expanded clauses all lie in the source, and the referenced hole's
literals map onto *this* hole's literals. Then c + 1 true literals in this
hole contradict the image of the referenced refutation, because a
substitution instance of an unsatisfiable clause set is unsatisfiable. The
claim is therefore true even if the map is not injective or not an
isomorphism.

So the only dangerous case is a map whose literal images are **not** this
hole's literals. v1's canonical form numbers hole literals by this hole's
`lits`, which catches exactly that case. v1 is also conservative: it
rejects some sound maps.

## Mutants

The instances are weak PHP(9, 8) with the pairwise (subset, k = 1)
encoding, whose holes have automorphisms, and with the binary encoding.
Hole 1 references hole 0 through `rename_to`.

| mutant | images in source | expected | v2 result | reason |
|---|---|---|---|---|
| subset control | yes | accept | **accepted** | — |
| binary control | yes | accept | **accepted** | — |
| M1: literal images 0 and 1 swapped (an automorphism) | yes | conservative reject | **rejected** | bad reference (canonical form) |
| M2: as M1, hole 1's `lits` reordered the same way | yes | accept | **accepted** | — |
| M3: hole 0 mapped onto hole 2's clauses, hole 1 keeps its own `lits` | yes | reject | **rejected** | bad reference (canonical form) |
| M4: two literals merged into one | no | reject | **rejected** | local clause not in source |
| M5: binary with literal images swapped | no | reject | **rejected** | local clause not in source |

**7 of 7 as expected, 0 false accepts.**

* **M3 is the dangerous case**, and it is rejected:
  * every image is a source clause;
  * but the images describe another hole;
  * so a claim about hole 1's literals would have rested on hole 2's
    constraint.
* **M1 shows the conservative side.** The swap is a true automorphism of
  the pairwise encoding, so the claim is sound, yet v1 rejects it because
  the canonical forms differ by literal order.
* **M2 confirms the remedy.** Listing hole 1's literals in the matching
  order is accepted.
