# W97: which verifier counter aligns with which encoding

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W97.

**No new run.** The row asked whether the verifier's tree counter also
works for the commander. Its premise can be settled from the encoding's
structure and from today's results.

## The structural point

The verifier offers two counters over a hole's literals.

* **Sequential:** t[p][l] means "at least l + 1 among the **prefix**
  x_0 … x_p".
* **Tree:** a totalizer with registers R_N[v] for **balanced ranges**.

Lemmas stay local, at a constant or log size per node or position, when
the counter's units match the encoding's own units:

| encoding | encoding's internal units | aligned counter | evidence |
|---|---|---|---|
| Sinz, order (ladder), commander | prefix registers along a chain (Sinz s_i, commander R_h per group prefix) | **sequential** | W42; W63 / W70 / W73 (commander, linear in m, all group sizes) |
| totalizer, adder | balanced binary trees (xs[:len//2], xs[len//2:]) | **tree** | W89 / W92 (adder k = 1–3), W90 / W93 (totalizer, every lemma directly RUP) |
| binary, product, bimander, generic UP-exclusive | no counting structure; UP-exclusivity | either (W66 / W78 use sequential) | W66, W68, W78 |
| sorting / selection networks | merge stages sharing wires | **neither** | W72 (generic W69 proof only); W90 notes |

**Mismatch is not repairable locally.** W91 listed the adder's literals out
of tree order and lost 31–52 % of node lemmas, and the verifier rejected
every resulting certificate.

**For the commander under the tree counter,** the counter's nodes are
balanced ranges [lo, hi), while the commander's registers R_h count the
prefix of groups 0 … h.

* Only nodes with lo = 0 whose hi falls on a group boundary match a
  register: the left spine of the tree, with O(log m) nodes.
* Every other node covers a middle range of groups. No commander variable
  counts such a range, so a node lemma would have to be a disjunction over
  prefix differences, R_h[a] ∧ ¬R_{h'}[b]. That is the leaf-set blow-up
  of W88 in another form.

**Expected outcome:** node lemmas fail off the left spine, as in W91. Not
run.

## Consequence for emitters

* **Choose the counter by the encoding's shape:**
  * prefix chains use the sequential counter;
  * balanced trees use the tree counter;
  * networks use the generic UP-k-exclusive proof (W78), at O(m^k).
* **List the hole literals in the encoding's own order:** chain order or
  tree leaf order.
* A counter that would align with sorting networks (e.g. a merge-based
  counter) does not exist in the verifier. Adding one would need a new
  verifier file, as W75 did for renamed references.
