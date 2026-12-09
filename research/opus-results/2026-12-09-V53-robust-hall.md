# V53: a noise-robust Hall search

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V53.

* **Code:** [`experiments/claude_v53_robust_hall.py`](../../experiments/claude_v53_robust_hall.py).
* **Output:** [`run.json`](../../experiments/results/claude-v53-robust-hall/run.json) and
  [`run.jsonl`](../../experiments/results/claude-v53-robust-hall/run.jsonl).
* **Inputs:** V52's frozen 26-instance panel (assertions are against its
  manifest) and V38's 2,178 inputs as controls. V46's own instances were
  planned but not run; V52 already covers the same families at larger sizes.
* **Replay:** `python3 -m experiments.claude_v53_robust_hall`. It takes
  about 2 h, almost all of it on the controls.

## Method

V46's Hall search runs on the **structural sub-formula**, which keeps two
kinds of clause:

* every all-negative binary clause (an exclusion);
* every clause in which each literal has an exclusion partner. This is
  "matching-shaped": each literal is an edge that some hole constrains.

The certificate names only source clauses. V46's unchanged checker verifies
it against the **full** source, so a contradiction found in the sub-formula
is also one in the source. The filter therefore cannot produce an unsound
certificate. At worst it gives a miss.

The planned fallback, dropping odd-cycle components, was **not
implemented**. The diagnosis below shows a simpler fix.

## Results (0 wrong answers, 0 certificates on SAT inputs)

| V52 family | n | V46 | V53 |
|---|---|---|---|
| weak PHP | 6 | 6 | 6 |
| planted | 4 | 4 | 4 |
| near miss (UNSAT, V52 design flaw) | 4 | 4 | 4 |
| **noisy** | 4 | **0** | **3** (a = 20, 50, 100) |
| unbalanced tilings | 4 | 4 | 4 |
| balanced tilings (SAT) | 4 | 0 | 0 |

On the structural families the CPU is the same as V46's (≤ 0.042 s).

**Miss at noisy a = 200: diagnosed after the run.** Any all-positive noise
clause passes the filter, because every edge variable appears negatively in
some exclusion. In the noisy instances, 2, 3, 9 and 31 noise clauses
survive at a = 20, 50, 100 and 200, and all of them are all-positive. When
the surviving noise clauses are removed from the sub-formula, `V46.find`
returns a certificate, and the full-source check accepts it on all four
instances. So the miss is caused by the filter letting noise through, not
by the Hall search.

**Controls (V38's 2,178 inputs).**
* V53 certifies 17 inputs. All are UNSAT by ground truth: V3 PHP 2, V8 PHP
  8 and V31 clique colourings 7.
* It gives **0 certificates on SAT inputs**.
* On the V31 colourings it decides the same 7 as V46 did (5 unsat and 2
  perturbed).

**Cost is the problem.**
* The median control takes 0.0 s, but **702 of the 2,178 controls take more
  than 1 s**.
* The maximum is 9.2 s, on the F114 `g10_*` family.
* As a dispatch step placed before CDCL, this would take most of the 10 s
  budget on inputs that Hall never decides.

A profile of `exclusions`, `structural` and `find` on `g10_6`, run outside
`trial()`, had not finished after 600 s. Some step therefore has no bound
on its own; inside `trial()` the budget cut it off. That points to the
uncapped search, not to the filter.

## Verdict

The filter recovers the noisy family at 3 of 4 sizes and costs nothing in
soundness. Two follow-ups are needed:

* **V54:** reject candidate clauses that do not fit the matching shape
  (more than one literal per hole, or overlap with another candidate), and
  retry. Test against a growing noise rate.
* **V55:** cap and profile the search cost before V53 enters a dispatch.

V48's dispatch keeps V46, unchanged.
