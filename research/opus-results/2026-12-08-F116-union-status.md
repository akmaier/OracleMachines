# F116: union status after the seventeenth freeze (F99 → F114)

Written by Opus (Claude Opus 5.5), 2026-12-08. This updates
[F100](2026-12-08-F100-union-status.md), which covers F75 → F99. No new
experiments; counts come from the saved run files.

## 1. The frozen dispatch (F114, freeze `ce4de524`)

F23's dispatcher is unchanged: the exact front (c3 → r6 parity → f3 mixed),
R1 and the group step ordered by R1's largest component, the cycle-repair
router, and a 10 s CPU budget. The group step is F99's (F100 §1), with two
changes:

* **Unit-propagation pre-check** ([F109](2026-12-08-F109-unit-propagation.md),
  [F110](2026-12-08-F110-up-split.md)). After deduplication and
  normalization, each kernel is first tried with unit propagation; only
  kernels UP does not refute go to the selector. UP refutes 6,757 of 6,758
  measured split kernels (99.99 %) at about 0.035 ms each, against about
  2.1 ms for the selector.
* **Cap 3,072 after reduction** ([F112](2026-12-08-F112-cap-choice.md)),
  up from 1,024 (F99) and 1,536 (F106).

## 2. Freeze history since F99

| freeze | inputs | direct-only (SAT + UNSAT) | fallback-only | unknown | max decided CPU | result |
|---|---:|---:|---:|---:|---:|---|
| F99 | 1,329 | 542 + 219 | 0 | 74 + 34 | 4.50 s | [F99](2026-12-08-F99-union.md) |
| F106 (+ family 3, cap 1,536) | 1,489 | 666 + 252 | 0 | 74 + 37 | 6.44 s | [F106](2026-12-08-F106-union.md) |
| **F114** (UP, cap 3,072) | **1,489** | **666 + 255** | **0** | **74 + 34** | **6.87 s** | [F114](2026-12-08-F114-union.md) |

Every freeze lost nothing against its predecessor on identical hashes, with
0 wrong verdicts. F106 gained f2_g7_29 over F99; F114 gained f3d_g8_7, 23
and 25 over F106. Over the session's seventeen freezes the direct UNSAT
count has grown from 157 (F43) to 255.

## 3. Coverage by generator (F114)

| family | g | SAT | UNSAT | notes |
|---|---|---|---|---|
| F18 + F30 cross tables | 2–10 | all | all | g = 10 max 3.52 s |
| family 2 ([F80](2026-12-08-F80-second-family.md)) | 6–8 | 106 / 106 | **12 / 14** | f2_g8_19, f2_g8_20 need cap 4,096 (8.4 s) |
| family 3 ([F101](2026-12-08-F101-third-family.md)) | 6, 8 | 74 / 74 | 6 / 6 | |
| family 3 dense ([F102](2026-12-08-F102-dense-third-family.md)) | 6, 8 | 50 / 50 | **29 / 30** | f3d_g8_13 needs cap 4,096 (8.4 s) |
| random 3-CNF residue | – | 0 / 74 | 0 / 31 | declined, also at 60 s ([F65](2026-12-08-F65-residue-sixty.md)) |

The three structured unknowns are all refuted at cap 4,096 within 8.35–8.75 s
(F112, three repeats), which leaves too little margin under the observed
load for a frozen default.

## 4. Certification

* **One command per union**, all from saved artifacts:
  * [F82](2026-12-08-F82-certificate-replay.md): F75, 227 / 227;
  * [F87](2026-12-08-F87-certificate-replay.md): F84, 236 / 236;
  * [F94](2026-12-08-F94-certificates.md): F93 and F99, 256 / 256;
  * [F108](2026-12-08-F108-certificate-replay.md): F106, **289 / 289**;
  * [F115](2026-12-08-F115-certificate-replay.md): F114, **292 / 292**, 0 missing.
* **Per source** ([V9](2026-12-08-V9-reconcile.md)). One command rebuilds a row per unique
  source (1,480). Every one of the 290 unique UNSAT decisions has an
  accepted proof from the original source, and the review's replay agrees
  on every decision.
* **New certificate sources since F100:**
  * [F107](2026-12-08-F107-family3-certificates.md): 33 F85 certificates
    for family 3 and f2_g7_29, 33 / 33 accepted, 22 MB;
  * [F111](2026-12-08-F111-compact-certificates.md): the same 33 without
    the `covers` list, 33 / 33 accepted, 2.7 MB (8.2× smaller), same check
    cost;
  * [F113](2026-12-08-F113-hard-certificates.md): compact certificates
    for the six inputs refuted only at cap 4,096, 6 / 6 accepted, 2.7 MB.
    All three of F114's structured unknowns now have checked certificates.
* **Separator checker** ([V1](2026-12-08-V1-separator-checker.md)). R1's
  table checker accepted a forged refutation. A strict checker replaces it.
  No union certification used the old one: R1's UNSAT verdicts are covered
  by F77's RUP proofs.
* **Deadline** ([V2](2026-12-08-V2-charged-proofs.md)). The certification
  above is offline. With proof production and checking charged to a
  10 s cold deadline, only 1 of the 33 F111 sources is certified.
* **The certificates rebuild kernels by replay and refute each with an
  independent DPLL** (or an empty clause), so they depend neither on
  assembly (F90/F97) nor on the UP pre-check or the router's selector.

## 5. Assumptions and their checks

Unchanged from F100 §5: locality checked directly on 12,272 pairs with 0
mismatches ([F81](2026-12-08-F81-locality-check.md)); assembled kernels
identical to replayed ones on 3,469 (F90) and 3,911 (F97) kernels. UP is a
sound refutation (a unit-propagation conflict is a resolution proof), and
`trial()` checks every verdict it contributes to.

## 6. Open limits

* **Split cost is now about 2.3 ms per surviving cover** (F110, F112), down
  from about 5 ms (F103). What remains is probing, assembly and
  normalization; the selector runs on almost no kernel.
* **Three structured unknowns** need about 3,400–3,600 surviving covers.
  Cutting the per-cover cost further (probes, normalization) or reducing
  the covers (stronger collapse) would bring them under 10 s with margin.
* **The random 3-CNF residue** (74 + 31) is unchanged since F23.
* **Certificate size.** F17-format files with `covers` are large (22 MB
  for F107). F111 rewrote F107's in the compact form, and F117 rewrites
  F85's and F94's.
* **Coverage of arbitrary CNFs.**
  * All 1,063,461 CNFs with n ≤ 4, k ≤ 4 and n = 5, k ≤ 3 are decided
    ([V10](2026-12-08-V10-partition.md)).
  * PHP(n+1, n) is declined for n = 4–9 ([V8](2026-12-08-V8-growing-families.md)).
    PHP(5,4) is the cheapest checked counterexample.
* **Transfer** ([V3](2026-12-08-V3-transfer-panel.md)). On a fresh frozen
  panel, F114 equals F106. The separator rule transfers. Seven SAT sources
  are decided in only one of their two signed presentations.
