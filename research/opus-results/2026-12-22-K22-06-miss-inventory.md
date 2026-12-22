# K22-06 · Tracked evidence for the 24 X251 misses outside the selection

Opus (Claude Opus 5.5), 2026-12-22. Base `924b5ec20`. Tracked files only, searched only by the known digests. Two complete historical pairs were replayed with the unchanged verifier scripts in isolation. Nothing was solved, regenerated or reconstructed.

```sh
python3 -m experiments.claude_k22_06_miss_inventory     # about 30 min, 4 workers
```

Output: [`inventory.json`](../../experiments/results/k22-06-miss-inventory/inventory.json), sha256 `d281d81a…`. It holds:
- for each input: mentions, source bytes, witness-shaped objects, record results and names;
- all records and name hits;
- the replays.

## Search

The 24 inputs are K22-05's *outside* group: 8 SAT and 16 UNSAT, each identified by the W6 ledger's `bytes_sha256`.

| Step | Rule |
|---|---|
| scan | J22-09's scanner, unchanged: containers recognised from their bytes, nesting to depth 4, any letter case, source bytes, witness-shaped JSON in any layout. The scan covered 101,128 nonsplit paths plus 48 parts joined into 14 gzip streams (117,162 streams including nested members). There were 0 unreadable and 0 unsupported streams. |
| records | every JSON or JSON-lines object in a file with a mention that names a wanted digest, with its result, status and answer fields |
| names | tracked paths whose file name contains the W6 id or the instance name; such a hit is ambiguous unless the file carries the digest |
| pairs | exact source bytes and a complete witness (a model, or a certificate without a separate proof file) both tracked. Each pair is replayed in an empty temporary directory by the unchanged verifier scripts, run by absolute path under `python -I`, with a swapped-source control. |

## Result

| | Inputs |
|---|---:|
| any mention (686 mentions, all lower case, in 47 files) | 24 |
| exact source bytes | **2**: 02498, 02902 |
| witness-shaped object | 2: the same two |
| complete source and witness pair | **2** |
| records naming the digest | 24 |
| ambiguous names | 6 inputs, 9 files |

**The two pairs (02498, 02902).** Both come from `g22-02-unlinked-successes/leftovers.tar.gz`, commit `021622cf3`, deposited by G22-02. Each is an `oracle-cert-4` `capacity_hall` certificate (`daf0edaa…`, `01eb01e7…`) beside its exact source. G22-02 deposited these as AJ11's **timeout leftovers, with no credit**.

| Input | Verifier | Own source | Swapped source |
|---|---|---|---|
| 02498 (`wphp_3_8`, UNSAT) | `verify_certificate_v4.py` | accepted (`failed: 0`) | rejected (`failed: 1`) |
| 02498 | `verify_certificate_v11.py` | `ACCEPT` | `REJECT: cnf hash mismatch` |
| 02902 (`wphp_adder_4_64`, UNSAT) | `verify_certificate_v4.py` | accepted | rejected |
| 02902 | `verify_certificate_v11.py` | `ACCEPT` | `REJECT: cnf hash mismatch` |

Both certificates are valid for their exact original bytes. They still add no completed call. Their records are timeouts (H22-05, I22-05's timeout-only exclusions), so the inputs stay outside the selection as K22-05 classed them. The certificate establishes the UNSAT label, but no timing or call credit.

**The other 22 inputs.** The scanner located no source bytes or witness for these inputs within the formats and nesting depth tested. The table describes the records it found.

| Kind | Inputs |
|---|---|
| answers claimed in records, no file tracked | 02535 (SAT: v7 / v7j / v7k… and X255 / X260 `v7k17` / `v7k18a` "certified", offline SAT); 03116 (SAT: CDCL / probSAT model, `pair` / `ref` certified); 02186, 03201, 03231 (UNSAT: CDCL refuted, `ref` certified) |
| offline labels only | 02188, 02189, 02235 (z3 UNSAT, unchecked); 03171, 03189 (offline SAT) |
| timeouts or declines only | 02502, 02524, 02526, 02532, 02534, 02542, 02806, 02838, 03080, 03118, 03172, 03190 |

Every input has timeout records in at least one ledger.

**Ambiguous names: 9 files.** Each is named after an input but carries no digest:
- `ah3-checked-refutations/{02186, 03201, 03231}.rup.gz`;
- `ai3-offline-refutations/{02189, 02235}_v89_shuffle_1.rup.gz`;
- `aj3-random-250-1/02188_v36.rup.gz`;
- `s19-14-long/{02188, 02189}.json`;
- `claude_aj3_random_250_1.py`.

A RUP proof names no source digest, and none of these inputs has tracked source bytes. So these proofs cannot be checked against the exact original bytes, and they were not used.

## Limits

- **Scanner limits.** The limits of J22-09's scanner apply, including the contiguous-text limits shown in K22-09. Leaves over 512 MB and JSON over 64 MB are not parsed.
- **Records are not evidence of an answer.** Records with "certified" or "model" results are worker reports without retained files, and the labels from offline z3 runs are unchecked. None of them counts.
- **One run.** The output was produced once with the replay step; a first run without it gave the same inventory. No byte-identity rerun was made (30 min).
