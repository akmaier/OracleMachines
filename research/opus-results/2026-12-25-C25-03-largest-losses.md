# C25-03 — Recovering the two largest single losses

Task (todo.md C25-03): for each of the 37 and 29 affected originals, list the exact source and witness members that must come back from the missing deposit. Count unique uncompressed bytes by role. Verify the list against the intact deposits without writing copies into Git.

Script: `experiments/claude_c25_03_largest_losses.py`, base `d2f1afc1d`. Output: `experiments/results/c25-03-largest-losses/recovery.json` (sha256 `5406d185…`, identical on rerun). For every original, the output holds every checked set, its required members (with aliases) and the roles available elsewhere. All reads are in memory: nothing is extracted to disk or written into Git, and no checker is run.

## Method

- **Checked sets.** The replay, timed and alternate sets for each original are built exactly as in B25-07.
- **Required members.** For each set, a role is required when its bytes are in the missing deposit and in none of the other 44 files. A recovery needs every required role of at least one set.
- **Minimal list.** For each original, the set with the fewest required roles is chosen, and the first member path holding each digest is taken. Any other paths holding the same bytes are listed as aliases.
- **Bytes.** Unique uncompressed bytes by role, each digest counted once. No member of either deposit is gzipped, so stored and uncompressed sizes are equal.

## Result

**Every one of the 66 originals has exactly one checked set, and every role of that set exists only in the missing deposit.** Nothing can be taken from elsewhere, and there is no choice between sets.

| Missing deposit (file size) | Originals | Role | Digests | Unique bytes | Member paths in the deposit |
|---|---:|---|---:|---:|---:|
| Dec 16 noon `paired-evidence.tar.gz` (983,392) | 37 SAT | cnf | 37 | 367,045 | 74 (`sN__v7k22.cnf`, alias `sN__v7k23.cnf`) |
| | | model.json | 37 | 18,668 | 74 (`sN__v7k22.model.json`, alias `__v7k23`) |
| | | **total** | **74** | **385,713** | 148 |
| G22-04 `k2013-objects.tar.gz` (2,382,862) | 29 UNSAT | cnf | 29 | 428,258 | 29 (named by digest) |
| | | cert.json | 29 | 13,800,629 | 29 |
| | | rup (external proof, 12 originals) | 12 | 707,086 | 12 |
| | | **total** | **70** | **14,935,973** | 70 |

- **Paired-evidence** has 164 members with 82 unique digests. The 74 required digests are the `__v7k22` pairs, each with a `__v7k23` alias holding identical bytes (C25-02). The other 16 members (`s00` and the `s12` and `s12_r*` UNSAT certificate sets) are not needed by any affected original.
- **G22-04** has 82 members, each named by its digest. 70 are required. 17 of the 29 certificates are self-contained; 12 cite an external RUP proof, which is held only here. The other 12 members are not needed by any of the 29.

## Verification against the intact deposits

| Check | Paired-evidence | G22-04 |
|---|---|---|
| Listed members (with aliases) re-read from the deposit, each hashing to its digest | 148 of 148 | 70 of 70 |
| Listed digests held by any of the other 44 files | 0 | 0 |
| Restoring only the minimal digests to the omitted deposit gives every affected original a complete checked set | 37 of 37 | 29 of 29 |
| Other originals whose state changes when the minimal list is restored | 0 of 275 | 0 of 283 |
| **Control:** one required digest left out (the cnf of `random3__164_0` / of `125b45fb…`) | only that original is left without an answer | only that original is left without an answer |

## Members to bring back, per original


### Dec 16 noon `paired-evidence.tar.gz` (37 SAT)

| Original | cnf member | model member | digests (cnf / model) |
|---|---|---|---|
| random3__164_0 | `s25__v7k22.cnf` | `s25__v7k22.model.json` | b877ab8b… / f9022781… |
| random3__164_1 | `s26__v7k22.cnf` | `s26__v7k22.model.json` | 5abee915… / a480d39a… |
| random3__164_10 | `s35__v7k22.cnf` | `s35__v7k22.model.json` | d866441c… / 951a1cba… |
| random3__164_11 | `s36__v7k22.cnf` | `s36__v7k22.model.json` | 5ba0def5… / e6247129… |
| random3__164_12 | `s37__v7k22.cnf` | `s37__v7k22.model.json` | 4cf9acdd… / 81f79bd5… |
| random3__164_13 | `s38__v7k22.cnf` | `s38__v7k22.model.json` | 5c51419d… / 03542f85… |
| random3__164_14 | `s39__v7k22.cnf` | `s39__v7k22.model.json` | 2265377b… / f9649fc9… |
| random3__164_16 | `s41__v7k22.cnf` | `s41__v7k22.model.json` | b4ae0ffd… / e9c5480b… |
| random3__164_17 | `s42__v7k22.cnf` | `s42__v7k22.model.json` | 43d1a63e… / 6743ed4b… |
| random3__164_18 | `s43__v7k22.cnf` | `s43__v7k22.model.json` | c15f3423… / d0511ebd… |
| random3__164_19 | `s44__v7k22.cnf` | `s44__v7k22.model.json` | f0bd84ae… / 386976ef… |
| random3__164_2 | `s27__v7k22.cnf` | `s27__v7k22.model.json` | 6bfb3b0f… / 1abb3e8c… |
| random3__164_20 | `s45__v7k22.cnf` | `s45__v7k22.model.json` | 344dc991… / 9bb07483… |
| random3__164_21 | `s46__v7k22.cnf` | `s46__v7k22.model.json` | 3052fe93… / 16d3bd9b… |
| random3__164_22 | `s47__v7k22.cnf` | `s47__v7k22.model.json` | f952a804… / ab795b6b… |
| random3__164_23 | `s48__v7k22.cnf` | `s48__v7k22.model.json` | 2e0cd2cb… / 906dd33c… |
| random3__164_24 | `s49__v7k22.cnf` | `s49__v7k22.model.json` | 76766055… / b591752e… |
| random3__164_3 | `s28__v7k22.cnf` | `s28__v7k22.model.json` | b4a2ff65… / f61e2af9… |
| random3__164_4 | `s29__v7k22.cnf` | `s29__v7k22.model.json` | d9bb158a… / aba092b2… |
| random3__164_5 | `s30__v7k22.cnf` | `s30__v7k22.model.json` | 2d3dae8a… / c5d77ae4… |
| random3__164_6 | `s31__v7k22.cnf` | `s31__v7k22.model.json` | 3cc555b3… / 5dae8024… |
| random3__164_7 | `s32__v7k22.cnf` | `s32__v7k22.model.json` | a4975dcc… / aa75787f… |
| random3__164_8 | `s33__v7k22.cnf` | `s33__v7k22.model.json` | 66566638… / 0c4543f0… |
| random3__164_9 | `s34__v7k22.cnf` | `s34__v7k22.model.json` | 2b3969a9… / a97be150… |
| random3__200_10 | `s10__v7k22.cnf` | `s10__v7k22.model.json` | 541ca4d7… / 890f47e5… |
| random3__200_13 | `s13__v7k22.cnf` | `s13__v7k22.model.json` | 064357be… / 2a9849aa… |
| random3__200_14 | `s14__v7k22.cnf` | `s14__v7k22.model.json` | 34a5755c… / e02ade27… |
| random3__200_16 | `s16__v7k22.cnf` | `s16__v7k22.model.json` | f6723de8… / 694b4701… |
| random3__200_17 | `s17__v7k22.cnf` | `s17__v7k22.model.json` | 0e2e0625… / 6f64f681… |
| random3__200_18 | `s18__v7k22.cnf` | `s18__v7k22.model.json` | c819e79a… / 02dfaec7… |
| random3__200_19 | `s19__v7k22.cnf` | `s19__v7k22.model.json` | a94bf02d… / 404a000c… |
| random3__200_21 | `s21__v7k22.cnf` | `s21__v7k22.model.json` | d367e53b… / 51bcfff1… |
| random3__200_23 | `s23__v7k22.cnf` | `s23__v7k22.model.json` | 0fa62bfc… / a0ad476c… |
| random3__200_3 | `s03__v7k22.cnf` | `s03__v7k22.model.json` | a30a2078… / c3392e03… |
| random3__200_4 | `s04__v7k22.cnf` | `s04__v7k22.model.json` | 62c91504… / e401097d… |
| random3__200_8 | `s08__v7k22.cnf` | `s08__v7k22.model.json` | fca42fc9… / f67510c8… |
| random3__200_9 | `s09__v7k22.cnf` | `s09__v7k22.model.json` | 46049758… / 117b6a78… |

### G22-04 `k2013-objects.tar.gz` (29 UNSAT; members are named by their full digest)

| Original | cnf | cert.json | rup |
|---|---|---|---|
| 125b45fb32b97a01… | `125b45fb32b9…` | `7afe28ad5e84…` | `3db3b5385ac5…` |
| 237483872c26dc67… | `237483872c26…` | `b039a6e524cb…` | — |
| 31e25534363a7834… | `31e25534363a…` | `27a63d7c6efe…` | `f39b5f307f0d…` |
| 3b456fee35ccb058… | `3b456fee35cc…` | `09a6e0920886…` | — |
| 3e5bef805eb692a6… | `3e5bef805eb6…` | `571817181131…` | — |
| 4521d1be2197375f… | `4521d1be2197…` | `ff64eab5cbce…` | — |
| 460c688a68f098e7… | `460c688a68f0…` | `06018487d799…` | — |
| 48fcfbd5dd1dd5ef… | `48fcfbd5dd1d…` | `e1420389bcb5…` | — |
| 4f82d1f12ce3c138… | `4f82d1f12ce3…` | `14f666540412…` | — |
| 4fbf1d9c4a66c4a8… | `4fbf1d9c4a66…` | `09f1e58e2517…` | `fd0f0e4b3da6…` |
| 55935dea72a4d565… | `55935dea72a4…` | `94091eb7c057…` | — |
| 63ac42da29bf4635… | `63ac42da29bf…` | `6b2d41a75f58…` | `b94447771907…` |
| 733e056322f5b954… | `733e056322f5…` | `ebd2f68e74be…` | — |
| 7e18afe8f42e3f3b… | `7e18afe8f42e…` | `abe165a6de1e…` | — |
| 82c745f119c76228… | `82c745f119c7…` | `5af20540a002…` | — |
| 830d8bb09c9f53f2… | `830d8bb09c9f…` | `9655a025a74d…` | `754facbdfe4e…` |
| 890eb7595ac96fdb… | `890eb7595ac9…` | `fabe1e2f7ba7…` | `b35bce777147…` |
| 894b53dafa68d64b… | `894b53dafa68…` | `770e068272aa…` | — |
| 9906a50dff84bce3… | `9906a50dff84…` | `f50824a582a6…` | `104774ab3ca3…` |
| b33ef1e10047b90f… | `b33ef1e10047…` | `1b8ce80353bd…` | `bd23754416cc…` |
| bc7181308640ee08… | `bc7181308640…` | `d961bfbb6122…` | — |
| c2282803ce3bad87… | `c2282803ce3b…` | `c89e680723d4…` | `7f30ed6593d1…` |
| cab445f05e63fbee… | `cab445f05e63…` | `29d5d28110a3…` | — |
| ccebc2b3c1e5b026… | `ccebc2b3c1e5…` | `9018146b7242…` | — |
| d376dba225195ebc… | `d376dba22519…` | `3c09d075e346…` | — |
| d69c9d9f2ccc392d… | `d69c9d9f2ccc…` | `ddee4af5f806…` | `25952d84beaa…` |
| d9af9596baf539ae… | `d9af9596baf5…` | `ec60eec85057…` | `511f42c8268e…` |
| eeb7ee4bbdd10484… | `eeb7ee4bbdd1…` | `78a74cf8e372…` | `a0f87e920218…` |
| f4e49c6374597e81… | `f4e49c637459…` | `da29d3a72a62…` | — |

The full 64-hex digests and member paths are in `recovery.json`.

## Limits

- This is a list for byte recovery. Acceptance still rests on the recorded replays; restored bytes would be rechecked by the unchanged checkers.
- Only these two omissions were examined. The other 30 files with an answer loss (B25-07) are not covered here.
- The aliases protect nothing against loss of the deposit itself, because they live in the same file.

Reproduce from the repository root: `python3 -m experiments.claude_c25_03_largest_losses`.
