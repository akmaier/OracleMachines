# X81: polarity-aware labelling with backtracking restores every shape class

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X81 (growing-family bound, after X77).

## Method (`experiments/claude_x81_polarity_canon.py`; v4, X66 and X77 unchanged)

Before X66's construct, each hole is put into a canonical order. This replaces X77's ordering.

* **Graph.** Every clause is a node, and every variable gets two literal nodes (v, ¬v) joined by a complement link.
  * Colours start as follows:
    * a pigeon variable's occupying literal (the hole's lit) is `occ`, and its complement is `nocc`;
    * both literals of an auxiliary variable are `aux`;
    * clauses are coloured by length.
  * A sign flip swaps one variable's two literal nodes. The start colouring is therefore invariant under renaming, sign flips and clause shuffles.
  * The todo's suggestion, signs relative to the pigeon literals, appears here as the `occ` / `nocc` start colours. Pairwise sign agreement within a clause is not invariant under flipping one variable, so it is not used.
* **Refinement.** Each round recomputes the colours, then re-ranks them by sorted signature, so colour ids are comparable across holes and branches:
  * clause = (old colour, sorted colours of its literal nodes);
  * literal = (old colour, sorted colours of its clauses, its complement's colour).
* **Search: individualize-and-refine with backtracking at every level.**
  * **Target cell.** The smallest non-singleton literal cell is the target, and every member is tried.
  * **Trace pruning.** Children whose refined colour trace is not the least are dropped.
  * **Leaves.** A discrete leaf is emitted as X77 emits (clauses by colour, literals by colour, pigeon lits by first occurrence). The least `canon_signed` form over all leaves wins.
  * **Pruning and cut-offs.** Three were added during development:
    1. **Leaf budget:** 256 leaves per hole.
    2. **Automorphism pruning (v2).** A leaf whose form equals the best one gives a candidate map. It is kept only if it is checked to preserve complements and map the clause set onto itself. A child is skipped when it lies in the orbit of an explored child under the found automorphisms that fix the current path; it is skipped before it is refined.
    3. **Early exit (v3).** A leaf equal to an earlier hole's canonical form proves the two holes isomorphic, so it is this hole's least form. The search stops there.
* **Development check** on bubble/adder n = 16 (10 transforms):

  | version | CPU per transform | leaves per hole | holes over budget |
  |---|---|---|---|
  | search only | 34–37 s | — | 80 |
  | + automorphisms | (profile: 91 s for one transform) | ≤ 28 | 0 |
  | + lazy refine and early exit (final) | 6.3–6.8 s | ≤ 28 | 0 |

  Every version gave 2 classes.
* **Command:** `python3 -m experiments.claude_x81_polarity_canon W94DIR` (X75's 11 bases × 10 transforms, same seeds 75075 + i).
* **Base:** `8d47cf7c`.
* **Cost:** about 45 min, single process, load about 24 with X86 running alongside.

## Result: 110 / 110 verified, 0 rejected, class counts equal to the base on 110 / 110 (X77: 40)

| base | base classes | X77 | **X81** | lines X81 / X77 (median) | build CPU X81 / X77 (median) | max leaves per hole |
|---|---|---|---|---|---|---|
| sinz/order n = 16 / 32 | 2 | 3 / 3 | **2 / 2** | 693 / 582; 1,845 / 1,414 | 1.0 / 0.4; 6.3 / 2.2 s | 1 |
| totalizer/commander n = 16 / 32 | 2 | 2 / 2 | **2 / 2** | 356 / 391; 854 / 887 | 5.6 / 1.3; 50 / 9.5 s | 49 / 97 |
| bubble/adder n = 16 / 32 | 2 | 9 / 17 | **2 / 2** | 585 / 2,705; 1,381 / 10,811 | 6.7 / 2.7; 68 / 22 s | 28 / 59 |
| one order among Sinz n = 16 / 32 | 2 | 2 / 2 | **2 / 2** | 679 / 444; 1,780 / 964 | 1.0 / 0.3; 5.8 / 1.5 s | 1 |
| w76_mixed 16 / 32 / 64 | 7 | 10–11 / 15–16 / 25 | **7 / 7 / 7** | 112 / 176; 245 / 548; 534 / 1,948 | 0.5 / 0.2; 4.2 / 1.8; 39 / 15 s | 17 / 34 / 256 |

* **Exact invariance on every transform.** The 70 transforms that X77 left split are all restored:
  * sinz/order goes from 3 to 2: polarity separates a Sinz chain's two directions, so one leaf suffices;
  * bubble/adder goes from n/2 + 1 to 2;
  * w76_mixed goes from 10–25 to 7.
* **Lines.** The median ratio to X77 is 0.90.
  * Where X77 split classes, lines fall by 4–8× (bubble/adder, w76_mixed).
  * Where X77 was already exact, lines rise by up to 1.8× (one order among Sinz, and sinz/order also rises). The canonical order changes X66's counter choice and trimming outcome, not the class count; X81 does not optimize the order for lines.
* **Cost.** Build CPU is 2–5× X77's: median 5.8 s, max 72 s (bubble/adder n = 32). Refinement dominates: 83 of 91 s in the bubble/adder n = 16 profile before the early exit. The run shared the machine with X86 (load about 24), so absolute CPU is inflated for both measurements alike, and X77 was also measured under load.
* **Budget.** w76_mixed_64 hit the 256-leaf budget on 9 holes (one per affected transform). The classes still came out exact on all 10, but they are not guaranteed by the search when the budget is hit.

## Consequence

* **Shape classes are now a property of the encoding,** not of variable names, signs or clause order, for all 11 of X75's bases. The growing-family bound under renamings (2 or 7 classes, linear lines) is restored. Soundness was never at risk, since v4 checks each claim.
* **The open cost is refinement speed:**
  * 50–70 s per transform at n = 32 for tree and network encodings is far outside the one clock;
  * an incremental refinement (only re-ranking cells touched by the individualized node) or caching the root refinement per hole shape would be the next step before this enters a policy.
* **Polarity was the missing invariant for chains;** backtracking with automorphism pruning was the missing piece for networks and mixed holes.

## Files

* Code: `experiments/claude_x81_polarity_canon.py`
* Result: `experiments/results/x81-polarity-canon/run.json` (sha256 `00ef0f63…2948`); the tmp directory holds only the last checked transform and is not committed.
