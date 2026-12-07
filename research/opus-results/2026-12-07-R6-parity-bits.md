# R6: one parity bit per group on C3's complementary-side remainder

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `67a08395`.
* **Command (30 CPU s):** `python3 -m experiments.claude_r6_parity_bits`.
* **Code:** [`experiments/claude_r6_parity_bits.py`](../../experiments/claude_r6_parity_bits.py).
  The entry point is R2's exception-free `recognize()`.
* **Output:** [`experiments/results/claude-r6-parity-bits/run.json`](../../experiments/results/claude-r6-parity-bits/run.json).
* **Panel:** C3's exhaustive generator with the same seed 20261207. The 2,823
  inputs that C3 (via R2's `c3_route`) declines as `complementary_side` are
  re-run canonical and under signed presentation 909. Z3 is used only to
  validate.

## Compilation

Write e_g := p_g ⊕ q_g. A complementary side {00,11} is the literal ¬e_g, and
{01,10} is e_g. Each group is classified by every required-table constraint on
it:

* **Parity-only:** every two-group side on g is complementary, and every
  single-group table on g is closed under complement. The group then
  contributes only literals on e_g.
* **Bit-only:** g has no complementary side. C3's 2-CNF over (p_g, q_g) applies.
* **Mixed:** g has both kinds. The system couples 2-clauses on p_g and q_g with
  the 3-variable XOR e_g = p_g ⊕ q_g. These are **declined** and form the
  boundary.

**Recognized subfamily: no mixed group.** Each table then becomes an exact
2-CNF over {e_g : parity-only} ∪ {p_g, q_g : bit-only}. This is exact because
every constraint on a parity-only group depends only on e_g, and p_g = 0,
q_g = e_g realizes either value.

* **SAT:** solve 2-SAT, then lift with p = 0 and q = e on parity-only groups.
  Turn on one port per required table whose demand equals the bits, and turn
  the rest off. Every original clause is checked.
* **UNSAT:** an implication contradiction x → ¬x → x. Each edge is re-derived
  from the table clauses. Every original model induces e_g = p_g ⊕ q_g that
  satisfies them, so the contradiction proves the source UNSAT.

## Results on the 2,823 C3-declined inputs

| presentation | inputs (SAT/UNSAT) | **recovered SAT** (lift checked) | **recovered UNSAT** (checked contradiction) | declined: mixed group | wrong |
|---|---:|---:|---:|---:|---:|
| canonical | 2,823 (2,751 / 72) | **420** | **14** | 2,389 | 0 |
| signed 909 | 2,823 (2,751 / 72) | **420** | **14** | 2,389 | 0 |

* **434 of 2,823 recovered** (15.4%), with identical counts under the signed
  presentation. Every recovery is either a model checked on all original
  clauses or a re-derived contradiction that agrees with Z3.
* **Cost:** recognition is 359,262 literal visits per presentation, out of
  408,099 charged in total. That comes to at most 272 charged visits for one
  input. The consistency of e with the original bits costs two lift
  assignments per parity-only group plus the final clause check.
* **C3's named complementary control** (`[(1,00),(1,11),(2,01)], [(2,10)]×3`)
  is now decided SAT, canonical and signed, with a checked model in which group
  1 is 00 and group 2 is 10.

## Where the compilation fails

* **The panel boundary.** The 2,389 remaining inputs all contain a mixed
  group, so a group's parity is tied to individual bit literals in another
  table. All other declines (three-group tables, unrecognized structure) were
  already outside the 2,823.
* **A size-controlled mixed family.** `three_group_mixed` uses n = 3, 4, 6, 8
  groups and 2(n − 1) tables, all satisfiable. Chains alternate
  `(e_g = 0) ∨ (x_{g+1} = 01)` with `(x_{g+1} = 10) ∨ (x_g = 01)`. The route
  declines `mixed_group` at every n.
* **Expected hardness, not proved.** The mixed constraint language combines
  2-clauses with 3-variable XORs, so by Schaefer's dichotomy its unrestricted
  form is NP-complete. **This is not verified for width-3 tables.** A side
  holds at most two values, so |A| + |B| ≤ 3, and a general 2-clause between
  two groups (four ports) is not directly expressible. A reduction would need
  auxiliary groups. The hardness of the two-group-table mixed remainder is
  therefore an open conjecture, not a result.

## Next falsifiable step

A mixed group whose bit-side constraints fix one bit by unit propagation turns
e_g = p_g ⊕ q_g into a binary equivalence, which is 2-CNF. Test whether
propagation-first recovers a measurable share of the 2,389. If not, give the
auxiliary-group NP-hardness reduction for width-3 tables.
