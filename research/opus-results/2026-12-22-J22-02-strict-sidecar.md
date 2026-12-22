# J22-02 · Ambiguous companion proof names as an explicit outcome

Opus (Claude Opus 5.5), 2026-12-22. Base `cc31ce9be`. Fixtures and the stored archives only: no repository rescan, no solver.

```sh
python3 -m experiments.claude_j22_02_strict_sidecar     # about 2 s; a rerun is byte-identical
```

Output: [`strict.json`](../../experiments/results/j22-02-strict-sidecar/strict.json), sha256 `963e9543…`.

This adds a separate resolver, `resolve_strict` in [`claude_j22_02_strict_sidecar.py`](../../experiments/claude_j22_02_strict_sidecar.py). H22-04's `resolve_sidecar` and I22-07 are unchanged; the old resolver is imported only for comparison.

## Outcomes

`resolve_strict` follows the same three routes as `resolve_sidecar`:
- an archive member by name;
- an archive member by manifest digest, for digest-named bundles;
- a tracked file next to an uncompressed witness.

It never chooses among candidates.

| Outcome | When | Resolves? |
|---|---|---|
| no proof named | the witness names no companion file | n/a |
| missing | no candidate | no |
| **unique** | exactly one candidate: one full name, occurring once | **yes** |
| **multiple basenames** | several distinct full names share the basename, or both `<name>` and `<name>.gz` are tracked | rejected |
| **duplicate full name** | the single matching full name occurs more than once in the archive | rejected |
| **ambiguous manifest** | the manifests next to a digest-named archive give the name different digests | rejected |
| unreadable | the archive cannot be listed | no |

H22-04's resolver differs in each rejected case:

| Case | What H22-04 does |
|---|---|
| Multiple basenames | Takes the first basename match from an unordered set, so the pick depends on hash seed and member order. |
| Duplicate full name | Returns the name. Extraction by name then yields one of the copies without notice. |
| Ambiguous manifest | Keeps the first manifest entry (`setdefault`). |
| Plain-file route | Takes the last of `<name>` and `<name>.gz` that is tracked. |

## Fixtures: two member orders, hash seeds 0–5

Each archive fixture was built twice: once in stored member order and once in reversed order. The whole set was resolved in six subprocesses with `PYTHONHASHSEED` = 0…5, by both resolvers. In total that is 15 fixture witnesses × 2 orders × 6 seeds.

| Fixture | Strict outcome | Strict pick | H22-04 picks (stored / reversed order, over 6 seeds) |
|---|---|---|---|
| `a/w.cert.json` + `a/w.rup` | unique | `a/w.rup` | `a/w.rup` always |
| `a/w.cert.json`, no proof | missing | none | none |
| **I22-07's fixture** (`a/` and `b/` each with `w.cert.json` + `w.rup`), witness `a/…` | **multiple basenames** | none | `a/w.rup` 3 / 3, `b/w.rup` 3 / 3 |
| same, witness `b/…` | multiple basenames | none | `a/w.rup` 3 / 3, `b/w.rup` 3 / 3 |
| proof named `sub/../w.rup`, with `a/w.rup` and `b/w.rup` | multiple basenames | none | `a/w.rup` 3 / 2, `b/w.rup` 3 / 4 |
| `w.rup` twice, different bytes | duplicate full name | none | `w.rup` |
| `w.rup` twice, equal bytes | duplicate full name | none | `w.rup` |
| digest-named bundle, manifest `w.rup → hA` | unique | member `hA` | member `hA` |
| digest-named bundle, manifest `w.rup → hA` and `x/w.rup → hB` | **ambiguous manifest** | none | member `hA` (first entry) |
| digest-named bundle, member `hA` present twice | duplicate full name | none | member `hA` |
| plain: `w.rup` only / `w.rup.gz` only | unique | that file | that file |
| plain: `w.rup` and `w.rup.gz` both tracked | multiple basenames | none | `w.rup.gz` |
| plain: neither | missing | none | none |
| model witness (no proof) | no proof named | none | none |

Results:
- **15/15 strict outcomes as expected.** They are identical across all six seeds and both orders.
- **The 8 ambiguous cases are all rejected without a pick.** H22-04's resolver picks a file in all 8.
- **Its pick moves on the I22-07 fixture.** For both certificates it chose `a/w.rup` under some seeds and `b/w.rup` under others, in either member order. This reproduces the review's observation (seeds 0, 2, 5 versus 1, 3, 4) as a distribution over seeds.

## The nine proof references in the three X253 archives

These are the I22-02 ledger records that name a proof. Each was resolved by both resolvers under every seed.

| Archive | References | Route |
|---|---:|---|
| `cnf-opus-dec16-review/ripple-replays.tar.gz` | 2 | member by name |
| `cnf-opus-dec16-noon/paired-evidence.tar.gz` | 4 | member by name |
| `g22-11-aj5-replication/bundles.tar.gz` | 3 | member by manifest digest |

All nine references are preserved:
- the strict result is `unique` under every seed;
- the member is the ledger's `proof_member`, the same one the old resolver picks;
- the member's bytes hash to the ledger's `proof_sha256`.

The three manifest-route names (`unsat_valid.rup`, `random3__200_22.rup`, `random3__200_24.rup`) each have exactly one digest across the manifests next to the bundle.

## Limits

- **Routes.** Only the three routes of H22-04 are covered.
  - A zip member is still looked for next to the zip, exactly as in H22-04. No in-zip route was added.
  - `<name>` and `<name>.gz` are treated as two candidates even when they decompress to the same bytes.
- **No directory resolution.** A proof name is matched by basename, as before. The resolver does not prefer the certificate's own directory, so `a/w.cert.json` with `a/w.rup` and `b/w.rup` is rejected rather than resolved.
- **Scope of the check.** The repository was not rescanned. Only the fixtures and the nine ledger references were resolved.
