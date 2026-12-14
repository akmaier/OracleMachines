# X162: X150's lemmas stay RUP through carry-lookahead and carry-select adder chains (15 / 15 UNSAT each, renamed too), and an encoding-agnostic probing recovery finds every renamed ripple / CLA / carry-select chain blind (90 / 90, parameters exact, every answer checked); recovery costs up to 33 s at s = 12, t = 64

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X162.

## Encodings (`experiments/claude_x162_other_adders.py`, base `43b5971c`)

Y11's chain is x_j = x_(j-1) + 1 + c_j (mod 2^s), with x_0 = 0 by units and end clauses excluding R from x_t. The two new encodings use the same x / c numbering as AA5's ripple encoding, with their internal variables numbered after:

* **cla** (2-level carry lookahead, groups of 4 bits). The addend above bit 0 is 0, so generate = 0 and propagate = a_b:
  * carry_1 = a_0 ∨ c;
  * group propagate P_G = AND(a's of G) and group carry-in C_(G+1) = C_G ∧ P_G;
  * every in-group carry is one wide AND of the group carry-in and the lower a's;
  * out_b = a_b ⊕ carry_b.
* **csel** (carry-select, blocks of 4 bits above bit 0):
  * per block, s0_b ↔ a_b (carry-in 0) and s1 by a ripple from carry-in 1;
  * out_b = mux(block carry-in; s1_b, s0_b);
  * block carry-out = carry-in ∧ AND(a's of the block).

**Function check:** every layer computes the function by unit propagation on all 2^s × 2 inputs (s ≤ 8) or on 256 random inputs (s = 10, 12), for both encodings and every s.

## Part 1: certificate transfer (`run.json`, `45ae947c…`)

Inputs: s = 4, 6, 8, 10, 12; t = 4, 16, 64; R as X150 / X154 (one UNSAT, one SAT per (s, t)). That is 30 per encoding.

| | correct | SAT models checked | UNSAT: X150 lemmas pass check_rup | renamed copy (lines mapped by the known renaming) | max check CPU | max bytes |
|---|---|---|---|---|---|---|
| cla | 30 / 30 | 15 / 15 | **15 / 15** | 15 / 15 | 3.5 s | 99 KB |
| csel | 30 / 30 | 15 / 15 | **15 / 15** | 15 / 15 | 4.4 s | 145 KB |

* **No lemma fails.** X150's lemmas mention only x variables. Unit propagation through the new gates (wide AND, mux, equivalences) derives each lemma just as through ripple carries.
* **SAT:** models are X150's x / c values, extended by unit propagation and checked on every clause.

## Part 2: blind recovery (`blind.json`, `db3d0fa7…`)

`recover_generic` uses no gate shapes:

1. **x_0** comes from the units (signs known, bit order unknown).
2. **Per layer,** each candidate c_j (a neighbour of x_(j-1)), in each sign, is tested by unit-propagation probing over the clauses without units and end clauses. The probes set x_(j-1) to:
   * 96 random values (bit densities 0.1–0.97);
   * "all ones but one bit" and "all ones", for both c values.
3. **Matching bits:** bit b of x_j is the new variable whose value, or its negation, equals bit b of x_(j-1) + 1 + c_j on every probe. When x_0's order is still unknown, the input bit is chosen at the same time.
4. **End:** t is where no candidate passes. R is read from the end clauses over x_t.

**Three structural facts needed handling:**

* **c_j and x_j bit 0 are interchangeable** for one layer's input / output behaviour (c ↔ ¬out_0 gives the same function). Every passing option is kept, and a depth-first search lets the next layer decide; at the end, the end clauses' variable set decides.
* **Some variables are exact copies of x_j bits:**
  * carry-select's carry-in-0 sums (s0 ↔ a) of the next layer;
  * the next layer's high bits, whenever its carry is decided (e.g. after a dense x_(j-1), adding 1 clears the low bits).

  Copies are kept as alternatives. The representative is the one assigned first in propagation order (a copy is always propagated after its source). The copies stay free for the next layer, and at the end the copy inside the end clauses' variable set is chosen.
* **Neighbouring high bits are told apart only by a carry into bit b while bit b is 0.** Random dense probes rarely produce that; the "all ones but one bit" probes do.

**Soundness:** recovery is checked by the answer itself. X150's lemma lines are mapped through the recovered literals and checked by `check_rup` on the renamed input, or the model is extended by unit propagation and checked on every clause. A wrong recovery can only lose its certificate.

**Inputs:** the same 30 (s, t, R) per encoding, for ripple (AA5), cla and csel, each renamed, sign-flipped and shuffled (`X154.rename`). Plus X154's three perturbations of each.

| | inputs | recovered | (s, t, R) exact | answer checked on the renamed input | max recovery CPU |
|---|---|---|---|---|---|
| ripple | 30 | 30 | 30 | 30 | 29.8 s |
| cla | 30 | 30 | 30 | 30 | 33.0 s |
| csel | 30 | 30 | 30 | 30 | 31.8 s |

**Perturbations (90 each):**

| perturbation | declined | recovered and certificate / model checked | recovered, not checked |
|---|---|---|---|
| one clause dropped | 89 | 1 | 0 |
| one literal flipped | 88 | 2 | 0 |
| one random clause added | 21 | 66 | 3 |

* **A checked perturbation is a correct answer** for the perturbed input: an added clause keeps an UNSAT certificate valid, or the model also satisfies it.
* **"Not checked" means declined.** Nothing unchecked is ever reported.

**Recovery CPU grows with t · s:** 0.2–0.9 s at t = 4, 1–7 s at t = 16, 3–33 s at t = 64. Above about t = 16, s = 12 it exceeds the policy's 10 s clock.

## Consequence

* **The X150 / X154 adder route generalizes from one encoding to the adder function.** The certificate needs only the x layers, and those can be found by probing, whatever the carry structure.
* **The remaining cost is recovery time at large t.** Most of it is the 108 probes per candidate and sign on every layer, although after the first layer the bit order is known and far fewer probes would do.
* **X184:** a cheaper recovery (known-order layers with 16 random + the 2s + 2 fixed probes, candidate c_j restricted to the variables that leave x_j undetermined), timed, then the route added to v7k11 behind a cheap shape gate and run on W6 for no stable loss.

## Files

* Code: `experiments/claude_x162_other_adders.py` (`python3 -m experiments.claude_x162_other_adders`, and `... blind`)
* Results: `experiments/results/x162-other-adders/run.json`, `blind.json`
