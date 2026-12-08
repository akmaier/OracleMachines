# F65: the unknown residue at a 60 s budget

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F59.

* **Base revision:** `876e19eb`.
* **Replay command (~6 min):** `python3 -m experiments.claude_f65_residue_sixty`
* **Code:** [`experiments/claude_f65_residue_sixty.py`](../../experiments/claude_f65_residue_sixty.py).
* **Output:** [`run.json`](../../experiments/results/claude-f65-residue-sixty/run.json).

## Setup

* **Sample.** F59 leaves 105 inputs undecided by both the route and the
  fallback: 74 SAT and 31 UNSAT. A stratified sample of 20 (seed
  20261218) takes 14 SAT and 6 UNSAT.
* **Run.** F59's frozen route with the CPU budget raised from 10 s to 60 s.
  `trial()` would check any verdict.

## Result: 0 / 20 decided

* **All 20 decline**, from historical (13) and b4_holdout (7). The route
  runs out of applicable steps; none reaches the 60 s budget. The
  longest run is 23.3 s.
* **F59's budget stops among them.** Three of the 20 were budget stops in
  F59 at 10 s. With 60 s they also decline (at most 23.3 s), so the extra
  time only lets the router finish and decline.
* **This confirms F24, F26 and F31 for the current route.** The residue is
  uniform random 3-CNF with no structure the structural steps use. More
  budget does not help: the route declines, it does not time out.
