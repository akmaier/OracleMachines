# Y8: bounded fan-in removes the pigeon cliques; Sinz PHP gets n-independent balls, random 3-CNF stays an expander

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y8 (December 12 review).

## The replacement and its two guarantees (`experiments/claude_y8_primal_growth.py`)

**Bounded fan-in.** Every clause (l₁ … l_w) with w > 3 is replaced by a chain of 3-clauses with fresh variables y:
(l₁ ∨ l₂ ∨ y₁), (¬y₁ ∨ l₃ ∨ y₂), …, (¬y_{w−3} ∨ l_{w−1} ∨ l_w).

* **Equisatisfiability and model projection.**
  * A model of F extends to F′ by y_i := ¬(l₁ ∨ … ∨ l_{i+1}): when the prefix holds, y_i is false and the next link is satisfied by the prefix's literal or by ¬y_i; when it fails, y_i is true and the link passes the obligation on.
  * Conversely, a model of F′ restricted to F's variables satisfies F. If every l_j of a clause were false, the first link would force y₁, each later link would force the next y, and the last link would be falsified.
  * Both directions are checked by solver on every SAT instance below.
* **Proof transport.** A RUP refutation of F becomes one of F′ by prepending each original long clause. Each such clause is RUP from its chain: unit propagation on its negation runs through the y's to a conflict.
  * Checked by `verify_certificate.check_rup` on every UNSAT instance below.

**Measured on F and F′** (auxiliary variables included):
* variables and clauses;
* maximum and mean primal degree;
* ball sizes |B(v, r)| for r = 1–4, as mean and max over up to 200 sampled variables (seed 8008).

## Families

| family | role | n |
|---|---|---|
| PHP(n + 1, n), pairwise at-most-one | high-growth control: every hole is a clique of n + 1 pigeon variables | 6, 8, 16, 32 |
| PHP(n + 1, n), Sinz sequential at-most-one | claimed local growth (X58's generator) | 6, 8, 16, 32 |
| uniform random 3-CNF, ratio 4.26 | bounded width but an expander (known high growth) | 50, 200, 800 |

* **SAT siblings** of the PHP families drop one pigeon clause.
* **End-to-end checks** were run at n = 6 and on random n = 50. CDCL on PHP(9, 8) is already too slow for a full refutation in reasonable time; a first run stalled there.
* **Command:** `python3 -m experiments.claude_y8_primal_growth`
* **Base:** `48d10c8c`.
* **Cost:** about 1 min.
* **Results file:** `run.json` sha256 `169b5a82…1f18`.

## Result

| family, n | variables F → F′ | max degree F → F′ | mean ball r = 1 / 2 / 3 / 4 in F | in F′ | max ball r = 4 in F′ |
|---|---|---|---|---|---|
| pairwise, 6 | 42 → 63 | 11 → 8 | 12 / 42 / 42 / 42 | 7.7 / 24 / 45 / 58 | 63 |
| pairwise, 32 | 1,056 → 2,013 | 63 → 34 | 64 / 1,056 / 1,056 / 1,056 | 22 / 91 / 230 / 352 | 399 |
| Sinz, 6 | 78 → 99 | 7 → **4** | 6.3 / 19 / 40 / 55 | 4.8 / 12 / 24 / 42 | **59** |
| Sinz, 8 | 136 → 181 | 9 → **4** | 7.4 / 24 / 54 / 77 | 4.8 / 12 / 26 / 46 | **59** |
| Sinz, 16 | 528 → 749 | 17 → **4** | 12 / 45 / 111 / 167 | 4.9 / 13 / 27 / 52 | **59** |
| Sinz, 32 | 2,080 → 3,037 | 33 → **4** | 19 / 83 / 221 / 341 | 5.0 / 13 / 29 / 56 | **59** |
| random 3-CNF, 50 | 50 → 50 | 29 → 29 | 22 / 50 / 50 / 50 | (unchanged) | 50 |
| random 3-CNF, 200 | 200 → 200 | 42 → 42 | 25 / 187 / 200 / 200 | (unchanged) | 200 |
| random 3-CNF, 800 | 800 → 800 | 47 → 47 | 25 / 432 / 800 / 800 | 26 / 438 / 800 / 800 | 800 |

* **Equisatisfiability, projection and transport, all checked:**
  * pairwise n = 6: original refutation 758 lines, transported 765 = 758 + 7 pigeon clauses, both verified;
  * Sinz n = 6: 562 → 569, both verified;
  * SAT siblings: the extended model satisfies F′, and F′'s model projects to a model of F, in both families;
  * random n = 50, which is SAT: both checks hold.
* **Sinz PHP after splitting has bounded local geometry.** The maximum degree is 4 for every n, and the radius-4 ball is at most 59 variables for every n = 6–32. The pigeon-clause clique was the only source of growth.
* **Pairwise PHP keeps growing after splitting.** Each hole's binary clauses form a K_{n+1}, so the degree stays ≥ n and the balls grow with n.
  * Bounded fan-in on clauses cannot remove that. Removing it takes a different, equivalent at-most-one encoding, such as Sinz, whose auxiliary variables project away.
* **Random 3-CNF is unaffected by splitting** (width is already 3). The mean degree is about 25, and at n = 800 radius 3 reaches the whole formula: the ball grows exponentially in r until it saturates.

## Can a uniform growth hypothesis be established?

* **For the measured encodings, no.** "Every CNF has an equivalent bounded-degree encoding with polynomial ball growth" fails on random 3-CNF as given and split. Its primal graph is an expander (balls of radius 3 cover all 800 variables).
* **What is shown:**
  * **positive, for Sinz PHP:** a bounded-fan-in, equisatisfiable, model-projecting and proof-transporting encoding with constant degree and n-independent balls;
  * **negative, for the identity and split encodings of random 3-CNF:** no polynomial growth.
* **Open.** Whether some other equisatisfiable encoding of random 3-CNF has slow growth is not settled here. An encoding that kept refutations transportable in both directions would inherit their exponential resolution size (Z2), so local geometry alone would not make them easy.

## Files

* Code: `experiments/claude_y8_primal_growth.py`
* Result: `experiments/results/y8-primal-growth/run.json`
