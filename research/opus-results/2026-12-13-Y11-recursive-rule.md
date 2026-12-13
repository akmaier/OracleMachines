# Y11: one recursive composition rule: proved for all chain lengths, verified exhaustively, and a family where its cost explodes

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y11 (December 12 review; from X7 / X17).

## The rule (`experiments/claude_y11_recursive_rule.py`)

**Family G(s, t, R).** A chain of t copies of one gadget, joined through s-bit separators x₀, x₁, …, x_t:

* **gadget(in, out, c):** out = in + 1 + c (mod 2^s), with c a free choice bit. It is encoded as its truth table: for every (in = v, c = e) and every out bit b, the clause (¬[in = v] ∨ ¬[c = e] ∨ out_b = bit_b(v + 1 + e)).
* **start:** x₀ = 0 (units).
* **end:** x_t ∉ R (one clause ¬[x_t = r] per r ∈ R).
* **verdict:** G is SAT iff the reachable set {t, t + 1, …, 2t} mod 2^s is not contained in R. Both verdicts occur.

**Recursion.** This is X7's composition criterion applied once per level, with separator x_{j−1}:
* S₀ = {0};
* S_j = { v′ : some v ∈ S_{j−1} and some c have gadget(v, v′, c) SAT }.
* The gadget's boundary table (4^s conditioned solves) is computed **once** and reused at every level. This is the recursion's exact local reuse.

**Answers.**
* **SAT:** pick v ∈ S_t ∖ R and glue a model backwards, choosing each level's predecessor and c.
* **UNSAT:** a RUP refutation built from lemmas L(j, v′) = ¬[x_j = v′], one for every v′ ∉ S_j, level by level:
  1. For each v emit ¬[x_{j−1} = v] ∨ ¬[x_j = v′]. This is RUP:
     * for v ∈ S_{j−1}, the gadget's table clauses force a mismatching out bit under both values of c;
     * for v ∉ S_{j−1}, the line is L(j − 1, v) widened.
  2. Resolve these over x_{j−1}'s bits by prefix resolution (2^s − 1 lines).
  3. Finally, resolve over x_t's bits to the empty clause, using the end clauses and the level-t lemmas.

**Induction (both verdicts, all t).**
* S_j = { v : G_j ∧ x_j = v is SAT }, where G_j is the chain prefix. The step is X7's criterion with A = G_{j−1}, B = gadget and Sep = x_{j−1}.
* Hence G is SAT iff S_t ⊄ R.
* Every lemma is a valid RUP step, because L(j − 1, v) is available for every v ∉ S_{j−1} by the same induction.

**Termination and bounds, for fixed s:**

| item | bound |
|---|---|
| termination | t levels, each finite |
| recognition | O(\|G\|): the chain is read off the separator clauses |
| distinct boundary states | ≤ 2^s per level, and ≤ min(2^s, j + 1) here |
| boundary table | 4^s gadget solves, once |
| lemma / lifting lines | O(t · 4^s) |
| checking | O(lines · \|G\|) unit propagation |

## Checks

* **Exhaustive (both verdicts).** s = 1, 2, 3, t = 1–8, with every R leaving one allowed value plus "all but {0, 1}": 128 instances.

| check | result |
|---|---|
| rule verdict = V89 on G | **128 / 128** |
| SAT answers whose glued model satisfies every clause of G | **102 / 102** |
| UNSAT answers whose lemma chain is accepted by `verify_certificate.check_rup` on G (ending in the empty clause) | **26 / 26** |

* **UNSAT proof lines:**

| (s, t) | (2, 1) | (2, 2) | (3, 1) | (3, 2) | (3, 3) | (3, 4) | (3, 5) | (3, 6) |
|---|---|---|---|---|---|---|---|---|
| lines | 17 | 24 | 97 | 172 | 232 | 277 | 307 | 322 |

  Growth per level shrinks as S_j fills, because fewer v′ need lemmas. The total stays within t · 4^s.
* **Scaling at fixed s = 3** (R = all values but {0, 1}), t = 8–128:
  * the table costs 64 solves at every t, and the rule's CPU stays at 0.008–0.013 s while |G| grows from 393 to 6,153 clauses;
  * these instances are all SAT, because the reachable set covers every value once t ≥ 7.
  * **At fixed s, UNSAT occurs only for t < 2^s − 1.** The exhaustive set covers all of those for s ≤ 3.

## A family outside the bounded-cost hypotheses

* **The hypothesis that fails is a bounded separator.** Let the separator width grow with the chain: s = t, R = all values but one unreachable value (UNSAT for s ≥ 3).

| s = t | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| table solves (4^s) | 4 | 16 | 64 | 256 | 1,024 | 4,096 | **16,384** |
| max distinct states | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| rule CPU | 0.0 | 0.001 | 0.009 | 0.08 | 0.80 | 8.6 | **85 s** |

* **The cost is the 4^s boundary table, not the reachable states.** The states grow only linearly here, but an exact table has to range over all 2^s × 2^s boundary pairs.
* So once the separator is not bounded, the rule costs exponentially more per level, and it leaves one clock at s ≈ 6.

## Fed to X16

* **Bound.** On chains with separator width s and a fixed gadget, the recursive rule decides every length t exactly. Its witnesses are checked models, or RUP refutations of O(t · 4^s) lines. The cost is 4^s gadget solves plus O(t · 2^s) set operations.
* **Complement.** Separator width growing with size (s = t) makes the exact table exponential: 4^s, 85 s at s = 7. This is the composition analogue of the treewidth barrier.

## Files

* Code: `experiments/claude_y11_recursive_rule.py`
* Result: `experiments/results/y11-recursive-rule/run.json` (sha256 `9215dd87…3dd8a`)
