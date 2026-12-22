# K22-08 · The strict proof resolver beyond tar basenames

Opus (Claude Opus 5.5), 2026-12-22. Base `924b5ec20`. Inert fixtures in a temporary directory, plus the nine stored tar links read as they are. No verifier or solver ran.

```sh
python3 -m experiments.claude_k22_08_resolver_fixtures     # about 2 s; a rerun is byte-identical
```

Output: [`fixtures.json`](../../experiments/results/k22-08-resolver-fixtures/fixtures.json), sha256 `542c9ee6…`.

## What J22-02's resolver assumes

J22-02's `resolve_strict` is unchanged here and imported for comparison. It makes five assumptions:
1. It recognises the container by its file name: only `.zip` is special. A zip member therefore falls through to the plain-file route, which looks for files next to the zip.
2. It matches the proof by basename anywhere in the archive.
3. It counts members of every type, including symlinks, hard links and directories.
4. On the name route it looks for `<proof>` only, never `<proof>.gz`.
5. It reads manifests only for digest-named bundles.

## A stricter resolver

`resolve_k22` is a separate function:

| Aspect | Rule |
|---|---|
| Container | tar or zip, recognised from the bytes; a tar may be wrapped in gzip, bz2 or xz |
| Candidates | only the member at the normalised path `dirname(witness member)/proof` (posix `normpath`, `./` removed) or that path + `.gz`. Same-basename members elsewhere are listed and never chosen. |
| Rejected outcomes | missing · only elsewhere · duplicate path (two members normalise to one path) · nonregular member (symlink, hard link, directory, device) · loose and gzip copies · ambiguous manifest · manifest conflict (a manifest digest for the proof name differs from the chosen bytes or names no member) · unreadable |
| Resolved outcome | `unique`, marked **bound** when a manifest digest confirms the bytes and **unbound** otherwise |
| Plain files | `<dir>/<proof>` and `<dir>/<proof>.gz` among the tracked files, with manifests next to the witness binding or conflicting as above |

## Fixtures

Each archive fixture was built in stored and in reversed member order, and every fixture was resolved under `PYTHONHASHSEED` 0 and 1. **All 19 fixtures gave the expected `resolve_k22` outcome. Both resolvers were constant across orders and seeds.**

| Fixture | `resolve_k22` | J22-02 `resolve_strict` |
|---|---|---|
| zip: proof beside the witness | unique (unbound) | **missing** (zip treated as a plain file) |
| zip: proof only as a loose file next to the zip | missing | **unique: picks the loose `w.rup` outside the archive** |
| zip: duplicate member name `w.rup` | duplicate path | missing |
| tar: `w.rup` and `./w.rup` | duplicate path | multiple basenames (rejected) |
| tar: `a/w.rup` and `a//w.rup` | duplicate path | multiple basenames (rejected) |
| tar: `w.rup` is a symlink to `x.rup` | nonregular member | **unique: picks the symlink member** |
| tar: `w.rup` is a hard link | nonregular member | **unique: picks the link member** |
| tar: `w.rup` is a directory | nonregular member | **unique: picks the directory** |
| tar: proof only in an unrelated directory (`a/` witness, `b/w.rup`) | only elsewhere | **unique: picks `b/w.rup`** |
| tar: `w.rup` and `w.rup.gz` both beside | loose and gzip copies | **unique: picks `w.rup`, ignores the `.gz`** |
| tar: only `w.rup.gz` beside | unique (unbound) | **missing** |
| tar: name route, manifest digest differs from the member | manifest conflict | **unique: manifest ignored** |
| tar: name route, manifest digest matches | unique (**bound**) | unique |
| tar: digest-named bundle, two manifests disagree | ambiguous manifest | ambiguous manifest |
| tar: digest-named bundle, manifest digest absent from the members | manifest conflict | missing |
| tar: digest-named bundle, one name listed twice with one digest | unique (bound) | unique |
| plain: unrelated loose sibling `w.rup`, no manifest | unique (**unbound**) | **unique** |
| plain: loose sibling, manifest digest differs | manifest conflict | **unique: manifest ignored** |
| plain: `w.rup` and `w.rup.gz` both | loose and gzip copies | multiple basenames (rejected) |

**Ambiguous choices by J22-02: 9.** These are the bold "unique" rows. In 8 of them `resolve_k22` rejects, because the pick lies outside the archive, is nonregular, lies in another directory, ignores a `.gz` copy, or ignores a conflicting manifest. In the ninth, the unrelated plain sibling with no manifest, both resolve, but `resolve_k22` marks the choice **unbound**. No stored field ties a loose `w.rup` to the certificate: `oracle-cert-1` carries no proof digest.

**Proofs J22-02 misses: 2.** These are the zip member beside its witness and the `.gz` proof alone. J22-02 also reports a zip with a duplicate `w.rup` as `missing`, not as a duplicate.

## The nine checked tar links

The nine proof references of I22-02's ledger were resolved by both resolvers under both seeds. **All 9 are preserved:** both return `unique` and the ledger member, and the member's bytes hash to the ledger digest.

| Archive | References | `resolve_k22` binding |
|---|---:|---|
| `g22-11-aj5-replication/bundles.tar.gz` (digest-named, manifest route) | 3 | **bound**: the manifest digest equals the member bytes |
| `cnf-opus-dec16-noon/paired-evidence.tar.gz` | 4 | unbound: no manifest names the proof |
| `cnf-opus-dec16-review/ripple-replays.tar.gz` | 2 | unbound |

The six unbound links resolve uniquely by path, beside their witness. Only the ledger digest that I22-02 recorded from the member itself confirms their bytes.

## Limits

- **J22-02 and the ledger unchanged.** `resolve_k22` is offered for future use. No stored resolution was changed.
- **Content checked only against manifests.** "Bound" requires a manifest digest. The certificate format carries no proof digest, so a unique-by-path proof can still be the wrong file without a manifest.
- **Archives not under test.** Device and FIFO members, zip directory entries named like the proof, and archives nested inside archives were not tested.
