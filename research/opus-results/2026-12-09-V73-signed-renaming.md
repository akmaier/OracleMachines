# V73: negative control, signed renaming against the capacity certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V73.

* **Code:** [`experiments/claude_v73_signed_renaming.py`](../../experiments/claude_v73_signed_renaming.py).
* **Output:** [`run.json`](../../experiments/results/claude-v73-signed-renaming/run.json).
* **Replay:** `python3 -m experiments.claude_v73_signed_renaming`, about
  40 min. It runs on V62's frozen panel, UNSAT instances only (59).

## Premises tested

V68 makes two assumptions about polarity:

* Supports are computed from the clauses in which an auxiliary variable is
  the **only positive** literal.
* Pigeons are the **all-positive** clauses.

Two signed renamings test them. A renaming preserves satisfiability, so
the truth is unchanged.

* **aux:** flip every auxiliary variable, that is, every variable in no
  all-positive clause.
* **pigeon:** flip every pigeon variable.

## Results (10 CPU s each; 0 wrong)

| encoding (UNSAT) | V68 unrenamed | aux flipped | pigeons flipped |
|---|---|---|---|
| subsets (11) | 9 | 9 | 0 |
| Sinz (24) | 23 | 20 | 0 |
| totalizer (24) | 24 | 21 | 0 |
| **total (59)** | **56** | **50** | **0** |

Per-hole proof attempts below include the satisfiable tries for c below
the true capacity.

| proof attempts | unrenamed | aux flipped | pigeons flipped |
|---|---|---|---|
| direct | 111 | **24** | 89 |
| CDCL fallback | 26 | **109** | 0 |

* **Flipping auxiliaries** makes the supports vanish, as predicted: direct
  proofs drop from 111 to 24, and the CDCL fallback takes over. Coverage
  drops only from 56 to 50. The lost instances are the six largest weak-PHP
  instances: Sinz at (k, n) = (3, 64), (4, 64) and (5, 32), and totalizer
  at (4, 64), (5, 32) and (5, 64). These are exactly the ones V68 could
  decide only through direct proofs.
* **Flipping pigeons** gives 0 of 59. Pigeon detection requires
  all-positive clauses, so no pigeons are found. Holes are still proved (89
  direct proofs), but nothing can be matched to them. This is the same
  weakness V44 found for positive counting, which V45 fixed with
  literal-level pigeons.
* Neither renaming produces a wrong answer. The certificate's soundness
  does not depend on polarity; only the search does.

## Fix (V77)

* **Literal-level pigeons and holes:** pigeons are any clauses whose
  literals all lie in holes, and holes are sets of *literals*. The
  standalone verifier already compares hole literals with signs (V64).
* **Polarity-aware supports:** orient each auxiliary by the sign under which
  it is defined, that is, the polarity in which it occurs as the only
  literal of its sign in its defining clauses. Then run V68's support
  matching on the oriented literals.

Acceptance for V77: both renamings recover V68's 56 of 59.
