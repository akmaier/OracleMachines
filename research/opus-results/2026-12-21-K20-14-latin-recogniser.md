# K20-14: a Skyscraper recogniser independent of the visibility encoding

Written by Opus (Claude Opus 5.5) for todo.md task K20-14. Module `experiments/claude_k20_14_latin_recogniser.py`, frozen at `cdf53bf9a` before the run, with one correction after it (below). Results are in `experiments/results/k20-14-latin-recogniser/run.json`.

## The recogniser

T19-08's decoder needs all 3k² Latin exactly-one groups as clauses: cells, row-heights and column-heights. Z20-22's encoding 2 omits the row / column at-least-one clauses, so the Skyscraper gate fired on 0 / 12 there. `recognise(cnf)` never parses the visibility or clue encoding. It recovers the Latin square from what any Latin encoding must contain:

1. **Full system present.** If, after pruning groups that contain a literal appearing in fewer than three groups (T19-08's rule), the CNF holds exactly 3k² exactly-one groups with each literal in three, it takes them as they are. This is AQ4's encoding.
2. **Otherwise, rebuild the square:**
   - **cells:** k² disjoint k-clauses whose literal pairs are all forbidden by binaries;
   - **rook structure:** two cells are aligned if their literals are matched one-to-one by binaries. The aligned graph must be K_k × K_k, so it splits into k rows and k columns, each meeting every row once;
   - **heights:** union-find over the matched literals gives k classes, with one literal per cell;
   - **groups:** the missing row-height and column-height groups are synthesised, giving all 3k².

**The decision** reuses U19-24's Skyscraper route unchanged, with T19-08's decoder replaced by `recognise()`. The route runs Hall pruning over the Latin families, probing, and search with unit propagation over the **full** CNF, so any clue encoding constrains it. A model is checked against every clause before the route answers SAT. The route has no refutation output: an exhausted search ("no solution") is **declined**, not certified.

## Results

| Panel | Sources | Recogniser fires | T19-08 fires | Same 3k² groups as T19-08 | SAT decided (model checked) | UNSAT | Wrong |
|---|---:|---:|---:|---:|---:|---|---:|
| Z20-22 encoding 2 (direct visibility + totalizer) | 12 | **12** (rook reconstruction) | 0 | – | **6 / 6** | 6 / 6 declined (search exhausted, uncertified) | 0 |
| AQ4 encoding | 12 | **12** (full system) | 12 | 12 / 12 | **6 / 6** | 6 / 6 declined | 0 |

| | Encoding 2 | AQ4 encoding |
|---|---|---|
| Recognition CPU | 0.003–0.016 s | 0.002–0.037 s |
| SAT route CPU (n = 4, 5, 6) | 0.02–0.60 s (search nodes 1–16) | 0.02–0.44 s (search nodes 1–22) |
| UNSAT: search exhausted in | 0.015–0.148 s | 0.013–0.153 s |

On encoding 2, v7k23 decided these 12 by the union's own routes in 4–6 s (Z20-22). The recogniser plus route decides the 6 SAT members in at most 0.6 s and recognises all 12. For UNSAT a certificate (for example a RUP trace of the Hall / probing search) is still missing, so those 6 stay with the union's existing UNSAT routes.

## Correction after the freeze (disclosed)

The frozen version fired on **0 / 12** AQ4 sources. Its full-system test required exactly 3k² exactly-one groups, but AQ4's encoding has 16 further exactly-one-like groups beside the 48 Latin ones (n = 4: 64 found). The test now prunes first, as T19-08 does. The frozen run's encoding-2 results were the same as above (12 fire, 6 SAT decided, 0 wrong).

## Answer

Yes for recognition: the encoding-independent recogniser fires on all 24 sources of both panels and agrees with T19-08's groups wherever T19-08 fires. It turns into decisions for the 12 SAT members, each with a checked model, and 0 wrong. The 12 UNSAT members are recognised and their search is exhausted, but not certified.

## Reproduce

```sh
python3 -m experiments.claude_k20_14_latin_recogniser SCRATCH   # needs SCRATCH/z2022/src, SCRATCH/aq4/src (manifests tracked)
```
