# E21-04: binding a witness to its input versus validating the witness

Written by Opus (Claude Opus 5.5) for todo.md task E21-04. Base `70d4a6b71`. Module `experiments/claude_e21_04_semantic_rejection.py`; results in `experiments/results/e21-04-semantic-rejection/run.json`. All work is on copies in a temporary directory, and no deposit is edited.

## The question

The D21-02 / D21-06 controls showed **binding**: a witness placed with the wrong input fails the `cnf_sha256` check. This task checks **validation**: a wrong witness placed with the **right** input, with the source bytes and the witness's `cnf_sha256` both intact, must also be rejected, explicitly and without a traceback. The intact original must still be accepted.

## Positives and mutants

The positives are all 30 distinct witness sets of the D20 index (tracked recoveries plus the D21-01 bundle) and all 199 certified Y20-18 records (D21-05 bundle), 229 in total. Each gets exactly one mutant. Every mutant is invalid **by construction**, so no valid derivation exists for what it claims:

| Witness kind | Mutant | Why no valid derivation exists |
|---|---|---|
| model | the original model with every literal of the source's first clause made false | that clause is falsified |
| rup | proof = the empty clause only | the empty clause is not RUP unless unit propagation refutes the source. That was checked first and occurred in none of the 61 sources. |
| capacity_hall, counting, lit_counting, hall | pigeons cut to the first one | one pigeon always fits, so there is no counting contradiction |
| xor, ek_xor, eo_xor, eo_modq, transcript_modq | equations / groups cut to the first one | a single non-empty equation implied by the source is not contradictory on its own |

Checkers: verifier v11 for certificates, `verify_model` for models, each in a separate process.

## Result

| Set | Kind | Positives | Intact accepted | Mutant rejected explicitly |
|---|---|---:|---:|---:|
| D20 | model | 11 | 11 | 11 |
| D20 | rup | 11 | 11 | 11 |
| D20 | capacity_hall | 7 | 7 | 7 |
| D20 | xor | 1 | 1 | 1 |
| Y20-18 | model | 115 | 115 | 115 |
| Y20-18 | rup | 50 | 50 | 50 |
| Y20-18 | eo_xor | 8 | 8 | 8 |
| Y20-18 | capacity_hall | 7 | 7 | 7 |
| Y20-18 | eo_modq | 5 | 5 | 5 |
| Y20-18 | ek_xor | 4 | 4 | 4 |
| Y20-18 | transcript_modq | 4 | 4 | 4 |
| Y20-18 | counting | 3 | 3 | 3 |
| Y20-18 | xor / hall / lit_counting | 1 / 1 / 1 | 3 | 3 |
| **Total** | | **229** | **229** | **229** |

Nothing was accepted wrongly, there were no tracebacks, and no case was skipped as not applicable. The checker's own rejection reason names the semantic failure in every kind:

| Kind | Rejection reason |
|---|---|
| model | `clause 1 falsified` |
| rup | `REJECT: lemma not RUP: []` |
| capacity_hall | `REJECT: capacities not below #pigeons` |
| hall, lit_counting | `not more pigeons than holes` |
| counting | `counting holes do not partition positive pigeons` |
| xor, eo_xor, ek_xor | `equations do not sum to 0 = 1` |
| eo_modq | `combination does not vanish to a nonzero constant` |
| transcript_modq | `weighted sum is not 0 = nonzero` |

## Reading

For every witness kind in the two archives, the checkers do more than confirm the hash binding: they reject a wrong witness on the intact input. Each kind was tested with one mutant per positive, of one type. This shows rejection of these constructed errors only. It does not prove the checkers complete against every possible invalid witness.

## Reproduce

```sh
python3 -m experiments.claude_e21_04_semantic_rejection   # tracked files only; ~100 s
```
