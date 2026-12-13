# X134: switching a hole to CDCL after one undecided UP query halves X65's mto overhead and keeps its adder gains; at lower load the UP oracles reach adder n = 128

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X134 (SAT witness, after X65).

## Change and protocol (`experiments/claude_x134_switch_oracle.py`, derived from X65; X53 / X65 unchanged)

* **The change, fixed before the run:** X65's per-hole UP oracle, except that a hole whose UP query is undecided once switches to X53's plain CDCL oracle for the rest of the run, and its index is no longer consulted.
* **Arms:** X53, X65 and X134, paired cold (RLIMIT_CPU = 10 s each, the three arms in rotating order).
* **Inputs:** X61's 80 and X24's 246; models checked by `verify_model`.
* **Load.** It fell during the run, from about 13 to about 4 (`uptime` at the end: 4.2 / 7.6 / 13.0). All three arms shared it, but absolute times are lower than in X65's run (load about 20).
* **Run:**
  * **command:** `python3 -m experiments.claude_x134_switch_oracle WORKDIR`;
  * **base:** `b33049b4`.
* **Results files:**
  * `run.jsonl` sha256 `4206c354…25cd`;
  * `run.json` sha256 `08323588…2ec6`.

## Result: 0 rejected models, 0 errors

| panel | family | n | X53 | X65 | X134 | CPU on all-three models, X53 / X65 / X134 |
|---|---|---|---|---|---|---|
| X61 | adder | 96 | 0 | **16** | **16** | — |
| X61 | adder | 128 | 0 | **17** | **15** | — |
| X61 | mto | 96 | 20 | 20 | 20 | 61.0 / 67.0 / **64.3 s** |
| X61 | mto | 128 | 20 | 20 | 20 | 108.6 / 117.4 / **112.5 s** |
| X24 | adder | 16 / 32 / 64 | 39 / 38 / 39 | same | same | 64: 112.9 / 89.0 / 89.2 s |
| X24 | mto | 16 / 32 / 64 | 41 / 41 / 41 | same | same | 64: 58.8 / 64.6 / **60.7 s** |

* **The switch roughly halves X65's mto overhead:**
  * X61 mto 96: +9.9% for X65 against +5.5% for X134;
  * X61 mto 128: +8.0% against +3.6%;
  * X24 mto 64: +9.9% against +3.3%.
  * It keeps the adder savings (X24 adder 64: −21% for both).
* **At this lower load the UP oracles also reach adder n = 128.** Both certify it at 8.6–10.1 s, at the clock edge, where X53 times out on all 20.
  * X65 certifies 17 and X134 15.
  * The two instances where X134 trails are ones where X65 itself finished at 9.95–10.05 s, so the difference is clock-edge noise, not the switch. Neither arm needed a CDCL fallback on those instances.
* **Adder n = 96: 16 / 20 for both UP arms.** The other 4 are X61's 3 UNSAT instances and 1 undecided.

## Consequence

* **X134 is the better pair-first oracle.** It has X65's coverage (adder n = 96 always; n = 128 at the clock edge when load allows) at about half of X65's cost on CDCL-bound holes, and it never answers differently.
* **Adder n = 128 stays load-dependent:** 0 / 20 at load about 20 (X65), 15–17 / 20 at load 4–13. A fixed one-clock claim needs a further constant factor, i.e. fewer repeated queries or a faster UP.

## Files

* Code: `experiments/claude_x134_switch_oracle.py`
* Results: `experiments/results/x134-switch-oracle/run.jsonl`, `run.json`
