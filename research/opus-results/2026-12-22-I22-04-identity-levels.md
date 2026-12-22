# I22-04 · X253 evidence overlap at three levels of identity

Opus (Claude Opus 5.5), 2026-12-22. Base `1c0b9bb97`. Stored files only; no solver calls, no replays.

```sh
python3 -m experiments.claude_i22_04_identity_levels     # ~6 s
```

Output: [`levels.json`](../../experiments/results/i22-04-identity-levels/levels.json).

## Inputs and levels

**Collections.** The records come from four places:

- **Three archives:** dec16-noon `paired-evidence.tar.gz`, dec16-review `ripple-replays.tar.gz` and G22-11 `bundles.tar.gz`. These give 80, 8 and 4 records, one per H22-04 candidate. They are re-derived from the archive bytes with I22-02's `derive()`.
- **The raw RUP checks:** the 12 `proofs/<id>.cnf` + `.rup.gz` in dec16-noon. These files are hashed here and match `proof-audit.jsonl`.

Every source digest equals the manifest's original digest.

**Levels.** All identities are full sha256 digests; file names never enter them.

- **Original CNF:** the source bytes.
- **Main witness:** the witness JSON (`model.json` / `cert.json`). For a raw check it is the decompressed proof, since that has no wrapper.
- **Full role set:** `{role: digest}` over cnf, witness and proof (when present). For a raw check the roles are cnf and proof.
- **Proof bytes:** compared separately (a bundled `.rup` vs a raw proof).

## Counts

| Level | noon | ripple | G22-11 | raw | Union (bundles) | Union (all) |
|---|---:|---:|---:|---:|---:|---:|
| Records | 80 | 8 | 4 | 12 | 92 | 104 |
| Original CNFs | 39 | 4 | 4 | 12 | 46 | 54 |
| Main witnesses | 42 | 8 | 4 | 12 | 53 | 65 |
| Full role sets | 42 | 8 | 4 | 12 | 53 | 65 |
| Proof bytes | 1 | 2 | 3 | 12 | 6 | 15 |

Pairwise overlaps (all others 0):

| Pair | CNFs | Witnesses | Role sets | Proof bytes |
|---|---:|---:|---:|---:|
| noon & G22-11 | 1 (`random3__200_0`) | 1 | 1 | 0 |
| G22-11 & raw | 3 (`random3__164_15`, `_200_22`, `_200_24`) | 0 | 0 | 3 |
| noon & raw | 1 (`random3__200_12`) | 0 | 0 | 0 |

- **noon:** 80 records collapse to 42 witnesses. For 38 SAT sources, both arms (`v7k22`, `v7k23`) stored byte-identical models. `random3__200_12` contributes 4.
- **Inputs with more than one distinct witness:** 8.
  - The 4 ripple adder inputs, each with a `v7j` and a `v7k23` witness. For the UNSAT pair these are a `cert-1` + RUP and a `cert-11`.
  - The three G22-11/raw overlaps: a bundled certificate plus the raw proof, with identical proof bytes.
  - `random3__200_12`, which has 5.
- **Main witness and role set give the same counts.** Within each input, a differing witness always means a differing role set, and no two records share a witness with different sources or proofs.

## The two named inputs

**`random3__200_0`** (original `66984206b827ef5039a3c04d85b1af98d99244b7f4f1a91120b11f3bf9b4d260`) has three records, all with the same SAT model:

| Collection | Member | Witness |
|---|---|---|
| noon | `s00__v7k22.model.json` | `b4bec8b750fd9dc951d1020e53556bf09a37a48bc13ed0cce116a17cc198ec73` |
| noon | `s00__v7k23.model.json` | same |
| G22-11 | digest-named member | same |

That makes 1 CNF, 1 witness and 1 role set. It is the single noon/G22-11 overlap at every level.

**`random3__200_12`** (original `582c546812ff58b49745dbc86afdb5af7a36a1a425a8aa73fbaf42e92e3f3d6a`) has five records:

| Collection | Member | Witness | Proof |
|---|---|---|---|
| noon | `s12__v7k23.cert.json` | `72d464e150a3d4c15f3ee64857f728c72e7f91eebe2460a1147969ee9e9175a8` | `42f049ec7983c4e76625b9677841d90cbbfebbbededb9feb6b8978627c17e731` |
| noon | `s12_r0__v7k23.cert.json` | `d40e03f9647796b736a9d4fe23d91cd64e9185d1e7b8604994424f9d509ad762` | same |
| noon | `s12_r1__v7k23.cert.json` | `75cd50865ad9d7f846d3345d53df89520fd1d7624f80eb1850dc79c34329c31c` | same |
| noon | `s12_r2__v7k23.cert.json` | `3abeef12af1d4159ce68ca7ee3f298775c0fda7a4ca543aa151a8f31635b049e` | same |
| raw | `random3__200_12.rup.gz` | — | `995e7b26f9ff699fe882c689abdb0589d5cc024e431f22d0c1935d8b99bcd7b4` (12,085 lines) |

- **The four noon certificates** differ only in their `proof` field, the file name `s12[_rN]__v7k23.rup`. Every other field is equal, and the four proof members are byte-identical. So 4 witnesses and 4 role sets come from one proof under four names.
- **The raw check** uses a different proof of the same UNSAT verdict.
- **Totals for this input:** 1 CNF, 5 witnesses, 5 role sets and 2 distinct proofs.

## Tests on copies

Temporary archive copies were used; the original files are untouched.

- **Duplicate records.** A copy of paired-evidence adds `s25__v7k22.model.json` and its `.cnf` again under `_dup` names. Records go from 80 to 81. Distinct CNFs, witnesses and role sets stay at 39 / 42 / 42, with no binding failures. **Pass.**
- **Swapped filenames.** A copy exchanges the names `s25__v7k22.model.json` ↔ `s26__v7k22.model.json`. **Pass:**
  - The digest sets of witnesses and sources are unchanged.
  - Attribution by name changes for exactly those two members.
  - The binding check flags both: the witness's `cnf_sha256` must equal the source beside it and the manifest digest.

  Name-based counting would silently misattribute the two witnesses; digest-based counting does not.

## Limits

- **Scope:** the selection is H22-04's reviewed candidate list plus the 12 saved raw proofs. The boundaries are those of the H22-04 scan; see I22-07.
- **Counts only:** these are identity counts and give no timing or producer credit.
