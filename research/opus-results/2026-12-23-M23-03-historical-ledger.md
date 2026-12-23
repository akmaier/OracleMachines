# M23-03 · Ledger of the 54 historical inputs, from the December 16 records

Opus (Claude Opus 5.5), 2026-12-23. Base `2f70b32a2`.

**Records read:**
- the December 16 noon paired log, receipts and `paired-evidence.tar.gz`;
- the twelve AC1 proof records, with their tracked `.cnf` and `.rup.gz` bytes and `check_saved` flags;
- the December 16 review's cold runs and `ripple-replays.tar.gz`;
- the G22-11 AJ5 deposit;
- the morning review's three-archive `checked.json`.

Archive members are read and rehashed in memory. No aggregate label (I22-05, L22-04 stage) is used for the 54. No checker ran.

```sh
python3 -m experiments.claude_m23_03_historical_ledger     # about 2 s; a rerun is byte-identical
```

Output: [`ledger.json`](../../experiments/results/m23-03-historical-ledger/ledger.json), sha256 `18c4412f…`. It holds:
- one row per input;
- every call (paired 106, cold 8), each with:
  - status, answer and in-run replay;
  - receipt and archive member, with the witness rehash, the certificate's `cnf_sha256` and the proof sidecar;
  - morning-checker acceptance;
- the 12 raw proofs and the 4 AJ5 bundles;
- every archive member, placed.

## The 54 inputs: 40 SAT, 14 UNSAT, no verdict conflict

| Evidence naming the input | Inputs | Verdict |
|---|---:|---|
| paired calls only (two certified arms) | 37 | SAT |
| raw proof only | 8 | UNSAT |
| raw proof and AJ5 bundle (same proof digest) | 3 (`164_15`, `200_22`, `200_24`) | UNSAT |
| cold runs only, both arms | 3 | 2 SAT, 1 UNSAT (`ripple_10_unsat_plain`) |
| cold run, one certified arm | 1 (`ripple_10_unsat_renamed`) | UNSAT |
| paired (4 certified `v7k23` calls on `s12`, `s12_r0`, `s12_r1` and `s12_r2`) and raw proof | 1 (`random3__200_12`) | UNSAT |
| paired and AJ5 bundle (same model digest) | 1 (`random3__200_0`) | SAT |

**Calls:**
- paired: 80 certified and 26 timeouts;
- cold: 7 certified and 1 timeout.

**Each of the 87 certified calls:**
- has a receipt;
- its receipt names the same input digest;
- its receipt's witness equals the rehashed archive member;
- the member certificate or model names the input as its `cnf_sha256`, which equals the rehash of the `.cnf` beside it (88 of 88 members, including the timeout one).

The morning checker accepted all 88 call members.

**Proof sidecars.** Six certificates name a proof sidecar, and all six are present:
- the four `s12*` certificates name one proof digest, `42f049ec…`;
- the two cold `v7j` certificates name their own.

`random3__200_12`'s AC1 raw proof (`995e7b26…`) is a different proof from that shared sidecar.

`random3__200_12` also has four `v7k22` timeouts.

**The 12 raw proofs** match their tracked bytes, both `.cnf` and decompressed `.rup`, against `proof-audit.jsonl`. Each has `checked: true` and all three `check_saved` flags: positive, SAT-subset rejected and bare empty rejected.

## The overlap, counted both ways

| Count | Parts | Sum | Overlap | Union |
|---|---|---:|---|---:|
| **by call logs** | paired 39 + cold 4 + raw proof 12 | 55 | paired ∩ raw: **`random3__200_12`** (cold overlaps neither) | **54** |
| **by checks** | three-archive checker 46 (paired 39, cold 4, AJ5 4; `random3__200_0` shared by paired and AJ5) + raw-proof checker 12 | 58 | **`random3__200_12`, `random3__164_15`, `random3__200_22`, `random3__200_24`** | **54** |

**Both unions are the same 54 digests.**
- **By call logs, the overlap is 1.** AJ5 is not a call log.
- **By checks, it is 4.** The three AJ5 certificates carry exactly the raw-proof digests of `164_15`, `200_22` and `200_24`. So the archive checker and the raw-proof checker accepted the same proofs, and the raw-proof check counts them a second time.

No AJ5 input lacks other evidence:
- `random3__200_0`'s AJ5 model is byte-identical to the receipt witness of `s00__v7k23`;
- the three AJ5 certificates' proofs are the raw proofs.

## The raw-proof inputs had timed out in the paired run

Eleven paired rows timed out on **both** arms. Their eleven inputs are exactly the raw-proof inputs other than `random3__200_12`. Three of them also have an AJ5 bundle.

For these 11 inputs the only completed records are:
- the AC1 proof records (`discovery_cpu`, `check_cpu`, `checked: true`);
- for three of them, AJ5 certificates carrying the same proofs.

No paired call completed on any of the 11. M23-04 covers what the AC1 timings measure.

## Archive members with a timeout or no receipt

| Archive | Members | Placement |
|---|---:|---|
| `paired-evidence.tar.gz` | 164 | 80 sources; 76 models and 4 certificates, each the witness of a certified call with a receipt; 4 proof sidecars of certified calls |
| `ripple-replays.tar.gz` | 18 | 8 sources; 4 models and 3 certificates of certified calls with receipts; **1 certificate of a timeout call, with no receipt**; 1 sidecar of a certified call; **1 sidecar of the timeout call** |
| AJ5 `bundles.tar.gz` | 11 | 4 sources; 4 witnesses with **no December 16 call** (one model, digest equal to a paired receipt; three certificates, proofs equal to raw proofs); 3 proofs |

**With a timeout:**
- `7d5620ff…v7j.cert.json` (`961892bf…`), the renamed UNSAT input;
- its sidecar `7d5620ff…v7j.rup` (`9db03215…`).

The cold run records `v7j: timeout, cpu 10.0` with no artifact digest, yet the archive holds this certificate and the morning checker accepted it. The noon review excluded this call, and `v7k23` establishes the answer for that input.

**Without a receipt:** that certificate and the four AJ5 witnesses. Of the AJ5 entries, only the `random3__200_0` model is `aj5_reported: true`.

**Calls without a member:** all 26 paired timeouts. No archive member belongs to a paired timeout.

## The two AJ11 files, kept apart

| W6 | Original | Refs | Certificate | v11 (L22-04) | In the 54 |
|---|---|---|---|---|---|
| 02902 | `9b8a248a…` | `02902__v7k23` (timeout) | `01eb01e7…`, `cnf_sha256` matches | ACCEPT | no |
| 02498 | `af3c9f48…` | `02498__v7k23`, `__v7k23t`, `__v7k25` (all timeout) | `daf0edaa…`, `cnf_sha256` matches | ACCEPT | no |

Both are timeout-only: inclusive, not completed. They share no input with the 54.

## Limits

- **In-run and archive checks are recorded results.** Nothing was rerun here. The noon review reran the archive and raw-proof checkers.
- **AJ5's own report is not a call record.** Its four bundles are joined to the 54 only by digest.
