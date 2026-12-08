# F81: direct check of the locality assumption

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F79.

* **Base revision:** `1db364dd`.
* **Replay command (~20 min):** `python3 -m experiments.claude_f81_locality_check`
* **Code:** [`experiments/claude_f81_locality_check.py`](../../experiments/claude_f81_locality_check.py).
* **Output:** [`run.json`](../../experiments/results/claude-f81-locality-check/run.json).

## The assumption

Under the split's forced repair, a group's excluded ports and its ports'
strong-lane diagonals (`terms[s][0]`) depend only on that group's own forced
cover. Ports in no group are independent of the cover.

Four results rely on this:

* F66: pruning;
* F67: pruned certificates;
* F73: collapse;
* F74: collapse certificates.

Until now it was supported indirectly: F52 checked its precondition per
cover, and F66 and F73 checked the consequences.

## Method

* **Inputs.** Each of F75's 153 split refutations.
* **Reference values.** The probes (every group at cover index k) give the
  reference values per (group, cover).
* **Samples.** 16 random joint covers per input (seed 20261220). Each was
  forced and replayed with the router's plain `discover`/`replay`. The F52
  and F58 memos are deliberately not used, because they presuppose
  locality. F42's rule applies.
* **Comparisons.**
  * Every group's excluded ports and diagonals against the reference for
    that group's choice.
  * Ports in no group against probe 0.

## Result

| inputs | sampled joint covers | (cover, group) checks | exclusion mismatches | diagonal mismatches | no-group checks | no-group mismatches |
|---:|---:|---:|---:|---:|---:|---:|
| 153 | 2,448 | 12,272 | **0** | **0** | 2,448 | **0** |

No sample declined.

## Reading

* **Locality holds exactly on every sampled cover of every split refutation
  in the twelfth union**, for both the exclusions (pruning) and the
  diagonals (collapse). Ports in no group never change with the cover.
* **This is still sampling, not a proof.** It covers 2,448 of the joint
  covers across g = 2–9. The structural reason it holds:
  * discovery bounds each connected port component separately, and only
    that component's forced ports enter `forced_complete` (F52's
    precondition);
  * the replay's per-group block reads only the group's own masks,
    template and repair record (F52's group memo was built on exactly
    this, with identical hashes on 2,176 kernels).
