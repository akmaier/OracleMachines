# F34: consolidated union status after F29

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F31.
No new runs: every number comes from a linked, committed output.

## Latest freeze

* **Freeze.** F29, commit `aa9500d0`:
  [manifest](../../experiments/results/claude-f29-union/manifest.json) and
  [run](../../experiments/results/claude-f29-union/run.jsonl).
* **Replay command.** `python3 -m experiments.claude_f29_union` (36 CPU min).
* **Dispatch.** The 10 s budget is shared by all steps, and the first
  decision wins.
  1. **Exact front:** C3, then R6 parity, then F3 mixed.
  2. **Group step before R1** when R1 would solve a component of more than
     128 variables (F23). Otherwise R1 first, with its pair search gated at
     128 variables (U1).
  3. **Group step:** capture every group under F21's tie-break.
     * If a joint state exists, force it and let the router decide.
     * Otherwise run the clash-certified split, with at most 64 joint covers
       (F16).
  4. **Cycle-repair router.**

## Counts by panel (969 inputs, 0 wrong)

| panel | inputs | SAT direct-only | UNSAT direct-only | overlap | unknown |
|---|---:|---:|---:|---:|---:|
| selector | 326 | 0 | 0 | 326 | 0 |
| many groups (F18) | 180 | 133 | 47 | 0 | 0 |
| B2 development | 96 | 46 | 8 | 42 | 0 |
| historical | 91 | 0 | 0 | 30 | 61 |
| B4 holdout | 88 | 19 | 3 | 22 | 44 |
| six groups (F25) | 60 | 47 | 12 | 0 | 1 |
| repair | 56 | 30 | 26 | 0 | 0 |
| negative controls | 40 | 0 | 0 | 40 | 0 |
| two-group UNSAT (F7) | 32 | 0 | 32 | 0 | 0 |
| **all** | **969** | **275** | **128** | **460** | **106** |

There is no fallback-only input in any freeze since U1.

## Decisions by step, and what backs each verdict

| step | SAT | UNSAT | what backs the verdict |
|---|---:|---:|---|
| C3 / R6 / F3 exact front | 258 | 17 | SAT: model checked on the original clauses by `trial()`. UNSAT: exact procedure (R2, R6, F3 docs), agrees with Z3. |
| R1 separator | 158 | 27 | SAT: checked model. UNSAT: saved refutation table, replayed from the original clauses (R1 doc). |
| joint state + router | 229 | 26 | SAT: checked model. UNSAT: router verdict under one forced joint state, on the repair panel only. Agrees with Z3, **but no independent replay in this series** (F35). |
| clash-certified split | 0 | 91 | **79 of 91 replayed** by F17's checker (F28), with an independent DPLL on every strong kernel. The 12 g = 6 refutations (F29) are not yet replayed. |
| cycle-repair router | 53 | 4 | SAT: checked model. UNSAT: **corrected by F38**: no layer is built. The fallback `selector_route` refutes by conflicts with no saved certificate, so these are backed by an independent source DPLL only. |

Every SAT verdict carries a model that `trial()` checks on every original
clause. Every verdict is also compared with Z3.

## Out-of-scope controls (106 unknowns)

* **Composition.** 61 historical (57 archive and 4 random), 44 B4 holdout,
  and g6_45.
* **Where they stop (F24).** 84 decline within budget and 21 stop in the
  router.
* **More budget does not help (F26).** At 60 s, 0 / 21 are decided; each
  declines by 24 s.
* **Structure (F27).** The 105 non-group unknowns are uniform 3-CNF with no
  unit or binary clause and no articulation point, at a clause/variable
  ratio of 3.90–4.60. Every step keys on structure these inputs lack.
* **Pure literals (F31).** Eliminating them decides 0 / 15.
* **g6_45** is a structured miss, not a control. It has 128 joint covers
  because one port is the y end of 4 tables (F30). F33 tests a cost-aware
  cap on it.

## Results that bound the method

* **Hardness (F9).** The mixed-group problem is NP-hard, so the split is
  exponential in the number of groups.
* **Soundness (F13, F15, F19).** The split lemma holds under SOE. Pairwise
  clash implies SOE, and clash is proved for the whole `essential_family`.
* **Cover counts (F30, F32).** A group has more than 2 minimal covers iff a
  port is the y end of at least 4 cross tables. The rule is exact on 1,560
  groups. The joint-cover count is therefore predictable from the tables:
  2^g when nothing is hit.

## Open questions

1. **F35.** Independent replay of the 26 repair-panel UNSAT verdicts
   reached under a forced joint state. Also the 12 g = 6 split refutations.
2. **F33.** Does a cost-aware split cap recover any input over 64 covers
   within 10 s (g6_45 and F32's hit set)?
3. **3 vs 4 covers.** What decides whether a hit group has 3 or 4 covers
   (F30)?
4. **A recognizer for near-threshold uniform 3-CNF.** None is in sight
   (F27), so these are best kept as controls.
