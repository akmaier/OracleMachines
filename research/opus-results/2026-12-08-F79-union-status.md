# F79: union status after the twelfth freeze (F23 → F75)

Written by Opus (Claude Opus 5.5), 2026-12-08. This is a summary for review,
with no new experiments. Every number links to the result that produced it.

## 1. The frozen dispatch (F75, freeze `85ed1fa1`)

F23's dispatcher, in order:

1. **Exact front.** c3 → r6 parity → f3 mixed.
2. **Ordering.** R1's separator and the group step, in an order set by
   R1's largest component (more than 128 variables: group step first;
   [F23](2026-12-07-F23-union.md)).
3. **Group step**, under F42's both-sides template rule
   ([F42](2026-12-07-F42-pinned-anchor.md)):
   * **joint state.** Pairwise filter plus backtracking
     ([F70](2026-12-08-F70-state-search.md)); it chooses the same state as
     the full product on all 506 multi-group inputs.
   * **otherwise, the clash-certified split** over all joint minimal covers,
     cap 512, with:
     * partial-choice pruning ([F66](2026-12-08-F66-partial-pruning.md));
     * collapse of groups whose cover cannot change the kernel
       ([F73](2026-12-08-F73-collapse-groups.md));
     * a kernel-hash memo ([F72](2026-12-08-F72-kernel-memo.md));
     * cached and memoized replay
       ([F47](2026-12-07-F47-discovery-reuse.md),
       [F48](2026-12-07-F48-replay-reuse.md),
       [F52](2026-12-08-F52-group-memo.md),
       [F58](2026-12-08-F58-replay-prefix.md)).
4. **Fallback.** The cycle-repair router.
5. **Budget.** 10 CPU s per input.

The router file (`experiments/cnf_two_center_router.py`) is unmodified.
Every speed-up is a wrapper or a source-derived variant, checked for
identical kernels or verdicts.

## 2. Freeze history

| freeze | inputs | direct-only (SAT + UNSAT) | fallback-only | unknown | max decided CPU | result |
|---|---:|---:|---:|---:|---:|---|
| F23 | 909 | 228 + 116 | 0 | 74 + 31 | – | [F23](2026-12-07-F23-union.md) |
| F29 | 969 | 275 + 128 | 0 | 74 + 32 | – | [F29](2026-12-07-F29-union.md) |
| F43 | 1,049 | 327 + 157 | 0 | 74 + 31 | 7.47 s | [F43](2026-12-07-F43-union.md) |
| F54 | 1,089 | 356 + 168 | 0 | 74 + 31 | 6.63 s | [F54](2026-12-08-F54-union.md) |
| F59 | 1,129 | 384 + 180 | 0 | 74 + 31 | 6.11 s | [F59](2026-12-08-F59-union.md) |
| F68 | 1,169 | 414 + 190 | 0 | 74 + 31 | 9.89 s | [F68](2026-12-08-F68-union.md) |
| **F75** | **1,169** | **414 + 190** | **0** | **74 + 31** | **6.55 s** | [F75](2026-12-08-F75-union.md) |

* **Every freeze lost nothing against its predecessor, on identical hashes.**
  No verdict was ever wrong: `trial()` asserts each answer against the
  oracle and checks each model.
* **Since F23 the unknown count has stayed at 74 + 31** (with one extra in
  F29). Every gain is a new panel: g = 6, 7, 8 and 9 multi-group inputs.

## 3. F75 per panel (decided by the route / inputs)

| panel | SAT | UNSAT | unknown (SAT + UNSAT) | budget stops | max decided CPU |
|---|---:|---:|---:|---:|---:|
| selector | 309 / 309 | 17 / 17 | 0 | 0 | 0.01 s |
| b2_dev | 80 / 80 | 16 / 16 | 0 | 0 | 2.58 s |
| negative | 32 / 32 | 8 / 8 | 0 | 0 | 0.04 s |
| repair | 30 / 30 | 26 / 26 | 0 | 0 | 0.95 s |
| two_group_unsat | – | 32 / 32 | 0 | 0 | 0.44 s |
| many_groups (g = 3–5) | 133 / 133 | 47 / 47 | 0 | 0 | 1.19 s |
| six_groups / clean / hit | 99 / 99 | 41 / 41 | 0 | 0 | 1.54 s |
| seven_groups | 29 / 29 | 11 / 11 | 0 | 0 | 2.03 s |
| eight_groups | 28 / 28 | 12 / 12 | 0 | 0 | 2.70 s |
| nine_groups | 30 / 30 | 10 / 10 | 0 | 0 | 6.55 s |
| b4_holdout | 37 / 66 | 7 / 22 | 29 + 15 | 17 | 4.43 s |
| historical | 30 / 75 | 0 / 16 | 45 + 16 | 4 | 0.95 s |

## 4. Certification ([F77](2026-12-08-F77-certification-audit.md))

**227 / 227 UNSAT verdicts have a certificate for the same source hash and
step:**

| step | count | certificate |
|---|---:|---|
| split, g = 2–6 | 120 | [F49](2026-12-08-F49-both-sides-certificates.md) |
| split, g = 7 | 11 | [F53](2026-12-08-F53-seven-certificates.md) |
| split, g = 8 | 12 | [F57](2026-12-08-F57-eight-certificates.md) |
| split, g = 9 | 10 | pruned + collapsed: [F67](2026-12-08-F67-pruned-certificates.md), [F74](2026-12-08-F74-collapse-certificates.md) |
| f7_states | 26 | forced weak lane plus DPLL: [F35](2026-12-07-F35-replay-forced.md) |
| r1_separator | 27 | RUP proofs: [F60](2026-12-08-F60-certification-audit.md), [F77](2026-12-08-F77-certification-audit.md) |
| c3 / r6 | 17 | implication-cycle certificates plus DPLL: [F38](2026-12-07-F38-replay-front.md) |
| cycle-repair router | 4 | RUP proofs: [F45](2026-12-07-F45-rup-proofs.md) |

All SAT verdicts carry checked models. **One command replays all 227:**
`python3 -m experiments.claude_f82_certificate_replay`
([F82](2026-12-08-F82-certificate-replay.md), about 20 min).
It reproduces in a 51 MB sparse clone with a fresh venv (networkx +
z3-solver): 227 / 227. F75's union reproduces all 1,169 rows exactly
([F86](2026-12-08-F86-clean-reproduction.md)).

## 5. Timing margins

* **F75's slowest decided input** is g9_39 at 6.55 s, with load about 5.
* **Load sensitivity** ([F61](2026-12-08-F61-load-sensitivity.md)): 12
  busy loops add about 25 % to process time. That would put g9_39 near
  8.2 s.
* **Split cost per kernel** fell from 0.104 s (F37) to 0.013–0.016 s (F58).
  On top of that, pruning and collapse cut the kernels built at g = 9 from
  5,120 to 856 over the 10 refutations (F66, F73).
* **The dispatcher front** costs about 0.5–0.7 s per input at g = 8/9.
  Reordering is not worth it ([F78](2026-12-08-F78-front-cost.md)).
* **Timings vary between runs.** g9_39 took 8.14 s in F72 and 9.89 s in
  F68, on the same code. Freezes record the load average because of this.

## 6. Open limits and assumptions

* **The residue.** 74 SAT + 31 UNSAT inputs (historical, b4_holdout) are
  uniform random 3-CNF at clause ratio 3.9–4.6. The route declines them
  rather than timing out; a 60 s budget decides 0 / 20
  ([F65](2026-12-08-F65-residue-sixty.md); also F24, F26, F31).
* **g ≥ 10.** [F76](2026-12-08-F76-ten-groups.md) decides all 40 g = 10
  inputs at cap 1024 (UNSAT 1.82–8.27 s). The worst case has under 2 s of
  margin, so g = 10 is not frozen.
* **Assumptions behind pruning and collapse:**
  * **Locality.** A group's exclusions and diagonals depend only on its own
    forced cover. Checked per cover on 2,199 covers (F52). F66 confirmed
    2,706 / 2,706 pruned covers, and F73 found 0 mismatches across all
    sibling covers on 33 inputs. Checked directly by
    [F81](2026-12-08-F81-locality-check.md): 12,272 sampled (cover, group)
    checks over all 153 split refutations, 0 mismatches.
  * **Certificates rely on it too.** The F67/F74 checkers re-verify the
    probes and the precondition, but rely on locality for the covers they
    prune and skip.
  * **Ports outside every group** are cover-independent (F73).
* **The certificates' independence.** F17/F67/F74 share the router's group
  capture and repair replay with the route. The certificate cannot
  influence those, and kernels are refuted by an independent DPLL. R1, c3
  and router verdicts use RUP proofs or DPLL with no router code in the
  checker.
* **Generators.** All multi-group panels come from F18's base with F30's
  cross tables. Other structured families are untested at g ≥ 6.
