# F100: union status after the fifteenth freeze (F75 → F99)

Written by Opus (Claude Opus 5.5), 2026-12-08. This updates
[F79](2026-12-08-F79-union-status.md), which covers F23 → F75. No new
experiments.

## 1. The frozen dispatch (F99, freeze `b7145dc0`)

F23's dispatcher is unchanged:

* the exact front (c3 → r6 parity → f3 mixed);
* R1 and the group step, ordered by R1's largest component;
* the cycle-repair router;
* a 10 s CPU budget.

The group step now does the following, under F42's both-sides rule.

* **Joint state.** Pairwise filter plus backtracking (F70).
* **Otherwise, the clash-certified split:**
  * **One probe pass.** One full discover + replay per cover index gives
    each group's exclusions, strong-lane signatures, and per-port
    diagonals ([F92](2026-12-08-F92-assembled-split.md)).
  * **Partial-choice pruning** ([F66](2026-12-08-F66-partial-pruning.md)).
  * **Class-representative collapse.** One cover per signature class per
    group ([F83](2026-12-08-F83-reduced-cap.md), generalizing
    [F73](2026-12-08-F73-collapse-groups.md)).
  * **Cap after reduction.** 1,024 in F99; [F105](2026-12-08-F105-cap-1536.md)
    recommends 1,536, which F106 freezes.
  * **Assembled kernels.** Kernels are built from the probe values instead
    of a replay ([F90](2026-12-08-F90-incremental-kernels.md): identical on
    3,469). Duplicate clauses are dropped before normalization
    ([F97](2026-12-08-F97-cheaper-normalize.md): identical on 3,911;
    [F98](2026-12-08-F98-dedup-split.md)). The kernel is then refuted as
    `strong_unsat` does.

## 2. Freeze history since F75

| freeze | inputs | direct-only (SAT + UNSAT) | fallback-only | unknown | max decided CPU | result |
|---|---:|---:|---:|---:|---:|---|
| F75 | 1,169 | 414 + 190 | 0 | 74 + 31 | 6.55 s | [F75](2026-12-08-F75-union.md) |
| F84 (+ family 2) | 1,289 | 520 + 199 | 0 | 74 + 36 | 6.89 s | [F84](2026-12-08-F84-union.md) |
| F93 (+ g = 10) | 1,329 | 542 + 219 | 0 | 74 + 34 | 5.51 s | [F93](2026-12-08-F93-union.md) |
| **F99** | **1,329** | **542 + 219** | **0** | **74 + 34** | **4.50 s** | [F99](2026-12-08-F99-union.md) |

Every freeze lost nothing against its predecessor on identical hashes, with
0 wrong verdicts. F93 gained 2 over F84.

## 3. Coverage by generator (F99, or the latest measurement where stated)

| family | g | SAT | UNSAT | notes |
|---|---|---|---|---|
| F18 + F30 cross tables | 2–10 | all | all | g = 10 max 4.50 s (F99) |
| family 2: 4-cover groups, 3-group tables ([F80](2026-12-08-F80-second-family.md)) | 6–8 | 106 / 106 | 11 / 14 (F99); 12 / 14 at cap 1,536 | rest refuted in 17.6 s at 60 s ([F98](2026-12-08-F98-dedup-split.md)) |
| family 3, N/P tables ([F101](2026-12-08-F101-third-family.md)) | 6, 8 | 74 / 74 | 6 / 6 | F93's route |
| family 3 dense ([F102](2026-12-08-F102-dense-third-family.md), [F103](2026-12-08-F103-dense-with-dedup.md)) | 6, 8 | 50 / 50 | 26 / 30 | rest refuted in 8.5–16.4 s at 60 s |
| random 3-CNF residue | – | 0 / 74 | 0 / 31 | declined, also at 60 s ([F65](2026-12-08-F65-residue-sixty.md)) |

## 4. Certification

* **One command per union**, all from saved artifacts:
  * [F82](2026-12-08-F82-certificate-replay.md): F75, 227 / 227;
  * [F87](2026-12-08-F87-certificate-replay.md): F84, 236 / 236;
  * [F94](2026-12-08-F94-certificates.md): F93 and F99, **256 / 256**.
* **Certificate kinds:**
  * F17 (full);
  * pruned ([F67](2026-12-08-F67-pruned-certificates.md));
  * collapsed ([F74](2026-12-08-F74-collapse-certificates.md));
  * class-representative ([F85](2026-12-08-F85-class-certificates.md));
  * RUP proofs ([F45](2026-12-07-F45-rup-proofs.md),
    [F77](2026-12-08-F77-certification-audit.md));
  * forced weak lane plus DPLL (F35);
  * implication cycles plus DPLL (F38).
* **Reproduction** ([F86](2026-12-08-F86-clean-reproduction.md)). A 51 MB
  sparse clone with networkx + z3-solver reproduces F82's 227 / 227 and
  F75's 1,169 rows exactly. The path list is in the repository.
  [F88](2026-12-08-F88-repository-size.md) explains why a full clone is
  37 GB.

## 5. Assumptions and their checks

* **Locality.** A group's exclusions and diagonals depend only on its own
  cover; ports in no group depend on nothing.
  * Checked directly on 12,272 (cover, group) pairs with 0 mismatches
    ([F81](2026-12-08-F81-locality-check.md)).
  * Checked indirectly by identical kernels in F52, F58, F66, F73, F83
    (9,600 sibling covers), F90 and F97.
* **Probes keep full replays.** Each (group, cover) pair is validated by
  the router's checks, and the cover-independent checks are shared (F58).
* **The certificates rebuild kernels by replay,** not by assembly, so they
  do not depend on F90/F97.

## 6. Open limits

* **Split cost is about linear in the surviving covers, at about 5 ms
  each** (F103). The 10 s budget supports about 1,500 covers. Inputs with
  more (family 2 at g = 8; dense family 3 at g = 8) are refuted within
  8.5–17.6 s, but not within 10 s.
* **The random 3-CNF residue** (74 + 31) is unchanged since F23.
* **Normalization and the selector now dominate the per-kernel cost**
  ([F95](2026-12-08-F95-assembly-profile.md)). Duplicate kernels are not a
  lever: [F104](2026-12-08-F104-duplicate-kernels.md) found them about
  100 % distinct.
