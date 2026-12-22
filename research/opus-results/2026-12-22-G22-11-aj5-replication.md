# G22-11: 1 of AJ5's 184 reported answers can be replayed independently from saved files. Three more saved certificates cover sources AJ5 never decided

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task G22-11.

**Module:** `experiments/claude_g22_11_aj5_replication.py`. Freeze history:

| Commit | Change |
|---|---|
| claim commit | module frozen |
| `85f98a088` | The scan was replaced before any result was kept: the system grep with 208 patterns was too slow. |
| after the run | the deposit addendum, frozen before it ran |

**Results** (`experiments/results/g22-11-aj5-replication/`):
- `run.json`;
- `bundles.tar.gz`: sha256 `76123bed…`, 1.0 MB, 11 objects;
- `deposit.json`.

## Method

AJ5 kept no witnesses (G22-01). So a replayable bundle for one of its answers can only come from another run on the same source bytes.

1. **Scan.** Every `*.cert.json` / `*.model.json` under the scratch directory and the repository's `experiments/results` was scanned. A file is kept when its `cnf_sha256` names one of the 208 X253 sources.
2. **Complete bundle.** A bundle is the source bytes (scratch, digest-checked against X253, or G22-01's deposit) + the witness + any named sidecar.
3. **Replay.** Each bundle was replayed on a copy with the unchanged v11 or verify_model. Its answer kind was compared with AJ5's answer.

## Result

| | Count |
|---|---:|
| AJ5's reported union (each round) | 184: 80 SAT, 104 UNSAT |
| Witness files binding an X253 source, anywhere | 6 (all in old scratch: `d1711/`, `d17p11/`) |
| …of which accepted on replay | 4 (the 2 others are D17-11's deliberate mutants, rejected as intended) |
| **Reported answers with an independently replayable complete bundle** | **1 of 184** (random3__200_0, SAT, D17-11's `sat_valid.model.json`, `None` = accepted, agrees with AJ5) |
| Per round 0 / 1 / 2 | 1 / 184 each |
| **Uncovered** | **183: 79 SAT, 104 UNSAT**. Every reported answer except random3__200_0; the IDs are in `run.json` → `uncovered_ids`. |
| X253 source digests in W6 | 0: kept apart from W6 |

**Accepted certificates for sources AJ5 did not decide.** All three are UNSAT, random3, with no prior label:

| Source | Witness | Replay |
|---|---|---|
| random3__164_15 | D17-11's `unsat_valid.cert.json` + `.rup` | ACCEPT |
| random3__200_22 | D17-P11's certificate + `.rup` | ACCEPT |
| random3__200_24 | D17-P11's certificate + `.rup` | ACCEPT |

**AJ5 leaves these three undecided in both arms; saved certificates prove them UNSAT.** They add 3 checked UNSAT answers to the "neither" cell's 10 unlabelled sources. They come from a different run and procedure, though, so they are not AJ5 decisions.

## Deposit (addendum)

The four accepted bundles existed only in scratch, which has been wiped repeatedly. They are now deposited as `bundles.tar.gz`:
- format: D21-14 digest-only;
- contents: source + witness + sidecar, 11 distinct objects;
- the D21-14 check passes;
- each bundle replayed from the deposited bytes: `None` / ACCEPT ×3.

## Limits

- **This is a bound from saved files only.** No route was re-run (G22 forbids new searches).
- **No execution-time digest exists for the D17 witnesses.** Their tie to the earlier calls is location only. Their acceptance here is a fact about the bytes, not about AJ5.

## Reproduce

```sh
python3 -m experiments.claude_g22_11_aj5_replication SCRATCH           # host scan; needs SCRATCH/x253/src (regenerable)
python3 -m experiments.claude_g22_11_aj5_replication deposit SCRATCH   # builds the deposit from the same scratch files
```
