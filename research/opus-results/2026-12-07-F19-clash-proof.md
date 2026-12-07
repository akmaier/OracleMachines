# F19 — Pairwise clash in the guarded family

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F15.

* **Base revision:** `16e7a000`.
* **Command (14 CPU s):** `python3 -m experiments.claude_f19_clash_all_r`
* **Code:** [`experiments/claude_f19_clash_all_r.py`](../../experiments/claude_f19_clash_all_r.py).
* **Output:** [`experiments/results/claude-f19-clash-all-r/run.json`](../../experiments/results/claude-f19-clash-all-r/run.json).

## Claim

The claim covers `essential_family(seed, r)`, with or without paired defects,
for every r ≥ 2, under any signed renaming. In every repaired group, every
retained +-type clashes with every retained −-type. Clashing means the two
demands contain complementary literals.

## Proof

Write t = 2r + 2 for the number of twin bits. Signs are taken relative to the
anchor, so a renaming changes nothing.

1. **Types before damage.** These come from `matching_copy` / `growing_copy`
   (r holes). Their twin parts are:
   * full positive (size t) and full negative (size t);
   * the positive "all but one" types (size t − 1);
   * r positive halves H_i (size t/2);
   * their r negative complements, the mates M_i = ¬(twins ∖ H_i) (size t/2).

   `growing_copy` reverses r connector ports into mixed types. These carry an
   anchor literal and its negation, so they miss both orientations and are
   excluded up front.
2. **Orientation.** Relative to the anchor, which is all twins positive, a
   +-type has only positive twin literals and a −-type only negative ones.
   Fresh bits (y_i, z_k) can only enlarge a demand, so they never remove a
   clash.
3. **Overlapping twin supports clash.** If a +-type and a −-type have twin
   supports S and T with S ∩ T ≠ ∅, they contain x and ¬x for any x in
   S ∩ T.
4. **Only half/mate pairs have disjoint twin supports.** Disjointness needs
   |S| + |T| ≤ t, so |S| = |T| = t/2. That forces S = H_i and T = ¬H_j's
   support twins ∖ H_j with H_i ∩ (twins ∖ H_j) = ∅, which means H_i ⊆ H_j.
   Halves of equal size are distinct cyclic windows, so H_i = H_j and the
   pair is a half port and its own mate. All the larger types have size
   ≥ t − 1 > t/2 when t ≥ 6, which holds for r ≥ 2, so they meet every
   half.
5. **Each half/mate pair clashes on its indispensable bit.**
   `essential_family` adds `(−a_i, y_i)` and `(−b_i, −y_i)` for
   `(a_i, b_i) = half_pair(i)`, the half port and its mate, for every
   i < r = holes.
6. **Added tables do not create new types.** Guard, coupled and cross tables
   copy demands of existing ports. Paired defects add z bits to a_i, and
   `graph_family` adds z bits to endpoints, both of which only enlarge
   demands by step 2.

∎ Pairwise clash holds. By F15 this gives SOE, and by F13 the cover-split
lemma follows. F16's split refutations are therefore sound on the whole
family without per-instance checks.

## Check

The panel covers r = 2…8 and four seeds (∅ SAT, cube UNSAT, prism-3 SAT,
prism-3 UNSAT). Each runs with and without paired defects, canonical and
signed 612383: 112 inputs, one repaired group each.

* **Pairwise clash:** 112/112 groups.
* **(+, −) pairs with disjoint twin supports:** exactly r in every group, as
  step 4 predicts (16 groups for each r = 2…8).

## Scope

* The proof is for this family. Families whose halves are not distinct
  windows, or where a half/mate pair has no indispensable bit, need their own
  argument. For those, the per-instance O(T²) clash check from F15 remains
  available.
* The step "the anchor is all twins positive" relies on the router's
  ordinary full anchor. This is the pinned premise of A2.
