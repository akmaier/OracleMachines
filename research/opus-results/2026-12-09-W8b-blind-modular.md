# W8b: refreeze of the blind modular route

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W8b.

* **Freeze:** commit `46502c04`, made before any run.
  [`manifest.json`](../../experiments/results/w8b-blind-modular/manifest.json)
  holds 910 inputs and the route-file hashes.
* **Code:** [`experiments/claude_w8b_blind_modular.py`](../../experiments/claude_w8b_blind_modular.py).
* **Output:** [`run.json`](../../experiments/results/w8b-blind-modular/run.json).
* **Replay:** `python3 -m experiments.claude_w8b_blind_modular`.

## Change against W8

W8's `eo_modq` step, fixed q = 3, 5, 7, 4 in 1 s, is replaced by a **blind
eo_modq** step:

* **Groups:** plain exactly-one groups of any length, the groups from the
  RUP pre-pass, and unit clauses.
* **Candidate moduli:** the number of groups each variable occurs in, most
  common first, values 2–11, at most 4.
* **Proof:** elimination for prime q, V104's all-ones combination for
  composite q, checked in-run.
* **Budget:** a 4 s slice. This was set from a pilot on W8's known inputs
  before the freeze.

The comparator is W8's frozen route. On W8's 830 inputs that is its
recorded run; on the 80 fresh held-out inputs it was re-run.

## Results (0 wrong, 0 SAT certified, 0 lost)

| set | UNSAT | W8 | **W8b** | gained |
|---|---|---|---|---|
| V104 Count_q | 38 | 31 | **36** | +5 |
| V109 encoded mod-q | 48 | 26 | **46** | +20 |
| **fresh held-out** (encoded mod-q, q = 3 / 5 / 7, and Count_4; with renamed copies) | 40 | 24 | **36** | **+12** |
| V38 controls | 94 | 15 | 22 | +7 |
| V95–V101, V105, V110, W8 held-out | 194 | 186 | 186 | 0 |
| V111 non-linear | 8 | 0 | 0 | 0 |

## Remaining misses

* **Fresh held-out:** 4, the q = 7 Sinz and ladder inputs without noise
  and their renamed copies.
* **V104:** `complete_q5_11` and its renamed copy, declined at 6.0–6.3 s.
  Inside the route, the plain and pre-pass groups are both computed before
  the 4 s slice is shared out.
* **V109:** `q5_sinz_noise0_51` and its renamed copy, declined in 0.8 s.
* **V95:** ordering at n = 60, near the limit as in W8.

## Cost: the price of the gain

Total CPU on the 300 controls rises **2.6×**, from 247 s to 641 s.

* The median control still takes 0.018 s.
* But **86 of 300 controls take more than 5 s** (max 6.7 s). The blind
  step computes the RUP pre-pass and tries up to four moduli on every
  input that has exactly-one structure.
* Before this route sits in front of the general solver, the pre-pass needs
  to be cheaper (W16) or gated.

## Consequence

* W8b closes most of W8's two gaps: V109 goes 26 → 46, V104 31 → 36, and
  the fresh held-out set +12. It loses nothing.
* It is the better blind modular route for certificates.
* In a dispatcher it must run behind a cost gate. Its 5–7 s tail on
  ordinary inputs would otherwise push CDCL past the deadline.
