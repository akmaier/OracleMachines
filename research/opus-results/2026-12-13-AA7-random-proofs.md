# AA7: the ten random X127 misses are checked by plain RUP (v1); their traces cost 1.2–21 s to check; trimming beats the old check cost by 13–16% but costs about 20 s itself

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA7.

## Inputs and checks (`experiments/claude_aa7_random_proofs.py`)

* **Inputs:** X138's CDCL refutations of X127's random residual: R_n200_{3, 4, 5, 7, 8, 11–15} (n = 200, m = 852).
* **Digests.** For all 10, the .cnf bytes' sha256 equals both X127's ledger (base presentation) and the certificate's `cnf_sha256`.
* **Proof kind and dispatch.** All 10 are `oracle-cert-1` / `rup`.
  * `verify_certificate.py` (v1) checks them by `check_rup`: reverse unit propagation of every line, then the empty clause.
  * v4 and v5 accept only `oracle-cert-4` themselves and pass every other format down to v1. So **the rule that checks these proofs is v1's RUP, in every dispatcher.**
* **Independent check CPU.** Each certificate was checked in its own cold process by v1 and by v5.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa7_random_proofs X138OUT WORKDIR`;
  * **base:** `444a1a97`;
  * load about 5–10.
* **Results files:**
  * `run.jsonl` sha256 `08eccd75…eebf`;
  * `run.json` sha256 `428c0672…59fd`.

## Result: 10 / 10 accepted by v1 and by v5

| input | trace lines | literals | v1 check | v5 check |
|---|---|---|---|---|
| R_n200_15 | 4,564 | 58,998 | 1.2 s | 1.2 s |
| R_n200_4 | 11,858 | 166,716 | 6.2 s | 6.2 s |
| R_n200_8 | 12,255 | 174,587 | 6.4 s | 6.4 s |
| R_n200_5 | 13,206 | 196,562 | 7.8 s | 7.8 s |
| R_n200_7 | 16,706 | 248,574 | 11.3 s | 11.3 s |
| R_n200_14 | 17,845 | 262,103 | 12.3 s | 12.3 s |
| R_n200_11 | 17,032 | 244,925 | 12.6 s | 12.6 s |
| R_n200_12 | 18,945 | 279,127 | 14.6 s | 14.7 s |
| R_n200_3 | 21,165 | 325,473 | 18.9 s | 18.7 s |
| R_n200_13 | 22,764 | 358,995 | 21.2 s | 21.2 s |

* **v5 equals v1** on these, since it dispatches to v1. X126's speed-ups apply only to oracle-cert-4.
* **Check cost is roughly linear in the literals:** about 55–60 µs per literal. Six of the ten traces need more than 10 s just to check.

## Shorter traces on the two slowest (X54's backward trim)

X54's trim keeps only the lines reached backwards from the empty clause through RUP antecedents.

| input | lines before → after | literals before → after | v1 check before → after | trim CPU |
|---|---|---|---|---|
| R_n200_13 | 22,764 → 21,003 (−7.7%) | 358,995 → 329,152 | 21.2 → **18.4 s** (−13%) | 21.9 s |
| R_n200_3 | 21,165 → 19,376 (−8.5%) | 325,473 → 295,754 | 18.9 → **15.9 s** (−16%) | 19.4 s |

Both trimmed traces are accepted by v1 and v5.

* **The first trace beating the old check cost is trimmed R_n200_3** (15.9 vs 18.9 s).
* **But trimming costs more than it saves within one clock.** It is a second full RUP pass (19–22 s), and the trimmed checks remain above 10 s. CDCL's learned clauses are almost all used: only about 8% are unreferenced.

## The cited lower bound and its exact hypotheses

X138's doc cited Chvátal–Szemerédi (1988) for "exponential-size refutations".

* **Chvátal and Szemerédi, "Many hard examples for resolution" (J. ACM 35, 1988).**
  * **Hypotheses:** k ≥ 3 fixed, and clause density c = m / n fixed with c above a constant c_k, for which random k-CNF is UNSAT with high probability.
  * **Conclusion:** with probability → 1 as **n → ∞**, every resolution refutation has size ≥ (1 + ε)^n for some ε = ε(k, c) > 0.
  * **The statement is asymptotic,** with unspecified constants. It gives **no numerical bound at fixed n = 200**, and it holds w.h.p., not for a given instance.
* **Ben-Sasson and Wigderson, "Short proofs are narrow" (J. ACM 48, 2001)** give the same asymptotic statement via width: refutation width Ω(n / c^{1/(k−2)+ε}), and size exp(Ω(n / c^{2/(k−2)+ε})). Again n → ∞, w.h.p., constants hidden.
* **Why they apply to these proofs.** A RUP trace is a (polynomially larger) resolution refutation: each RUP line is derivable by a trivial resolution chain. So both bounds apply to v1's proof system up to polynomial factors.
* **What they don't apply to.** Proof systems beyond resolution that the repository also has (algebraic cancellation, counting / Hall checks). Nor to n = 200 numerically.
* **What the cited bound supports.** The growth of CDCL refutation time (n = 150: 1–4 s, n = 200: 4–64 s, n = 250: > 300 s, X138) is consistent with it, but not proved by it.

## Consequence

* **These refutations rest on RUP alone** (v1's rule, unchanged in v2–v5). Their check cost (1.2–21 s at n = 200) already exceeds the clock for six of ten, independent of how fast they are found.
* **A bounded result:** within resolution-type traces, trimming saves 13–16% of check time at the price of a second pass. Making these fit the clock needs either far shorter proofs, which resolution lower bounds say do not exist asymptotically, or a different proof system for the same inputs. No candidate rule in the repository is known to apply to random 3-SAT.

## Files

* Code: `experiments/claude_aa7_random_proofs.py`
* Results: `experiments/results/aa7-random-proofs/run.jsonl`, `run.json`
