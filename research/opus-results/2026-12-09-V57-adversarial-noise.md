# V57: adversarial noise for the shaped Hall search

Written by Opus (Claude Opus 5.5), 2026-12-09, for todo.md task V57.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v57-adversarial-noise/manifest.json)
  (54 instances, seed 20261257), committed in `3cbbf537` before the run.
* **Replay (~5 min):** `python3 -m experiments.claude_v57_adversarial_noise`
* **Code:** [`experiments/claude_v57_adversarial_noise.py`](../../experiments/claude_v57_adversarial_noise.py).
  **Output:** [`run.json`](../../experiments/results/claude-v57-adversarial-noise/run.json).

## Design

V54's premise: noise clauses overlap more candidate clauses than row
clauses do (ties dropped to the later clause). Three noise kinds on V52's
planted UNSAT base (truth by construction), a = 50 / 100 / 200, r = 0.25 /
1 / 4 noise clauses per left vertex, 2 seeds:

* **mutant** — copies of the deficient set S's row clauses with one literal
  replaced by a random edge variable, prepended (ties favour the noise);
* **targeted** — positive pairs of one S row's variables, then 3-clauses of
  two S-row variables + one random edge variable, prepended;
* **shuffled** — V54's random 3-clauses, whole clause list shuffled.

Routes: V54's shaping with V55's fast `find` (identical output, V55) and
V48's frozen dispatch.

## Results (0 wrong)

| mode | V54 | V48 dispatch |
|---|---|---|
| mutant | 18 / 18 | 18 / 18 |
| targeted | 18 / 18 | 18 / 18 |
| shuffled | 18 / 18 | 18 / 18 |

Max CPU: V54 0.076 s; V48 8.55 s (steps: positive counting 16, literal
counting 19, CDCL 19).

## The negative control did not test the premise

After the run, I recomputed each V54 certificate and classified its pigeons
(seed 0 shown in the session; all certificates check against the full
source):

* **mutant:** 27–136 pigeons, mostly rows **outside** S plus 1–14 mutant
  noise clauses; S contributes 1–14. The base graphs (three random edges per
  left vertex) have large Hall violators of their own — the same flaw as
  V52's accidentally-UNSAT near-miss controls. Damaging S does not matter
  when another violator exists.
* **targeted:** the certificate consists **only of noise clauses** (3–9
  positive pairs of S-row variables into |N(S)| = s − 1 holes). Noise drawn
  from S's variables restates the deficiency as a smaller pigeonhole, so the
  adversary planted a new violator.
* **shuffled:** mostly S itself (4–16 S rows), confirming V54's ordering
  does not depend on the clause order for random noise.

So V57 shows that V54 is not fooled by these three constructions, but not
that the premise holds: none of the instances has S as its only violator.

## Follow-up (V58)

A valid attack needs (1) a base with a unique violator — non-S rows each
given a private planted partner outside N(S), so any violator must use S
rows — and (2) noise that overlaps exactly one S row and is itself not a
pigeon set: clauses (x, f, g) with x an S-row variable and f, g fresh
variables in fresh exclusion cliques large enough to absorb them. Then each
S row has high overlap degree, each noise clause degree 1, and V54 drops S
first; the expected outcome is a V54 miss and a fallback to counting / CDCL.
