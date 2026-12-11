# X48: generator-free construct by hole-shape equality (one proof per instance)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X48 (growing-family bound, after X41 / X43).

## Method (`experiments/claude_x48_shape_construct.py`)

No generator, regeneration or family list is used.

1. **Structure.** W84's pigeon family gives m pigeons, and the components of the remaining clauses give n holes; k = (m − 1)/n.
2. **Shape.** For each hole:
   * local = its component's clauses in source order;
   * lits = its pigeon literals in order of first occurrence in local.
   * All holes must have equal `canon_signed(lits, local)` (verifier v4).
3. **One proof.** V89 CDCL on hole 0's local clauses plus the verifier's sequential at-least-(k + 1) counter, numbered exactly as the verifier numbers it (above hole 0's top variable). Its RUP trace is hole 0's proof.
4. **Refs.** Every other hole is `{lits, c = k, local, ref: 0, signed: true}`, giving oracle-cert-4, checked by `verify_certificate_v4.py`.

**Bound.** If all holes share one signed canonical form, the certificate has exactly **one** hole proof for every n. v4 accepts it iff that proof refutes hole 0's problem (v4's bijection argument; capacities n·k < m).
* The certificate size is that one hole proof plus the references.
* Its length depends only on the hole problem (m, k and the encoding), not on the generator or on n except through m.

## Measured (`python3 -m experiments.claude_x48_shape_construct`)

* **Cases:** V62 Sinz / totalizer and V72 order / adder / bubble / commander weak PHP, at k = 2–4 and n = 16, 64, plus n = 256 at k = 2, plus V88 sign renamings at k = 3, n = 64. That is 48 cases.

**48 / 48 verified.** Shape equality held in every case, including all six renamed sources. Nothing was declined or rejected.

| family | k = 2: n = 16 / 64 / 256 lines | k = 3: n = 16 / 64 | k = 4: n = 16 / 64 | k = 4, n = 64: build / verify CPU |
|---|---|---|---|---|
| Sinz | 179 / 1,055 / 3,083 | 1,185 / 4,863 | 2,143 / 11,416 | 13.5 / 23.7 s |
| totalizer | 282 / 967 / 4,685 | 995 / 3,849 | 2,116 / 8,831 | 10.2 / 10.3 s |
| order | 175 / 655 / 2,700 | 745 / 3,947 | 2,212 / 10,304 | 13.5 / 24.7 s |
| adder | 309 / 1,555 / 6,509 | 947 / 4,795 | 2,691 / 16,541 | 25.3 / 41.8 s |
| bubble | 178 / 1,076 / 2,999 | 1,013 / 5,745 | 2,098 / 20,198 | 60.1 / 141.6 s |
| commander | 190 / 978 / 4,722 | 1,128 / 4,025 | 2,716 / 11,020 | 10.9 / 13.6 s |

* **Growth.** From n = 64 to 256 at k = 2 (m 129 → 513), lines grow 2.8–4.8×, which is about linear in m. One CDCL refutation of one hole replaces n hole proofs.
* **Up to 2.7 M clauses.** At n = 256 (up to 2.7 M clauses for the adder), the whole certificate is one proof of 2,700–6,509 lines.
  * Build takes 8–23 s and verify 11–40 s.
  * Most of that is reading and normalizing the source, not the proof.
* **Explicit constructions are 5–8× shorter where they exist.** Examples: X43's order 4_64 at 1,286 lines (here 10,304), and Sinz 4_64 at 1,282 (here 11,416). Adder 4_64 is the exception: 12,821 (W112) against 16,541 here, similar in length.
  * The generator-free proof needs no family knowledge.
  * Its cost is a CDCL-found refutation of length O(m) per instance, instead of a hand-made one.
* **Under the 10 s clock.** Build plus verify fits 10 s for every family at n = 16 (all k) and k = 2, n = 64.
  * At k = 3, n = 64 only three of six fit: commander 5.7 s, totalizer 8.3 s, order 9.7 s. Sinz takes 11.3 s, adder 14.2 s and bubble 19.7 s.
  * k = 4, n = 64 and every n = 256 case does not fit.

## Consequence

* **Hole-shape equality is a generator-free, sign-invariant recognizer:** 48 / 48, including renamings.
* Combined with v4's signed refs, it certifies any weak PHP whose holes are copies of one encoding, with one CDCL proof.
* It complements X47's construct, which is shorter but family-bound.
* In a policy it could replace regeneration as the fallback for unknown at-most-k encodings.

## Files

* Code: `experiments/claude_x48_shape_construct.py`
* Result: `experiments/results/x48-shape-construct/run.json`
