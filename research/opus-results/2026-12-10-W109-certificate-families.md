# W109: certificate families — consolidated table

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W109.

This table collects every certificate family built in W63–W107.

* **Instances:** weak PHP(kn + 1, n). One hole carries the proof, and the
  other holes reference it.
* **Checker:** the standalone verifier, `verifier/verify_certificate.py`,
  unchanged.
* **Counter:** the verifier's at-least-(k + 1) counter, either `seq`
  (sequential) or `tree`.

## By encoding

| encoding (k) | counter | construction | proof lines (one hole) | largest verified | verify CPU there | solver calls | doc |
|---|---|---|---|---|---|---|---|
| commander (k = 2–4) | seq | explicit N-lemmas + resolution trees | (k+2)·2^(k+2)-ish per group: ≈ 34 / 74 / 157 per literal | k = 4, n = 128 (80,454 lines) | 13.0 s | none | [W63](2026-12-10-W63-commander-explicit.md) |
| commander (k = 2–4) | seq | **decision lists** (read off greedy deletion) | 1 + Σ_d Σ_j C(d−1, j−1) per group and level: ≈ 3 / 6.4 / 13.3 per literal | k = 4, n = 128 (6,817 lines) | 10.5 s | none | [W70](2026-12-10-W70-commander-small.md) |
| commander, group sizes 2 … k + 4 | seq | W70's decision lists | linear in n, constant per literal grows with g | 72 configurations, n ≤ 64 | ≤ 9 s | none | [W73](2026-12-10-W73-commander-groups.md) |
| any UP-exclusive at-most-one (binary, product, bimander, Sinz, order, totalizer, commander, bubble, bimander3 / 4, product2) | seq | **theorem**: A(p), B(p) | **2m + 1** | n = 128 | ≤ 1 s | none | [W66](2026-12-10-W66-up-exclusive-amo.md), [W68](2026-12-10-W68-up-amo-heldout.md) |
| mixed encodings per hole (7 cycled) | seq | W66 per encoding class | 7 × (2m + 1) | n = 128 | — | none | [W76](2026-12-10-W76-mixed-holes.md) |
| any UP-k-exclusive at-most-k (subset, Sinz, totalizer, bubble, commander, order) | seq | W69: A(p, l, U), E(p, T) | O(m^k), ≈ 2·C(m, k) | k = 3, n = 32 | — | none | [W69](../../experiments/claude_w69_up_k_exclusive.py) (run pending) |
| same six encodings | seq | **W78: top lines + tail, no counter lemmas** | C(m−1, k) + … = O(m^k / k!) | k = 2, n = 64; k = 3, n = 16 | ≤ 10 s, except subset (488 s) | none | [W78](2026-12-10-W78-short-up-k.md) |
| sorting / selection networks (k = 2, 3) | seq | W78 | as W78 | k = 3, n = 16 | 7.8 s | none | [W96](2026-12-10-W96-network-w78.md) |
| binary through XOR (k = 1, not UP-exclusive) | seq | pairwise lemmas, then W66 | 2·C(m, 2) + 2m + 1 = **O(m²)** | n = 128 | 7.3 s | none | [W82](2026-12-10-W82-xor-layer-proof.md) |
| adder (k = 1, not UP-exclusive) | seq | T(N) by gadget CDCL, U(a, N) RUP, then W66 | ≈ m log m | n = 128 | 3.8 s | O(log m)-size gadgets | [W86](2026-12-10-W86-adder-proof.md) |
| adder (k = 1) | seq | **explicit gate-level T lemmas** | ≈ m log m (3,595 at n = 256) | **n = 256** (1.36 M clauses) | 18.9 s | none | [W87](2026-12-10-W87-adder-explicit.md) |
| adder (k = 1–3) | **tree** (aligned with the adder tree) | node lemmas L(N, v, u) by gadget CDCL | linear: ≈ 10 / 19 / 34 per literal | k = 3, n = 64 | 2.7 s | gadgets | [W89](2026-12-10-W89-adder-tree-counter.md) |
| adder (k = 1–3) | tree | **UP-guided resolution trees** (W92 emitter) | ≈ m log m; 1.6–2.8 × W89 | k = 3, n = 128 (40,962) | 13.8 s | none | [W92](2026-12-10-W92-adder-up-tree.md) |
| totalizer (k = 2, 3) | **tree** | M(N, v) = (¬R_N[v] ∨ r_N[v]), each directly RUP | ≈ (k + 1) per literal; 2.5× shorter than W43 | n = 128 | 2.6 s | none | [W90](2026-12-10-W90-totalizer-tree-counter.md), [W93](2026-12-10-W93-totalizer-up-tree.md) |

## Principles found along the way

* **Align the counter with the encoding** (W97).
  * Prefix chains (Sinz, order, commander) align with the sequential
    counter.
  * Balanced trees (totalizer, adder) align with the tree counter.
  * Networks align with neither and fall back to W78's O(m^k).
  * Misalignment fails locally: W91 lost 31–52 % of node lemmas and the
    verifier rejected every certificate.
* **UP-exclusivity is the dividing line for at-most-one** (W66 / W68).
  Encodings without it still have polynomial certificates through
  encoding-specific lemmas (W82, W86 / W87).
* **Emitters cannot certify false claims.** W95's UP-guided emitter raised
  on all 12 false capacity claims.
* **Signed renamings:** a certificate on an oriented copy, un-flipped, is a
  certificate of the original (W98). Hole-local proof lines need care,
  because counter ids overlap other holes' variables, and so do references.

## Status on the instances

| question | result | doc |
|---|---|---|
| CDCL (V89) at 10 s | decides **none** of the new families at any tested size (W66, W68, W76, W79, W81) | W81 |
| W34's frozen route | decides 243 / 339 new-family inputs; renamings of order / adder fail in orientation | W81 |
| cold union, originals (W94) | route 57 / 64; **explicit certificates 64 / 64** on the same bytes | W94 |
| cold union, signed renamings | 11 (W94) → 57 (W98 un-flip) → 60 (W99 pigeon-first first) → **64** with generator-assisted explicit certificates | W98, W99 |
| older cold panels | W6 3,414 → **3,450** / 3,500; W24 288 → **336** / 380 (un-flip and capacity-first routes) | W100, W101, W103 |

## Open

* **W69's large-k run** is still pending, and so is W72's networks run at
  k = 3, n = 32.
* **Solver-free adder certificates for k = 2, 3** exist (W92) but are about
  m log m. A linear explicit derivation, like W87 for k = 1, is not written.
* **A verifier counter aligned with networks** would need a new verifier
  file.
