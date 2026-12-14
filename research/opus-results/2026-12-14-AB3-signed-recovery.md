# AB3: the compact adder-chain decomposition is recovered blind under signed permutations by two independent recoverers: a signed bijection, the exact clause multiset and a lifted model / refutation on all 36 X150 positives and all 36 held-out reversals (both truth values), while coupled and cross-wired ("right-looking") controls are declined 24 / 24

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB3.

## Setup (`experiments/claude_ab3_signed_recovery.py`, base `79c27caa`)

**Recoverers.** Both are blind: no map, no generator label.

* **syntactic:** X154's `recover`. It reads AA5's ripple gate shapes layer by layer and takes the bit order from the carry chain. It returns the map tv of every template variable.
* **probing:** X184's `recover_fast`, encoding-agnostic unit-propagation probing for x_j and c_j. It returns x and c only. Its map is completed here to the carries: carry b of layer j is the unique input variable whose value, or its negation, equals the template's carry on every probe. The probes are x_(j−1) = "all ones but bit z" and all ones / zeros for both c, plus 12 seeded random, with R's end clauses left out of the propagation.

**Evidence per recovered input:**

1. **bijection:** tv covers every template variable once, and its image is exactly the input's variable set (a signed bijection);
2. **multiset:** `AA5.adder_build(s, t, R)` mapped through tv equals the input as a clause multiset;
3. **lift:** `X150.decide(s, t, R)` gives either a SAT model mapped back and checked on every input clause, or UNSAT lemma lines mapped back and checked by `check_rup` on the input.

"Full" means all three hold.

**Inputs:**

* **positives:** X150's 36 members (s = 2–12, t = 4, 16, 64, an UNSAT and a SAT R each), each under a seeded signed permutation and clause shuffle.
* **held-out reversals** (t = 16, all 6 widths, both R: 12 each). None was used in designing either recoverer; all are still signed permutations of members:
  * **bits:** x_j bit b ↔ bit s − 1 − b;
  * **layers:** x_j ↔ x_(t−j), c_j ↔ c_(t+1−j), carries likewise;
  * **complement:** every x variable negated, so the chain reads x_j = x_(j−1) − 1 − c_j from x_0 = all ones.
* **coupled control** (12): a member plus x_j[b] ↔ x_(j+2)[b] for one j and every b. It is not a chain, though it contains a whole chain.
* **interface control** (12): every layer is a correct AA5 adder layer and every gate matches locally, but layer j + 1 reads x_j's bits rotated by one position (cross-wired) for one j. This is the "right-looking local match that fails an interface".

All inputs are signed-permuted and shuffled before recovery.

## Result (`run.jsonl` `6c20b94a…`, `run.json` `f3ab3069…`)

| inputs | n | syntactic: full (SAT / UNSAT) | max CPU | probing: full (SAT / UNSAT) | max CPU |
|---|---|---|---|---|---|
| positives | 36 | **36** (18 / 18) | 0.05 s | **36** (18 / 18) | 2.9 s |
| reversal: bit order | 12 | 12 (6 / 6) | 0.01 s | 12 (6 / 6) | 0.74 s |
| reversal: layer order | 12 | 12 (6 / 6) | 0.01 s | 12 (6 / 6) | 0.69 s |
| reversal: complement | 12 | 12 (6 / 6) | 0.01 s | 12 (6 / 6) | 0.66 s |
| coupled control | 12 | 0 recovered | 0.01 s | 0 recovered | 2.1 s |
| interface control | 12 | 0 recovered | 0.003 s | 0 recovered | 2.4 s |

* **Members:** on every member input (72), both recoverers return a signed bijection whose image rebuilds the exact clause multiset. The lifted model or refutation passes on the input itself.
* **Controls:** both recoverers decline every control. There are no false accepts: no control yields a decomposition that rebuilds its multiset.
* **Interface control:** the syntactic recoverer declines when layer j + 1's input bit order differs from layer j's outputs. The probing recoverer declines because no candidate c_(j+1) reproduces x_j + 1 + c bit by bit through the rotated wiring.

**First attempts at the probing completion** (fixed before the run above):

* **conflict:** R's end clauses caused conflicts at the last layer, so they are now excluded from the probes (as X184 does);
* **ties:** with 4 + 12 random probes, high-bit carries (almost always 0) tied with other constants from s = 6 on (only 10 / 36 positives completed). The "all ones but bit z" probes separate every carry.

## Consequence

* **A blind recovery returns the full decomposition** of X150's adder chains under signed permutations: a bijection on all variables, carries included. That holds for both recoverers, for held-out structured permutations, and for both truth values.
* **Both stay exact against interface faults:** they decline chains whose layers match locally but whose interfaces do not.
* **With AB1 / AB2's guarded recognizers this gives the routes AB14 asks for:**
  * a guarded exact recognizer for chains in AA5 / Y11 numbering;
  * the syntactic recoverer (≤ 0.05 s) for renamed ripple chains;
  * the probing recoverer for other adder encodings (X162).

## Files

* Code: `experiments/claude_ab3_signed_recovery.py`
* Results: `experiments/results/ab3-signed-recovery/run.jsonl`, `run.json`
