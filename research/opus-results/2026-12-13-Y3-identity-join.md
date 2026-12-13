# Y3: every panel row joined to its bytes; v7's 4,480 certified rows are 4,410 distinct inputs

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y3 (December 12 review).

## The gap

* **Two meanings under one name.** The panels' `sources.json` store a single field `sha256`, which means different things by panel:
  * **W6 and W24** store the **declared normalized hash**: `measure_cnf_one_bit_bounds.source_hash` of `cnf_two_center_router.physical_normalize`, W6's grouping of presentations.
  * **Every other panel** stores the **file-byte sha256**.
  * X104's rows inherited both meanings, and X105's compact ledger keeps only panel and id.

## Join (`experiments/claude_y3_identity_join.py`)

* **Coverage.** Every source of the nine panel directories used from X99 to Y2 was digested from the file the workers were given: W6, W24, W94, X26, W114, X83, X96, X102 and X13, 4,771 sources.
* **Recorded per source:**
  * the byte sha256;
  * the declared normalized hash (recomputed for every source, not only W6 / W24);
  * which of the two the stored field equals;
  * a stable id `<panel>:<id>`, with the base and presentation names the panel records.
* **Checks:**
  * X105's ledger is joined to both digests and to the path its worker writes each certificate or model to, `<panel>/certs_x105/<id>__x105.{cert,model}.json`. Those files are overwritten by later runs, so they are regenerable by the recorded command, not archived.
  * The archived byte hashes in X102's and X13's ledgers are compared with the bytes.
  * X1's W6 ledger stores ids only, so its ids are checked for existence and one-to-one mapping.
* **Results files:**
  * `sources.jsonl` sha256 `d8b66607…df82`;
  * `x105-joined.jsonl` sha256 `5f49b465…57e`;
  * `summary.json` sha256 `82f15810…5d87`.

## Result

| check | result |
|---|---|
| stored field = **normalized** hash | W6 3,500 / 3,500, W24 380 / 380 |
| stored field = **byte** hash | W94 128, X26 78, W114 30, X83 299, X96 180, X102 80, X13 96 (all rows) |
| irrecoverable (stored field matches neither) | **0** |
| X102 ledger hashes = bytes | 80 / 80 |
| X13 ledger hashes = bytes | 96 / 96 |
| X1 ids (10,500 rows, 3,500 distinct) found in W6 | 3,500 / 3,500 |
| X105 ledger rows joined to bytes | 4,675 / 4,675 |

* **Deduplicated counts:**
  * the 4,771 sources are **4,679 distinct inputs**, under either digest. On these panels the declared normalization merges nothing beyond identical bytes.
  * **45 cross-panel duplicate groups:**

| panels | groups |
|---|---|
| W24 ∩ W6 | 20 |
| W6 ∩ X83 | 13 |
| W6 ∩ W94 | 8 |
| X26 ∩ X83 | 3 (the Y5 overlaps) |
| W6 ∩ W94 ∩ X83 | 1 |

* **X105's v7 ledger in distinct inputs:**
  * 4,675 presentation rows are **4,583 distinct inputs**;
  * the 4,480 certified rows are **4,410 distinct inputs**, out of those 4,583;
  * no input is certified in one panel and not in another (0 inconsistent duplicates).

## Consequence

* **Every result row of X99–Y2 can now be cited by byte hash, normalized hash and stable id.** No input is lost.
* **The headline "4,480 / 4,675" counts presentation rows.** The deduplicated coverage is **4,410 / 4,583 distinct inputs (96.2 %)**, and duplicates never disagree.
* **Recommendation for new panels:** store both digests under distinct names (`byte_sha256`, `norm_sha256`), as `sources.jsonl` here does.

## Files

* Code: `experiments/claude_y3_identity_join.py`
* Results: `experiments/results/y3-identity-join/sources.jsonl`, `x105-joined.jsonl`, `summary.json`
