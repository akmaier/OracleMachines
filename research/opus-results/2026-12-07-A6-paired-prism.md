# A6 — source decision on paired-defect prisms at every size

Written by Opus (Claude Opus 5.5), 2026-12-07. Resumes the interrupted checkpoint.

* **Base revision:** `6873871c` (experiment file unchanged from that commit).
* **Command (124 CPU s):** `python3 -m experiments.claude_a6_paired_prism`
  (needs `networkx` through `claude_b3_restriction_reuse`).
* **Output:** [`experiments/results/claude-a6-paired-prism/run.jsonl`](../../experiments/results/claude-a6-paired-prism/run.jsonl)
  holds one JSON row per input, then the full dump with per-choice details.
* **Panel:** `essential_family(prism_seed(side, charge), r, paired_defects=True)`.
  Prism side is 3, 5 or 7, the charge is SAT or UNSAT, and r is 2, 4, 6 or 8, giving 24 sources
  with 5,596–80,238 clauses. **Every** admissible endpoint choice is forced
  for r ≤ 6 (2, 4 and 8 choices). For r = 8, the first 8 of 16 choices are forced.
  Each choice goes through the certified repair path
  (`claude_a1_repair_verdict.forced_complete`). Z3 checks the verdict only.

## Measured result (24/24 sources, 128 forced choices)

| side | kernel strong (vars/clauses) | kernel weak | sources (SAT+UNSAT) × r | excluded ports | roles | kernels isomorphic across choices and r | decisions correct |
|---:|---|---|---|---|---|---|---|
| 3 | 17 / 58 | 17 / 56 | 2 × {2,4,6,8} | 3r/2 | all nonhub connector | yes (one WL class, VF2-verified) | 8/8 |
| 5 | 23 / 86 | 23 / 84 | 2 × {2,4,6,8} | 3r/2 | all nonhub connector | yes | 8/8 |
| 7 | 29 / 114 | 29 / 112 | 2 × {2,4,6,8} | 3r/2 | all nonhub connector | yes | 8/8 |

* For every forced choice, the excluded set is **exactly** the r mixed
  (reversed) connector ports plus the chosen endpoint of each of the r/2 pairs.
  The `all_exact_exclusion` check passes on 24/24.
* Every excluded port is at the **nonhub** connector position (24/24). No seed,
  lock or hub port is excluded in either bound.
* Within each (side, charge), all choices and all r give one strong and one weak
  kernel up to verified signed isomorphism. Only the side changes the kernel:
  3·side + 8 variables, 14·side + 16 strong clauses and 14·side + 14 weak
  clauses. The SAT/UNSAT charge does not change the size.
* Strong SAT appears exactly on SAT charges, and weak UNSAT exactly on UNSAT
  charges. All 24 hashes are in `run.jsonl`.

## All-size argument

The assumptions are the paired-defect `essential_family` with any even r ≥ 2,
any prism side and any signed renaming. It builds on the
[composition argument](2026-12-08-repair-composition.md), steps 1–4 and 7, and on the
[guarded-kernel terminal](../complementary-demand-bounds.md).

1. **Exclusion set.** Fix an admissible choice X, meaning one endpoint per pair.
   * By composition step 4 the parity system without X is consistent, so the
     completion fits every retained non-mixed type in one orientation. None of
     them is excluded.
   * By composition step 7, each endpoint in X agrees with the completion on
     old bits and disagrees on its z-bit. It misses both orientations and is
     excluded.
   * Each mixed port carries an anchor literal and its negation, so it misses
     both orientations.
   * Hence excluded = mixed ∪ X, of size r + r/2, for every r and every
     choice. The run confirms this at 128 forced choices.
2. **Roles.** The mixed ports and the defect endpoints are half-support
   connector ports (`half_ports`/`half_pair`). These sit at the nonhub position
   of their connector table.
   * The role classifier confirms this on all 24 sources.
   * The argument uses this generator fact. It is not derived from raw clauses.
3. **Terminal kernel.** With only nonhub connector ports excluded:
   * every seed and lock port survives in both bounds;
   * every strong connector keeps both hub ports;
   * every weak connector that survives contains both hubs with aligned signs.

   This is exactly the premise of the guarded-prism terminal. Opposite hubs
   satisfy all connectors, independent locks are satisfied, and Gaussian
   elimination decides the vertex parity equations. The kernel and its
   decision depend only on the prism, not on r or X.
4. **Lift.** A strong model lifts through the original demands. Fresh y-bits
   and z-bits take the completion's values, and every original clause is
   checked. A weak refutation proves the source UNSAT, as in the existing
   bounds proof. Both charges are therefore decided correctly for every prism
   side, every even r ≥ 2 and every admissible choice.

No counterexample exists in this family. Odd r leaves one unpaired defect bit.
It falls under the same steps, because an unpaired defect bit has no conflict,
but it was not run here.

## Where the sizes enter

* **Input.** With t = 2r + 2 twin bits, the clause count grows roughly
  quadratically in r for a fixed side: 5,596 / 14,394 / 27,240 / 44,134 for
  side 3. Recognition, discovery and the final clause check are linear in that
  input.
* **Certificate.** The certificate holds the anchor (t = 2r + 2 signed labels)
  plus r/2 repair steps. Each step records a constant-length odd walk
  (root → endpoint → z-bit → endpoint → root), so the size is O(r). Replay is
  linear in certificate plus input.
* **Kernel and terminal.** The kernel has constant size in r, namely
  3·side + 8 variables. Terminal cost depends only on the prism side, and
  Gaussian elimination is polynomial in it.
* **Search.** Reverse-delete visits at most ⌊r/2⌋ + 2 greedy and ⌊r/2⌋ + 1
  re-admission systems (composition result). This run *enumerates* choices
  only to show that the choice is irrelevant.

## Unverified or limited

* The r = 8 rows force 8 of the 16 choices. The proof covers the rest.
* The roles in step 2 come from generator numbering, used for analysis only.
* Prism sides above 7 and r above 8 were not run here. Composition ran r ≤ 32
  on a different seed. The kernel constancy claim for larger sizes rests on
  steps 1–3.
