# P30-24 — Does the grouping construction realize all its advertised tables?

Task (todo.md P30-24): audit Sections 3–4 of the [evening proof](2026-12-30-evening-review.md) against the actual signed records, at all fixed caps. Check the end offsets, flip supply, rounding, last joins and the counterexample. Verify the construction independently of the replay code.

**Answer: the construction is sound, and its finite certificate at n = 2^180 checks out independently.** Two caveats:
- The asymptotic parameter recipe of Section 4 is degenerate at n = 2^180, giving d = 0. The finite certificate rests on searched parameters, which hold.
- The counterexample family f = ⌊cn log ℓ/(mℓ)⌋ is verified only on its excluded side at n ≤ 2^2048. Its c = 6 constructive side is an asymptotic claim that no finite size here confirms.

## 1. Section 3: the tables

**The base branches.** For each of N distinct suffix nonselectors z, take the full variant flipping only z. Join it with a pair of units, on z and on one tied position, then add a − 1 tied units and s isolated units singly. The variant is satisfied by z's own unit. The exposure is all of X plus the units added, so the offsets run 1 … a + s.

**Flip supply.** The single-flip variants exist for every nonselector in the suffix S_i, and N ≤ u_1 − r ≤ u_i − r. The module checks N ≤ u_1 − r for every parameter set it accepts.

**Levels.** When group j joins at level h, the node exposes X and all jha tied positions and hides the isolates, giving offset jha. Each of the w_j(h) returns re-exposes one isolate. This needs w_j(h) ≤ jhs isolates, which holds. Each return adds b_0 ≤ A core units in at most D − 1 blocks of at most m units each, so every block is fully forced.

**End offsets.** The module checks, for B = 2 … 7, d = 1 … 4, s = 1 … 6 and a = s + 1 … s + 14:
- the intervals [jha, jha + w_j(h)] start above a + s;
- they are disjoint and increase in the order (h, j);
- the last one at each level ends below (B + 1)ha ≤ 2Bha, below the next level's start.

**Why groups at one offset share a table.**
- **Equal weights.** Groups that reach the same offset have equal weights. By induction they carry the same number of returns, each with b_0 core units.
- **No residual clauses.** Every internal nonunit is a variant satisfied by its own z. C stays exterior.

So each table is a pattern of forced and free positions, and patterns with equal counts match under one signed bijection, conflicts included.

**Last joins.** After the final return, three steps finish the tree. Each step raises the offset by one, above every earlier offset.
1. Each remaining piece of at most m − 1 core units joins with its own new tied unit.
2. Each remaining fresh unit joins singly.
3. C and the remaining core clauses are attached at unchanged exposure, each satisfied by its units, and the last join has empty exposure.

**Leaves.** Every nonunit leaf has width in (m, n]: chain and ordinary clauses have width m + 1 … n − 1, full records width n, and C width f + 1, given m < f + 1 ≤ n. Each therefore has the single-clause class at its arity.

**No tied position is hidden while C is outside.** Only isolates are hidden and returned. Section 4's counterexample relies on this.

## 2. Section 4: rounding and sizes

**Closed form for W.** For a > s, ⌊(a − 1)/s⌋ ≥ 1, so c ≥ 1 and the formula's term c(c + 1)/2 − 1 is at least 0. Summing over h = B^i gives the term z′(N − 1)/(B − 1) exactly. The module matches the explicit double sum on all 2,016 parameter sets above.

**Obstruction at n = 2^180** (L = 1, D = 2, r = 2, p = ⌊q_0/8⌋). I minimized the Section 2 bound M over j with my own code, for q = f + p. The largest f with min_j M ≤ n − m − 1 is

72,648,057,101,041,998,613,273,182,480,442,343,268,582,199,037,474.

That equals the archived value exactly.

**Construction at n = 2^180, archived f = 628,770,771,287,116,840,261,202,777,465,662,606,401,014,289,097,168.**

| Parameters | Source | Result |
|---|---|---|
| The archived ones: B = 20,811,123,654,838,304, d = 2, a = 1,270,308,893,820,448,469, s = 1,116 | `bands.json` | Pass all sufficient conditions, re-checked by this module's own code |
| B = 2^53, d = 2, a = 7,629,101,276,437,092,879, s = 5,958, b_0 = 1,332 | This module's independent search | Also pass |
| The Section 4 recipe: R = ⌈f/p⌉, B = R⌈log R⌉, … | Section 4 | Degenerate (d = 0) |

The sufficient conditions are b_0 ∈ [1, A], the remainder condition, Na ≤ f, Ns ≤ p, N ≤ u_1 − r, a > s ≥ 1, and m < f + 1 ≤ n.

The recipe is degenerate at this size because f/(B²ℓ^{k+2}) < B. Section 4 states the recipe only for large n, so this is not an error, but the finite certificate does not come from it.

## 3. The counterexample family

Take f = ⌊cn log₂ℓ/(mℓ)⌋ and p = ⌊q_0/8⌋.

| n | c = 1: locally excluded | c = 1: strictly excluded | c = 6: locally excluded | c = 6: strictly excluded | c = 6: construction found |
|---|---|---|---|---|---|
| 2^180 | yes | yes | no | no | no |
| 2^512 | yes | yes | no | no | no |
| 2^2048 | yes | yes | no | yes | no |

**c = 1 behaves as stated at all three sizes:** every rank gives two under both rules.

**c = 6 is not confirmed constructively.** The claims are asymptotic: Z/n → c/3 needs log ρ ∼ 3 log ℓ and vanishing lower-order terms. At these sizes the local bound no longer excludes c = 6, but my search finds no construction. That search is coarse: B a power of two, d ≤ 9, s = ⌊p/N⌋, a scanned geometrically. So this is neither a refutation nor a confirmation.

**The disproof of the P30-16 linear estimate** needs only weight Ω(n) at the first crossing, with every node above weight m at arity above n. The finite certificate at n = 2^180 supplies that: the constructed tree climbs all the way with tied positions exposed.

## Limits

- **Integers and formulas only.** The construction's tables are argued in the text, as in §1. The module checks integers and formulas, not trees.
- **The search is not exhaustive.** Failing to find a construction is not a lower bound.
- **Scope.** Nothing was solved or timed, and no archived record was read beyond the parameter values in `bands.json`.

## Reproduce

```sh
python3 -B -m experiments.claude_p30_24_construction   # about 3 min, exits 0 when every check is as stated
```

- **Module:** [`experiments/claude_p30_24_construction.py`](../../experiments/claude_p30_24_construction.py) (`df28ed7c…`), base `49417db4b`. It imports `B` and `scaling` unchanged from `experiments/claude_p30_09_paths.py` (`0e689d69…`).
- **Output:** [`experiments/results/p30-24-construction/construction.json`](../../experiments/results/p30-24-construction/construction.json) (`9c78db65…`). Two runs were byte-identical.
