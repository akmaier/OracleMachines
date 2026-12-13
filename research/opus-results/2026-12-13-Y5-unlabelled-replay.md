# Y5: all 81 unlabelled certifications replay as SAT and pass a clean checker; 155 / 156 variants agree

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y5 (December 12 review).

## What was replayed (`experiments/claude_y5_unlabelled_replay.py`)

* **The 81 rows.** These are the X105 rows that v7 certified on sources with no prior truth label:
  * X26: 78 (the `amo_*` at-most-one encodings);
  * X83: 3 (X24 sources with unknown truth).
  * All 81 were certified through pair-first, so all are SAT claims.
* **Re-decision.** For each source, X105's frozen v7 worker (manifest checked) runs cold, RLIMIT_CPU = 10 s, with **truth withheld** (`None`). It writes its model into a fresh directory.
* **Clean checker.** `verifier/verify_model.py` runs as a separate isolated process (`python3 -I`, standard library only) over that directory, and each per-model verdict is recorded.
* **Recorded per source:**
  * established verdict;
  * byte sha256;
  * normalized hash (sorted, deduplicated clauses);
  * model size (true variables, file bytes);
  * replay command: `python3 -m experiments.claude_x105_policy_v7 one <panel>/src/<id>.cnf None OUTDIR <name>; python3 -I verifier/verify_model.py OUTDIR`.
* **Newly distinct sources.** These have a normalized hash matching no labelled source in W6, W24, W94, W114 or X83. Each gets a signed renaming (`V88.rename`) and a shuffled copy (`X75.transform`, seed 505050), re-decided and checked the same way.
* **Run.** Load about 5, 3 jobs, about 8 min.
* **Results files:**
  * `run.jsonl` sha256 `eecb60fe…c451`;
  * `variants.json` sha256 `054d0e21…3a`;
  * `run.json` sha256 `6151aa06…2568`.

## Result

| | count |
|---|---|
| re-decided, truth withheld | **81 / 81 certified, all SAT** (pair_first_pair 79, pair_first_any 2), CPU 0.42–6.4 s |
| clean checker (`python3 -I verify_model.py`) | **81 / 81 verified**, 0 failed |
| model size | 32–32,357 true variables; 273 B – 221 KB |
| matching an already labelled source | 3: X26 00066, 00068 and 00070 share normalized clauses with X83 rows 0135, 0176 and 0258, all labelled SAT, which is consistent |
| newly distinct | 78: 75 X26 and the 3 X83 sources 0226, 0231, 0237 |
| variants (signed + shuffled of the 78) | **155 / 156 certified SAT and verified by the clean checker** |

* **The one variant miss** is the shuffled copy of `x83_0237` (164,992 clauses). It times out, while the original certifies by pair-first at 2.6 s and its signed copy certifies too.
  * Pair-first's seed search depends on clause order, so this is a witness-search miss under shuffling, not a disagreement.
  * No variant gave an UNSAT answer.

## Conclusion

* **The 81 unlabelled certifications are now established SAT verdicts.** Each has an independently checked model on its own bytes, and no truth label was used anywhere in the replay.
* **The 3 overlaps with labelled X83 rows agree with their labels.**
* **The 78 new sources keep their verdict under signed renaming (78 / 78) and under clause shuffling (77 / 78).** The shuffle miss is a pair-first robustness gap on one large X83 source.

## Files

* Code: `experiments/claude_y5_unlabelled_replay.py`
* Results: `experiments/results/y5-unlabelled-replay/run.jsonl`, `variants.json`, `run.json`
