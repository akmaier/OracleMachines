# X191: two exact memoizations cut v7j's tree-stage CPU by a third on the wphp family (98.2 → 66.6 s over 100 sources) with byte-identical certificates (197 / 197) and no verdict change; wphp_sinz_5_64 drops from 9.59 to 7.86 s, wphp_adder_3_64 from 9.98 to 7.89 s

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X191.

## Where the 3 s go (02582, wphp_sinz_5_64; base `95c0d345`)

v7j's "tree" route CPU is counted from before X124's mixed-class check, so it includes:

| step | CPU |
|---|---|
| `xor_triples` | 0.29 s |
| X124 check: `X60.holes_of` | 0.47 s |
| X124 check: `inv_key` on all 64 holes (to learn that there is **one** class) | **1.59 s** |
| inside `tree()`: `holes_of` **again** | 0.47 s |
| `artificial_split` | 0.15 s |
| W116.construct (declines: "no home") | 0.59 s |

The decline itself is cheap. The cost is an invariant computed 64 times on identical holes, and a recomputed hole extraction. No cheap pre-check that predicts the decline is needed.

## Change (`experiments/claude_x191_tree_decline.py`)

**v7jf** = v7j (X125's worker, unchanged) with two exact memoizations installed at worker start:

* **`inv_key`:** memoized on an exact relabeling of the hole (variables renumbered by first occurrence in (lits, local), signs kept). Two holes with the same relabeling are isomorphic by that renaming, pigeon literals onto pigeon literals. inv_key is an isomorphism invariant, so its value is equal, and on 64 identical holes it runs once.
* **`X60.holes_of`:** memoized per CNF object (v7j calls it on the same list in the X124 check, `shape()` and `tree()`).

Both return exactly what the originals return, so every route makes the same decisions. The certificates are required to be byte-identical (checked).

**Inputs** (228):

* W6's whole wphp_* family (204 sources);
* 24 fresh sources: V62.wphp for sinz / totalizer, V72.wphp for bubble / commander / order / adder; n = 64 and 96, k drawn from 2–5 (seed `x191:fresh`), UNSAT and SAT, X75-transformed.

**Protocol:** paired v7jf vs v7j, 10 s CPU, arms alternating, 3 jobs. The tree-stage route CPU is taken from the workers' events. Every certificate is re-verified (AA18.replay) and its content hashed.

**Results files:** `run.jsonl` (`55ffc42e…`), `run.json` (`2762fd7e…`).

## Result

| | v7jf | v7j |
|---|---|---|
| certified (228) | 197 | 197 |
| verdict changes | 0 | 0 |
| wrong / replay failures | 0 / 0 | 0 / 0 |
| artifacts byte-identical (certificate JSON + proof file) | **197 / 197** | |
| route changes | 0 | |
| tree-stage CPU, 100 sources with a tree attempt | **66.6 s** | 98.2 s |
| total CPU, 197 shared certifications | 285.0 s | 309.4 s |
| max CPU of a certified source | **8.60 s** | 9.98 s |

**Clock-edge sources (v7j > 8 s):**

| source | v7j total (tree) | v7jf total (tree) |
|---|---|---|
| **wphp_sinz_5_64** (02582, AB5) | 9.59 s (2.98) | **7.86 s** (1.19) |
| **wphp_adder_3_64** | 9.98 s (8.57) | **7.89 s** (6.44) |
| wphp_bubble_3_64 | 8.36 s (3.18) | 7.04 s (1.87) |
| wphp_subset_sat_5_4 (no tree attempt) | 8.61 s | 8.60 s |

The largest tree-stage savings (2.1–2.2 s) are at n = 64: wphp_order_4_64, wphp_bubble_4_64, wphp_adder_3_64, wphp_commander_4_64.

On three fresh sources the tree stage is unchanged or slightly slower (fresh_wphp_adder_2_64 7.15 → 7.46 s, fresh_wphp_totalizer_4_64 6.79 → 6.95 s, both uncertified). There the holes are not identical after X75's transform, so the memo only adds the relabeling cost.

**Uncertified by both arms (31):**

* 9 of the 12 fresh n = 64 and all 12 fresh n = 96 sources: the X75-transformed wphp formulas at these sizes are beyond v7j's clock with or without the change;
* 10 W6 sources: wphp_subset_4 (2), wphp_8, wphp_5, and six wphp_*_64 (bubble, bubble_sat, commander, order, adder, adder_sat).

## Reading

* **The cost AB5 found is computational waste, not the decline itself.** Removing it is exact: same routes, same certificates, byte for byte. It moves both of W6's wphp clock-edge sources (02582 at 9.59 s, wphp_adder_3_64 at 9.98 s) about 2 s from the clock.
* **Proposed for review:** install X191's two memoizations in every policy that uses v7j's worker (v7k6 and later call it in their shape / tree stages). Because they are exact, no verdict can change except by timing.
* **Remaining gap:** all fresh n = 96 wphp sources and 9 / 12 fresh n = 64 are uncertified by v7j and v7jf. That is a growing-family gap of the pigeon routes, not of the tree decline.

## Files

* Code: `experiments/claude_x191_tree_decline.py`
* Results: `experiments/results/x191-tree-decline/run.jsonl`, `run.json`
