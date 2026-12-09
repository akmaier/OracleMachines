# W4: remove the supplied modulus and generator labels

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W4.
Base commit: `862c1c2d`. The policy was frozen in `c7f881ce`, before the
run.

* **Code:** [`experiments/claude_w4_blind_modulus.py`](../../experiments/claude_w4_blind_modulus.py).
* **Output:** [`run.json`](../../experiments/results/w4-blind-modulus/run.json),
  with per-input source hashes, and [`decoys.json`](../../experiments/results/w4-blind-modulus/decoys.json).
* **Replay:** `python3 -m experiments.claude_w4_blind_modulus` (about
  2 min), then `python3 -m experiments.claude_w4_blind_modulus --decoys`.

## Blind policy

The policy sees only the raw CNF.

1. Detect all exactly-one groups: an at-least-one clause with all its
   pairwise exclusions, at the literal level (V96).
2. The candidate moduli are the group sizes that are prime and at most 11,
   most frequent first.
3. For each candidate, run `linear_modq` inside a nested-timer slice with
   an equal share of the remaining budget. The search is V110's, with
   V118's per-clause tuple enumeration, and its checker is V105's,
   corrected in W1.
4. Decline if no candidate yields a checked refutation.

The **given** arm receives the generator's modulus. Each arm gets 10 CPU s
per input. Generator labels and renaming maps are never visible to the
blind arm.

## Main run (0 wrong; **0 SAT certified**)

| family, truth | n | blind | given | CPU (blind / given) |
|---|---|---|---|---|
| fresh Tseitin mod q (held-out, seed 4004; q = 3 with d = 5, 6; q = 5 with d = 3, 4; v = 20, 50), UNSAT | 8 + 8 renamed | **16** | 16 | 4.37 / 4.05 s |
| the same, SAT siblings | 8 + 8 | 0 | 0 | 2.89 / 2.51 s |
| V110 3-LIN, UNSAT | 11 + 11 | **22** | 22 | 0.95 / 0.94 s |
| V110 3-LIN, SAT | 13 + 13 | 0 | 0 | 1.37 / 1.27 s |
| V111 non-linear, UNSAT / SAT | 8 + 8 / 24 + 24 | 0 | 0 | 0.19 / 0.37 s |
| unrelated: PHP(9, 8), parity K_13, random 3-CNF, with renamed copies | 6 | 0 | — | < 0.01 s (no candidate) |

* **The blind route decides exactly what the given route decides**: 38 of
  38 UNSAT instances, including all 16 held-out Tseitin instances (their
  32 source hashes are in `run.json`). It costs 5–10 % more CPU, mostly
  the group detection.
* **The candidate was inferred correctly every time** in the main panel.
  Every source with one-hot structure had exactly one candidate, its true
  q. The unrelated families have no prime-size exactly-one groups, so they
  produced no candidate. PHP's pigeon clauses lack pairwise exclusions,
  and K_13's groups have size 12. Their decline costs under 0.01 s.
* **This run never needed a wrong-modulus scan.** Every decline above was
  the one true candidate tried and rejected.

## Decoys (supplementary, added after the main run)

To force wrong-modulus scans, exactly-one groups of sizes 2, 5 and 7 were
added over fresh variables to Tseitin instances (q = 3 with d = 5; q = 5
with d = 3; v = 20). There are more decoy groups than real ones, so wrong
candidates come first. Results are in `decoys.json`.

| instance | candidate order | tried | blind | given | CPU (blind / given) |
|---|---|---|---|---|---|
| q = 3 UNSAT, original and renamed | 2, 5, 7, 3 | 4 | ✓ | ✓ | 0.13 / 0.08 s |
| q = 3 SAT, original and renamed | 2, 5, 7, 3 | 4 | declined | declined | 0.10 / 0.05 s |
| q = 5 UNSAT | 2, 5, 7 | 2 | ✓ | ✓ | 0.05 / 0.03 s |
| q = 5 SAT | 2, 5, 7 | 3 | declined | declined | 0.04 / 0.02 s |

The wrong moduli are scanned and rejected, which costs about 1.7–2× here.
Decisions and declines match the given arm.

## Cost bound and its scope

For a candidate q, a vertex with d incident groups and c local clauses
costs O(c · q^{d−k} + q^d) for tuple generation, where k is the number of
groups a clause touches. Its nullspace costs O(q^d · (qd)²). The global
elimination over E local equations with at most qd nonzeros is polynomial
in E and the number of variables. The policy tries at most 5 candidates,
the primes up to 11.

So the route is polynomial in the input size **for fixed q and fixed local
arity d**. It is exponential in d, through q^d, and does not cover moduli
above 11 or composite moduli. For q = 4, Z_4 is not a field; the `eo_modq`
all-ones route of V104 handles that case. The measurements cover v ≤ 50,
d ≤ 6 and q ∈ {3, 5}, from these generators.
