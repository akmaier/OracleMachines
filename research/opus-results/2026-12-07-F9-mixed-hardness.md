# F9 — Mixed two-group tables are NP-hard

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after R6 and F3.

* **Base revision:** `c6d83590`.
* **Command (94 CPU s):** `python3 -m experiments.claude_f9_mixed_hardness`
* **Code:** [`experiments/claude_f9_mixed_hardness.py`](../../experiments/claude_f9_mixed_hardness.py).
* **Output:** [`experiments/results/claude-f9-mixed-hardness/run.json`](../../experiments/results/claude-f9-mixed-hardness/run.json).

## Claim

C3's class consists of two-bit groups and required width-3 tables of
full-demand ports. **It is NP-complete even when every table spans at most
two groups.** C3 placed the hardness boundary at three-group tables. That
boundary is not the only one. Two-group tables become hard exactly through
**mixed** groups, where a complementary parity side meets bit-literal sides.

## Reduction from 3-SAT

Let φ have variables 1..n and clauses C_1..C_m. Use T = 11 and F = 00.

| construct | table(s) | meaning |
|---|---|---|
| variable group X_v | `[X_v = T, X_v = F, X_v = F]` | X_v ∈ {T, F} |
| clause group C_j, 3 literals | `[C_j = 00, C_j = 01, C_j = 10]` | which literal is satisfied |
| link for literal k of C_j on v | `[C_j = c_a, C_j = c_b, X_v = (T if positive else F)]`, {a, b} = {1,2,3} − {k} | (C_j ≠ c_k) ∨ literal k is true |
| unit clause | `[X_v = lit]` × 3 | forces the literal |
| 2-literal clause | clause group with two values, one port repeated | same pattern |

**Size and shape.** There are n + 4m tables and 2(n + m) bits. Every table
has width 3 and touches at most two groups.

**Correctness.**

* Given a model of φ, set X_v accordingly and pick C_j = c_k for a true
  literal k. Every link table is satisfied: through C_j ≠ c_a for a ≠ k, and
  through the true literal for a = k.
* Conversely, C_j = c_k makes the k-th link table force literal k true, so
  each clause has a true literal.
* Therefore φ is SAT iff the source is SAT.

**Why the polynomial routes cannot avoid it.** Any three of the four values
{00, 01, 10, 11} contain a complementary pair. The clause group's side
{01, 10} is therefore a parity side (e = 1), while its other sides, {00, 10}
and {00, 01}, are bit literals. **Every clause group is mixed.** Clause
widths ≤ 2 would avoid this, which matches C3's 2-SAT result. Unless P = NP,
no polynomial rule decides all mixed two-group inputs. F3's forced-literal
fixpoint is therefore necessarily incomplete, and so is F5's GF(2)
extension.

## Exhaustive check

The panel is every CNF over variables {1, 2, 3} with at most 3 clauses of
width 1–3 on distinct variables. There are 26 possible clauses, giving 2,952
formulas: 2,853 SAT and 99 UNSAT.

* **Correctness and shape:** source verdict = truth of φ = Z3 on 2,952/2,952,
  and every table spans at most two groups.
* **How the polynomial routes fare on the reduced sources.** There are no
  wrong answers.

  | route | SAT | UNSAT | declined |
  |---|---:|---:|---|
  | C3 | 913 | 75 | 1,964 complementary side |
  | R6 | 1 | 0 | 2,951 mixed group |
  | F3 exact | 339 | **99 (all)** | 2,514 unresolved XOR |

  At this tiny size F3 still refutes every UNSAT reduction. The hardness
  shows up in scale, not here.

## Consequences

* The C3 remainder is **NP-complete in general** once many groups are
  allowed, even with two-group tables only. R6's "conjectured, not proved"
  is now settled for the class. The width-3 auxiliary-group concern from R6
  does not arise, because clause groups play the auxiliary role directly.
* F3 and F5 are sound partial deciders of an NP-complete class. Their value
  is measured coverage, not completeness.
* **Next falsifiable step:** on reductions of random 3-SAT near the threshold
  (n = 20–50), measure how F3 exact and F5 coverage decay with n. The
  prediction is that UNSAT coverage collapses first.
