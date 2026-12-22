# K22-03 · Do published counts depend on the misleading negative-control flags?

Opus (Claude Opus 5.5), 2026-12-22. Base `4f6b93df3`. Every file is read at the pinned queue revision **`2117d88db`** with `git show`. Nothing was edited and no verifier or solver ran.

```sh
python3 -m experiments.claude_k22_03_flag_consumers     # about 3 min; a rerun is byte-identical
```

Output: [`consumers.json`](../../experiments/results/k22-03-flag-consumers/consumers.json), sha256 `47d4fd23…`. It holds:
- the line ledger;
- the 19 annotated statements, each with file, line and quote;
- the cross-check against K22-01 and K22-02.

## The misleading flag

H22-11 counts a negative control as passing when the verifier did not accept it. That is its `ok` flag; `controls_ok` is the flag over all controls. Requiring an explicit rejection (K22-01) and a working positive on the same checker (K22-02) gives these totals:

| | H22-11 flag | Explicit rejections | With a working positive |
|---|---:|---:|---:|
| full copy | 15 | 12 | **12** |
| 9 completed omission copies | 135 | 24 | **24** |

The script asserts these values against the committed K22-01 and K22-02 outputs.

## Ledger at the pin

5,086 tracked text files were scanned. They cover research notes and reviews, `todo.md`, `publications/`, the experiment modules, the December 22 review directories, the H22-12, I22-12 and J22-12 indexes, and the H22-11, I22-11, J22-10 and J22-11 result directories. K22 files are excluded.

279 lines name H22-11, I22-11, J22-10 or their outputs:

| Role | Lines |
|---|---:|
| code (the four modules, the afternoon audit) | 53 |
| result records (mostly J22-10's own `diagnostics.json`) | 114 |
| indexes (paths and commands only) | 66 |
| research notes and reviews | 39 |
| queue (`todo.md`) | 6 |
| publication (`v30/checks.json`, the evidence path of `diagnostics.json`) | 1 |

**The paper does not name any of the three tasks.** It uses their numbers through the afternoon review's audit. Its evidence list in `v30/checks.json` names the audit, J22-10's `diagnostics.json` and the review note. No earlier publication record (the December 22 base and v27–v29) names H22-11, I22-11 or J22-10. The control files that v27 cites (`cnf-opus-dec22-early-review`) predate H22-11 and check positives only.

## Statements that report a control count or flag

| File:line | States | Basis | Under explicit rejection + working positive | Value changes |
|---|---|---|---|---|
| `H22-11-x253-portable.md:26` | **15 / 15 not accepted** | H22-11's flag | 12 explicit digest mismatches; 3 omitted proofs end in `FileNotFoundError` (missing proof, no verdict) | **yes: 15 → 12** |
| `H22-11-x253-portable.md:48` | the clone is identical, "all 15 controls" | flag compared across locations | the identity holds, but as 12 rejections + 3 missing proofs | **yes** |
| `h22-11-x253-portable/portable.json:263` (and :333) | `controls_ok: true`, controls 15 | H22-11's flag | 12 / 15 explicit | **yes** |
| `I22-11-dependency-omission.md:21` | "all 15 controls behave as expected" | H22-11's flag | 12 + 3 missing proofs | **yes** |
| `I22-11-dependency-omission.md:53` | in verifier omissions all 15 controls were still recorded as rejected; a gap | flag, stated as a gap | confirmed: 0 defensible certificate negatives in those copies | no |
| `morning-review.md:61` | 12 hash-check failures, 3 missing-proof failures | stored diagnostics, already separated | 12 + 3 | no |
| `noon-review.md:43` | a broken checker can fail every negative | no count | – | no |
| `afternoon-review.md:35` | 12 explicit; 3 missing-file exceptions | stored last line | K22-01 confirms the 12 with full capture | no |
| `afternoon-review.md:37` | 135 counted; 24 explicit; 111 unavailable | stored line and tail | 24 explicit, all with a working model positive; 111 unknown | no |
| `J22-10-control-diagnostics.md:66` | 111 counted while the checker was unavailable | J22-10's classes | 111; J22-10's 36 semantic rejections are the 36 explicit ones | no |
| `cnf-opus-dec22-afternoon-review/audit.py:191` | `binding_rejection` = stored hash-mismatch line, rc 1, empty stderr tail | stored record | 12 and 24 hold; the stored basis is unconfirmed alone but confirmed by K22-01 | no |
| `audit.py:179` | asserts `controls_ok_flag` in each completed copy | flag, asserted, not counted | no count depends on it | no |
| `v30/checks.json:158` | `binding_rejection` 24, `unavailable` 111; full copy 12 / 3 missing / 6 aborted / 9 exit-zero | audit categories | unchanged | no |
| `v30/publication.json:130` | same counts | audit categories | unchanged | no |
| `oraclemachines.tex:24563` | "the test harness credited all fifteen negative controls" | the flag, described as harness behaviour | unchanged as a description; not used as evidence | no |
| `oraclemachines.tex:24564` | 12 explicit rejections; only these 12 are verdicts | explicit verdict | 12, each with an accepted positive | no |
| `oraclemachines.tex:24572` | of 135 calls, 24 explicit digest mismatches | explicit vs flag | 24 (defensible 24) | no |
| `oraclemachines.tex:24574` | 111 unavailable; the harness counted any failure as a rejection | explicit vs flag | 111 | no |
| `oraclemachines.tex:24575` | a positive replay failed in each of the nine copies | positive replays | K22-02 finds the failing positive on the same checker in each copy | no |

## Result

- **No published count depends on the misleading flag.** None of the 7 published statements (the paper, `checks.json`, `publication.json`) changes value. The paper reports the flag's total only to describe the harness. Its counts of 12, 24 and 111 come from explicit verdicts, and K22-01 and K22-02 confirm them.
- **Four research statements, none published, report the flag as a result.** They are H22-11's note (lines 26 and 48), H22-11's `portable.json` `controls_ok` and I22-11's note (line 21). Under the strict rule each "15 controls" is 12 rejections and 3 missing-proof failures. Per the batch rules, these files are left unchanged and this note is the correction.
- **The afternoon audit's classification is weaker than K22-01's but agrees with it.** It decides from the stored last line, which cannot exclude extra stdout lines. K22-01's full capture confirms all 36 of its binding rejections.

## Limits

- **Search scope.** The search matches the task names and output directory names. A consumer that copied a number without naming its source is found only through the publication's evidence list and the annotated statements. The paper's other negative-control passages (Dec 18 refutations, the 15 malformed proofs) concern different checks and are out of scope.
- **Classification by hand.** The 19 statements were classified by hand. The script only checks that each quoted text exists at the pin and records its line numbers.
