# V20-07 — the merged Mycielski lift can emit its own RUP hints: M9's 907,796-line certificate gets its hints in 20.0 s instead of AN6's 8,976 s (450× faster), and the hinted check ACCEPTs in 11.0 s

Task (todo.md V20-07): can the merged Mycielski lift (U19-10) emit its own RUP hints by construction, since each line's antecedents are known, and skip AN6's hint search? Report the v13_hints verdict on M7–M9 and the generation CPU against AN6's.

## Construction (`experiments/claude_v20_07_constructive_hints.py`, frozen before the run in `54f858905`)

The certificate (definitions and proof clauses) is U19-10's, line for line. This is asserted on every run (`same_as_u19_10`). Each line gets the explicit unit-propagation chain that justifies it. Hint ids are looked up by clause among the source clauses, the definition clauses (in v13's `def_clauses` order) and earlier lines.

Notation: P, Y are the per-colour helper variables, Q, Z the merged ones, as in U19-10. g = ¬x(z, c) is the guard literal; K2 lists the colours other than c.

| Line | Propagation chain |
|---|---|
| ALO_Y(v) ∨ g | Y(v,j) false → ¬X(v,K2j) (or-def); ALO_X(v) → X(v,c); ¬P(v,j) (or-def); ¬X(sh v,K2j) (and-def); edge(z, sh v, c) → ¬X(sh v,c); ALO_X(sh v) conflicts |
| ¬X(v,K2a) ∨ ¬Y(v,b) ∨ g | AMO_X → ¬X(v,K2b); or-def → P(v,b); and-def → X(v,c); AMO_X(v,K2a,c) conflicts |
| ¬P(v,a) ∨ ¬Y(v,b) ∨ g | and-def → X(v,c), X(sh v,K2a); AMO_X → ¬X(v,K2b); or-def → P(v,b); and-def → X(sh v,K2b); AMO_X(sh v) conflicts |
| ¬Y(v,a) ∨ ¬Y(v,b) ∨ g | the two previous lines, then or-def(Y(v,a)) |
| edge lines (v ~ w, colour j) | the same pattern, using the Mycielski edges v ~ sh w and sh v ~ w |
| D over Z, guarded by c | ALO: ¬Q_c (or-def), ¬Y_c (and-def), then the guarded ALO_Y line. AMO / edge: AMO_X(z,c,c') → ¬X(z,c'); ¬Q_c' (and-def); or-def(Z) → Q_c; and-def → Y_c; then the guarded Y line |
| D unguarded | the m guarded lines, then ALO_X(z) |
| empty clause | K_2 with one colour: ALO, ALO, edge |

Smoke test before the freeze: M3–M6 produced the same certificate as U19-10, and every hinted check ACCEPTed.

## Results (sources as U19-10 / U19-11, checked in-process by `v13_hints.check_hinted`)

| | lines | hint entries | **generation (here)** | AN6 generation | hinted check (here) | hinted check (AN6 hints) | max RSS |
|---|---|---|---|---|---|---|---|
| M7 (6 colours) | 52,906 | 437,119 | **0.86 s** | 30.6 s | ACCEPT 0.51 s | 0.44 s | 93 MB |
| M8 (7 colours) | 227,026 | 2,040,499 | **4.43 s** | 454.8 s | ACCEPT 2.82 s | 2.23 s | 363 MB |
| M9 (8 colours) | 907,796 | 8,824,421 | **20.04 s** | 8,975.6 s | ACCEPT 10.96 s | 17.08 s | 1,466 MB |

All three certificates are identical to U19-10's (`same_as_u19_10: true`).

- **Scaling.** Generation grows 4.5–5.1× per level, about linearly in lines. AN6 grew 15× and 20× per level.
- **Hinted check.** Within 25 % of the check on AN6's hints at M7 and M8, and 36 % faster at M9. The difference comes from the hint lists, since the certificate is the same.
- **Load.** The host was at load 20–25; CPU times are process CPU.

**Answer: yes.** Every line of the merged lift has a fixed propagation chain of at most 4(m − 1) + 2 steps, so the construction emits LRAT-style hints directly. Hint generation drops from AN6's 8,976 s to 20 s at M9, and the hinted check accepts. This removes U19-11's bottleneck. M10 at 9 colours (V20-08) is now limited by memory (about 4× M9's 1.5 GB projected), not by hint CPU.

Results: `experiments/results/v20-07-constructive-hints/run.json`.
