# X16: the coverage boundary: established growing families, the best one-budget union, and its complement

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X16. This is a synthesis of X2, X5, X8 and X10 with the measured policy chain v3 → v7b (X85, X86, X93, X99, X105, X13, Y2). No new runs; every number below is quoted from the cited docs and ledgers.

## 1. Growing families with a verified polynomial certificate

Each row is a family on which a recognizer is established, under its stated assumptions. "Size" is the measured certificate growth; "clock" is the largest measured size within one cold 10 s budget.

| family | recognizer and certificate | assumptions | size and check cost | clock limit (measured) | witnessed failures |
|---|---|---|---|---|---|
| weak PHP, balanced **adder** at-most-k (V72 / W6 / W94) | W116 recovery + X90 blind binary-value lemmas; one proof per shape class, other holes by signed refs | balanced split equal to the verifier's tree (X5); fixed k; forward UP sets each node's outputs (X90 value tables) | X5: lines ≤ U + (m − 1)(k + 1)(k + 2)/2 · (2^(t+1) − 1) + 2^(t+1) − 1 = O(m) for fixed k, O(m·k³) in k; X94: 45–160 lines per hole literal at n = 64–256 | n = 96 (k = 2), n = 64 (k = 3, 4; 9.9 s); X94: the source size (≈ 0.4 M clauses) sets the limit, not the proof | skewed trees (X5: quarter and chain splits fail at step 2); perturbed gates decline (X97); renamed n = 64 beyond the canonical-order cap (X96) |
| weak PHP, **totalizer** | W116 + monotone gadget lemmas | balanced split | lines near W93's; W24's 18 UNSAT in ≤ 2.1 s | all measured sizes in source order (n ≤ 48, W24) | renamings split classes per hole (X92: timeouts at k = 3, 4, n = 48); X87 restores one class (16.8 s unclocked at totalizer_3_48) |
| weak PHP, **modulo totalizer** (W111 / W114) | W116 + gadget lemmas; X84 explicit with a supplied map | balanced split | ≈ 1.0–1.06× W111's explicit lines | 30 / 30 W114 up to n = 128 single job (X91); 0.7–1.4 s margin at (3, 2, 128) | renamed role maps: blind 27 / 27 at n ≤ 32 (X4), with ordering cost 2–4.4 s at n = 32 |
| weak PHP, **mixed encodings** (Sinz, order, bubble, commander, totalizer, adder; X58 / X89 / X13) | X60 / X66 / X73 shape classes + X81 / X87 canonical order (polarity-aware, exact) | classes found by canonical labelling; the leaf budget is never hit on the measured sets | classes equal to the base on 130 / 130 (X87) and 200 / 200 (X89); lines linear per class | k = 2, n ≤ 32 and k = 3, n = 16 under renaming (X105, X13); k = 3, n = 32 open | ordering cost: 3–9.6 s at ≥ 1,295 local clauses (X105); natural multi-class bases mis-gated by v7 (fixed by Y2) |
| **SAT siblings** of the above (kn pigeons) | pair-first (X53 / X57) and hole-guided models (X88) | a genuine pigeon family (≥ 2 pigeons, ≥ 2 holes; X95) | model checked against every clause | all 48 X13 SAT presentations; X88 385 / 410 renamed W24 / W6 | renamed n = 64 sources (X104, capacity probe per split class); one-pigeon one-hole structures (X95) |

**What these establish (X10's distinction).** Each row is a per-family polynomial bound under its assumptions, not a uniform bound on CNF. The ledger terminates on every input, because the last step is CDCL. No uniform polynomial bound exists for that last step: PHP needs exponential resolution (Haken), so CDCL alone does not cover the PHP rows. An all-CNF cover with a polynomial certificate bound would imply NP = coNP (X10).

## 2. Denominators (X2) used here

* **Coverage** is counted per named input on its first presentation, with duplicate bytes merged.
* **"Every presentation"** is reported separately as robustness.
* X2 showed why: on W34's 702 rows the same comparison gives +53 (rows), +1 (named, first presentation) or +14 (every presentation). Four named inputs flip the winner when the successful alias is chosen after the fact.

## 3. The best verified union under one common budget

* **Single budget:** one cold process per input, RLIMIT_CPU = 10 s, every certificate and model checked by the standalone verifiers.
* **v7 (X105)** certifies **4,480 / 4,675** presentations across 8 panels, with 0 wrong, and **3,454 / 3,500** on W6.
  * Paired with v6 the result is 21 : 1. On the locked holdout X13 it is 81 vs v6's 69 (13 : 1).
* **v7b (Y2)** adds the artificial-split gate.
  * It certifies 359 vs v7's 357 on X102, X96, W94 and X13 (2 : 0), with 0 wrong.
  * On X13 it is the first policy to certify the first presentation of all 24 bases.
  * v7b has not yet been run on W6, W24, X26, W114 or X83.
  * It differs from v7 only where the gate fires. In X105 the gate fired on W6 for 2 sources; v7b's gate does not fire on natural classes.
* **The chain is nearly monotone on the source-order panels.** Losses in the paired runs:
  * X86 (v4): 3 W6 clock-edge CDCL cases and 1 W24 bubble network (tree step before construct);
  * X93, X99, X105: none on the source-order panels.

  Each step added a recognized family or presentation class:
  * X82 / X86: binary-XOR SAT and the W116 tree step;
  * X93: adders;
  * X99: renamed adders;
  * X105: renamed mixes;
  * Y2: natural mixes.

## 4. The complement of v7 on W6: 46 sources, all timeouts

| truth | count | families (W6 names) |
|---|---|---|
| SAT | 25 | random / planted 3-SAT: `sat_200_2_*` (2), `sat_400_{0.25, 0.5, 1, 2, 4}_*` (10), `random_sat_{120, 198}` and their renamings (4), `random_200_1`; `exact4_sat_{164, renamed_84, renamed_164}` (3); `ordering_drop_pred_{30, 40, 60}` (3); `wphp_{adder, bubble}_sat_4_64` (2) |
| UNSAT | 21 | random CNF `random_200_2`, `random_250_{1, 2}`, `rand5_50`; `ordering_{40, 60}` ×2 (4); `complete_q5_11` ×2; `sched_4_{200, 400}`, `sched_subset_4_400`; `wphp_3_8`, `wphp_4_5`, `wphp_subset_{4, 5}_4`; `wphp_{bubble, commander, order, adder}_4_64` |

* **Inside a recognized family but beyond the clock (an engineering gap):**
  * the n = 64, k = 4 PHP encodings: bubble, commander, order and adder, UNSAT and SAT. X94 shows the adder certificate exists; at that size it needs about 10 s of build plus verify;
  * `wphp_subset_*` (the subset encoding is size C(m, k + 1));
  * small `wphp_3_8` / `wphp_4_5` (the plain at-most-one encoding).
* **Outside every recognizer (a coverage gap):**
  * random and planted 3-SAT, SAT and UNSAT;
  * `ordering_*`: ordering principles, which have polynomial resolution proofs but no recognizer here;
  * `sched_*`, `complete_q5`, `exact4_sat`.

**A source outside the union, with its precise missing piece:** `random_200_2` (W6, UNSAT, random 3-CNF; the December 12 review's example).

* Random 3-CNF near the threshold has no polynomial-size resolution refutation with high probability (Chvátal–Szemerédi 1988). Every certificate this ledger can check is a RUP / resolution-style proof (oracle-cert-1 to 4).
* So **no recognizer added to this ledger can cover the random-UNSAT part of the complement with polynomial certificates**. Covering it needs a stronger proof system in the verifier, which is a verifier change outside the current rules.
* The random-SAT part is different. It needs a witness search (local search) and has no certificate-size obstruction, because a model is linear in size.

## 5. Unresolved implications (follow-up rows added)

* **Z1: Presentation invariance with a cost bound.**
  * Every renamed-family result above depends on X87's canonical search finishing within the clock.
  * Measured: about n levels × about 2n leaves per first hole, with one full refinement path per leaf. This was 23–50 s for symmetric n = 64 holes, and it caps every family at n ≈ 32 under renaming.
  * Wanted: either a proof that a balanced-tree hole's automorphism group lets an orbit-pruned search finish in polynomially many refinements (with the bound measured), or a counterexample family.
  * This is the step needed to turn "measured invariance" into "invariance with a polynomial bound" (overlaps X103, which measures the pruning).
* **Z2: The random-CNF boundary as a measured certificate lower bound.**
  * Measure CDCL refutation length (V89 RUP traces) on random 3-CNF UNSAT at clause ratio 4.26 for n = 50–250.
  * Fit the growth, and confirm it is exponential (Chvátal–Szemerédi).
  * State the size at which any RUP certificate exceeds the clock's checking capacity (v4 verify throughput, X91 / X94).
  * This gives the complement its first quantified, proof-system-level boundary.
* **Lower priority, already queued:** skewed adder trees (X5's step-2 failure) are W117's and W115's.

## Files

* Inputs, all in `research/opus-results/`:
  * the coverage and cover-ledger docs: `2026-12-10-X2-named-coverage.md`, `2026-12-10-X10-cover-ledger.md`;
  * the bound and obstruction docs: `2026-12-10-X5-adder-bound.md`, `2026-12-10-X8-boundary-obstruction.md`;
  * the policy docs: `2026-12-12-X86-policy-v4.md`, `-X93-policy-v5.md`, `-X99-policy-v6.md`, `-X105-policy-v7.md`;
  * the evaluation docs: `2026-12-13-X13-locked-holdout.md`, `2026-12-13-Y2-artificial-split-gate.md`;
  * the scaling doc: `2026-12-12-X94-x90-scaling.md`.
* Complement list: `experiments/results/x105-policy-v7/run.jsonl` (panel `w6`, the 46 non-certified rows).
