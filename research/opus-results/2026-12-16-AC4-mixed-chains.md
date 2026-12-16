# AC4: A fixed rule, frozen before any interface permutation was drawn, recognizes mixed table / ripple-adder increment chains under signed renaming. It decides 260 / 260 eligible untouched sources correctly (304 / 304 with the development sizes), with checked models or RUP proofs, the reachable-set invariant and the planted interface map recovered. Its only declines are s = 2 chains ending in an adder layer (60 positives). Rotated boundaries are decided validly (20 / 20 agree with CDCL); every missing-transition control declines (44 / 44)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC4.

## Chains and the composition invariant

**Interface:** both encodings use AA5 / Y11's common interface: x_j bit b = js + b + 1, c_j = (t + 1)s + j, with x_0 = 0 fixed by s units. Layer j relates (x_{j−1}, c_j) to x_j by one of:

| layer | encoding |
|---|---|
| T (Y11's explicit table) | for every v ∈ {0, 1}^s, e ∈ {0, 1} and bit b: the clause ¬[x_{j−1} = v] ∨ (c_j ≠ e) ∨ (x_j bit b = bit b of v + 1 + e) |
| A (AA5's ripple adder) | out_0 = ¬(a_0 ⊕ c), carry_1 = a_0 ∨ c, out_b = a_b ⊕ k_b, k_{b+1} = a_b ∧ k_b, with fresh carry variables per adder layer |

End clauses ¬[x_t = r] for r ∈ R.

**Invariant.** Let f(v, e) = v + 1 + e mod 2^s.

* **(i) Each layer, in either encoding, defines exactly the graph of f.**
  * *T:* for fixed (v, e), the s clauses with that (v, e) are exactly the unit-conditional statements x_j = f(v, e). Clauses for other (v′, e′) are satisfied by x_{j−1} ≠ v′ or c_j ≠ e′.
  * *A:* bit 0 computes a_0 + c + 1 = (a_0 ⊕ c ⊕ 1) with carry majority(a_0, c, 1) = a_0 ∨ c. Every later bit adds its carry, k_{b+1} = a_b ∧ k_b, a half-adder. The carries are fully determined, so the layer's projection onto (x_{j−1}, c_j, x_j) is exactly the graph of f.
* **(ii) The chain's projection onto (x_0, …, x_t, c) is the composition of the layer graphs.** Layers share only the x_j variables, and internal variables (carries) are local to their layer.
* **Conclusion:** by induction, the set of satisfiable values of x_j is S_j = f(S_{j−1} × {0, 1}) with S_0 = {0}. So S_j = {j, …, 2j} mod 2^s, whatever the pattern of T and A layers. The formula is SAT iff S_t ⊄ R.

The rule does not assume this invariant; it is checked against it. For canonical numbering the rule's S_j equals {j … 2j} exactly; for signed renaming the bit order and polarity are the rule's own, so sizes are compared. 304 / 304 match.

## The rule (`experiments/claude_ac4_mixed_chain.py`, frozen at `3ecf7758`, sha256 9e5cb129ab0b6d96…)

The rule uses only clause incidence and unit propagation, never variable numbers, signs or clause order.

1. **Start:** the unit variables are B_0 and fix S_0; s = |B_0|.
2. **Layer:** C_j is the unconsumed clauses meeting B_{j−1} and a variable outside it, and Y is their other variables. Closure adds the unconsumed clauses inside Y of width < s (an adder's carry links). If step 3 then finds no unique control, it retries once with every unconsumed clause inside Y.
3. **Control:** c_j is the unique variable of Y used only inside the layer such that pinning B_{j−1} to any of its 2^s values, and c_j to either value, determines all of Y by propagation.
4. **Interface:** B_j is the variables of Y used outside the layer; there must be exactly s of them.
5. **Reachable sets:** S_j = the propagated B_j over S_{j−1} × {0, 1}. Any undetermined or conflicting probe declines.
6. **End:** the remaining clauses must all be width-s end clauses over B_t.

**Certificates**, in the input's literals:

* **SAT:** a path back from a free w ∈ S_t \ R, with every variable set by propagation; checked on every clause.
* **UNSAT:** for every layer j and every w ∉ S_j, a prefix tree of RUP lemmas ¬[x_j = w] ∨ ¬[x_{j−1} prefix p].
  * Each leaf v ∈ S_{j−1} is refuted by one propagation through the layer, since f(v, 0) and f(v, 1) both differ from w.
  * Leaves v ∉ S_{j−1} are covered by the previous layer's lemma.
  * A last prefix tree over x_t closes every value with an end clause or a lemma, down to the empty clause.
  * Checked by verify_certificate.check_rup on the presented clauses.

## Evaluation (`experiments/claude_ac4_mixed_eval.py`; interface permutations drawn after the freeze)

**Sources:**
* **Sizes:** development s = 2, 3 at t = 4. Untouched: s = 2 / 3 / 4 at t = 8 / 16 / 32, and s = 5 at t = 8 / 16.
* **Patterns:** TATA…, ATAT…, T-block then A-block, all-T, all-A, and two seeded random patterns.
* **End sets R** as in X150: UNSAT = S_t plus seeded extras; SAT = that minus one reachable value.
* **Presentations:** canonical, and signed (AB3.signed_perm: signed variable permutation plus clause shuffle, seed `ac4:perm:…`).

**Controls** (each untouched (s, t), alternating pattern, both presentations):
* **rotated:** layer t/2 + 1 reads x_{t/2}'s bits rotated by one. Each layer is still a correct increment, but of a rotated input.
* **missing:** one seeded clause of layer t/2 + 1 removed.

**Results files:** `run.jsonl` `715a0238…`, `run.json` `e899bae7…`.

| set | n | decided (UNSAT / SAT) | wrong verdict | certificates checked | invariant | interface map = planted | declined |
|---|---|---|---|---|---|---|---|
| development | 56 | 22 / 22 | 0 | 44 / 44 | 44 / 44 | 44 / 44 | 12 |
| **untouched** | 308 | **130 / 130** | **0** | 260 / 260 | 260 / 260 | 260 / 260 | 48 |

* **Declines:** all 60 are s = 2 chains whose last layer is an adder: 'A'-final patterns at s = 2, 60 / 60, and no other decline. There the adder's carry link (¬c ∨ k_1) has width 2 = s. The first closure omits it, so the control is not found. The retry also swallows the width-2 end clauses, and its probes conflict. This was known and documented before the freeze. Every s = 2 chain ending in a table layer is decided (52 / 52).
* **Signed bijection / interface map:** for every decided source, the recovered (B_j, c_j) per layer equals, as sets, the planted permutation's image of the canonical (x_j, c_j), and t is recovered exactly (304 / 304). Within B_j the bit order is the rule's own (ascending input ID), and the certificates do not need the arithmetic order.

**Controls:**

| control | decided and checked | declined | agrees with CDCL (s·t ≤ 64) |
|---|---|---|---|
| rotated (44) | 32 (UNSAT 10, SAT 22, of which 6 UNSAT-tagged became SAT) | 12 (all s = 2, adder-final pattern) | 20 / 20 |
| missing (44) | 0 | **44** (all at the damaged layer: "control at layer t/2 + 1") | — |

* **Rotated boundaries** are either declined (s = 2 only) or decided with a valid original witness or proof. The rotation changes the reachable set, which turns 6 UNSAT-tagged sources SAT; each of those came with a checked model.
* **A missing transition** leaves one probe undetermined in the damaged layer, so the control test fails there and the rule declines.

**Cost:** recognition ≤ 0.22 s, construction ≤ 0.04 s, RUP check ≤ 1.03 s (s = 5, t = 16; 13,911 lemma lines). The proof has at most t · 2^s · (2^{s+1} − 1) lines.

## Reading

* **Mixed encodings do not obstruct a fixed rule.** Recognition by propagation through each layer depends only on each layer being an increment *function* of (boundary, control). Both certificates are checked on the presented bytes, so acceptance is sound by construction, rotated or not.
* **The rule is still a family rule.** Its closure step uses a width bound tuned to these two encodings, which causes the s = 2 adder-final declines. Its proof size grows as 4^s per layer.
* **For AC14** (ablating interface matching against the reachability rule), this is the candidate. Its decisions on the 304 sources are recognition-based: no search is run.

## Files

* Rule (frozen): `experiments/claude_ac4_mixed_chain.py`
* Evaluation: `experiments/claude_ac4_mixed_eval.py`
* Results: `experiments/results/ac4-mixed-chain/run.jsonl`, `run.json`
