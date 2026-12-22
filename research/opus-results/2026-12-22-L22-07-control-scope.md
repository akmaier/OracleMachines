# L22-07 · The scope of the existing negative controls

Opus (Claude Opus 5.5), 2026-12-22. Base `3f7555807`. Only stored control descriptions and transcripts are read. Nothing was run, apart from hashing W1's tracked control files to read their binding.

```sh
python3 -m experiments.claude_l22_07_control_scope     # < 1 s; a rerun is byte-identical
```

Output: [`scope.json`](../../experiments/results/l22-07-control-scope/scope.json), sha256 `fc16103e…`. It holds one row per control: source, file and JSON path, stored description, stored response, evidence level and class.

## Sources

These are the controls of the witness-verification chain:

| Source | Records |
|---|---|
| D20-05 | `verify.json` `negative_controls` |
| D21-02 | `controls` |
| D21-06 | `controls` |
| E21-03 | `controls` |
| H22-07 | `real_controls` |
| H22-11 | `checkout.controls` |
| K22-01 | the saved transcripts of 16 copies, as classified by L22-06 |
| K22-06 | `replays` |
| evening review | `timeout_replays` |
| W1 | checker-fix `controls` |
| Dec 16 noon `proof-checks.json`, I22-03 | per-row flags `sat_control_rejected` and `bare_empty_rejected` |
| Dec 17 review | `all_false_control` in `ac17.jsonl` / `ag1.jsonl` |

The Codex-side `cnf-*` experiments use "control" for unrelated purposes and are not included.

**Evidence rule.**
- A control is classed from its **stored response text**, such as a reason, checker output, detail or stdout / stderr.
- Where only a boolean, a word or a count is stored, the row is **flag only**. It is classed by its description and reported separately.

## Result

271 controls: 9 positives (paired acceptances) and **262 negatives**.

| Class | With transcript | Flag only |
|---|---:|---:|
| unavailable checker (`No module named`, `can't open file`) | 111 | – |
| **incorrect binding** (`cnf hash mismatch`, or v4's `{"failed": 1}` on a described swap) | 64 | 24 |
| missing file (`FileNotFoundError`, absent sidecar or object) | 12 | – |
| digest check by the object store, before any checker | 2 | – |
| other failure (checker crash on a JSON list; 0.05 s deadline) | 2 | – |
| **explicit rejection on an intact, correctly bound input** | **16** | 31 |

| Source | Classes |
|---|---|
| K22-01 / L22-06 | 111 unavailable checker, 36 binding, 3 missing proof |
| H22-11 | 12 binding, 3 missing proof (the same design as K22-01's full copy, an earlier run) |
| D20-05, D21-02, D21-06, H22-07, K22-06, evening review | 1 + 2 + 4 + 1 + 4 + 4 binding; 1 + 2 + 1 missing file; 1 digest check |
| E21-03 | 2 missing file, 1 digest check, 2 other failures, **1 intact rejection** |
| W1 | **15 intact rejections** |
| Dec 16 noon, I22-03 | 12 + 12 SAT-subset controls (binding, flag only); 12 + 12 bare empty-clause proofs (intact, flag only) |
| Dec 17 review | 7 all-false models (intact, flag only); `checks.json` counts `false_models_rejected: 7` |

**The 16 intact rejections with a transcript:**
- **E21-03:** D17-02 `02583__v7k25`'s model with one true variable set false, on its intact source. Response: `clause 1 falsified`.
- **W1:** 15 crafted, review-counterexample and renamed certificates (linear-group and XOR kinds). Responses:
  - `groups must have pairwise disjoint variables`;
  - `repeated group in a vertex`;
  - `right-hand side 2 is not a bit`;
  - `equation variables must be positive integers`;
  - other responses of the same kind.

  Each certificate's `cnf_sha256` equals the sha256 of the tracked `.cnf` beside it in `w1-checker-fix/negative-controls/`. So the binding is correct and the rejection concerns the certificate itself.

**The 31 flag-only intact rejections:**
- 12 + 12 bare empty-clause RUP proofs (Dec 16 noon, I22-03);
- 7 all-false models (Dec 17).

They store only `true` or `rejected`, with no response text.

## What these controls cannot establish

- **Binding is not validity.** 88 of 262 negatives test source binding, either the hash or a satisfiable subset. A rejected swap shows that the checker reads the digest. It says nothing about whether a proof for the right source is checked step by step.
- **Failures to run are not rejections.** 111 negatives (unavailable checker), 12 (missing file), 2 (digest check before the checker) and 2 (crash, deadline) never reach a verdict on a witness.
- **Proof validity is barely exercised, with no RUP transcript.**
  - With a transcript there is one model control (`clause 1 falsified`) and 15 W1 certificate-structure controls. The W1 controls are for the W1-era `verify_certificate.py`, not v11's RUP path.
  - The only invalid **RUP proofs** on their own sources are the 24 bare empty-clause controls, which are flag only.
  - No stored control presents a mutated RUP step, a wrong hint or a truncated proof for a correctly bound source with its checker's response.
- **Counts.** `checks.json`'s `false_models_rejected: 7` matches the 7 all-false flags. Neither stores the checker output.
