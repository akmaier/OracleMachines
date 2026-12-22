# J22-07 · I22-05's locations as typed records

Opus (Claude Opus 5.5), 2026-12-22. Base `221c132ec`. Stored files; copies for the tests.

```sh
python3 -m experiments.claude_j22_07_typed_locations     # about 5 s; a rerun is byte-identical
```

Outputs:
- [`locations.json`](../../experiments/results/j22-07-typed-locations/locations.json), sha256 `30c7f261…`: 1,275 records.
- [`check.json`](../../experiments/results/j22-07-typed-locations/check.json), sha256 `9dbe2c5f…`: one result per record, the tests, and a comparison with the review.

I22-05's index is unchanged.

## Record format

I22-05 writes a location as a string:
- `<path>!<member>` for an archive member;
- `<path>` or `<path> (gzip)` for a file. The `(gzip)` suffix is optional.

Here each distinct (location, role digest) becomes one record. The type comes from the file's bytes, never from its name:

| Field | Meaning |
|---|---|
| `kind` | `file` or `archive member` |
| `container`, `container_size`, `container_sha256` | the tracked path and the size and sha256 of its **raw** bytes |
| `layers` | outermost first, found from the bytes (gzip magic, tar `ustar` header, zip magic): `[]`, `["gzip"]`, `["gzip", "tar"]` |
| `member` | the archive member name, or null |
| `digest` | the role digest from I22-05 |
| `digest_covers` | what the digest is computed over: raw file bytes, the gunzipped content of a gzip file, or the member content after removing all layers |
| `roles` | the role names that point to this location |
| `i22_05` | the original string, whether it carried `(gzip)`, and whether that agrees with the bytes |

## Inventory

| | Count |
|---|---:|
| Locations | **1,275** |
| Archive members (`gzip + tar`, in 12 archives) | 1,242: digest over the member content after gunzip and untar |
| Gzip files | 20: digest over the gunzipped content |
| Plain files | 13: digest over the raw bytes |
| Containers | 45 (12 archives, 33 files) |
| Gzip files **without** the `(gzip)` suffix in I22-05 | **8**, all under `cnf-opus-dec17-review/evidence/` (`*.cnf.gz`, `*.model.json.gz`, `*.cert.json.gz`) |

The 8 files without the suffix are the case the noon review handled by decompressing regardless of the suffix. In the typed records their `layers` field is `["gzip"]`. The digest is stated to cover the gunzipped content, so no rule based on the name or the suffix is needed.

## One check per location

Each container is opened once. Each location then gets:
- **a content result:** ok, missing member, duplicate member name, digest mismatch or unreadable;
- **a container result:** the raw sha256 is unchanged or changed.

These combine into one verdict:
- ok, if the content is ok and the container is unchanged;
- **recompressed (content intact)**, if the content is ok but the container changed;
- otherwise the content failure.

| Stored files | Verdict |
|---|---|
| 1,275 locations | **1,275 ok** |

The counts match the review: 1,275 locations, 12 archives and 1,242 members (`comparison.agree`).

## Tests on temporary copies

| Copy | Location tested | Verdict | Other listed locations in the same container |
|---|---|---|---|
| gzip file recompressed at level 1 | `random3__164_15.rup.gz` | **recompressed (content intact)** | none listed |
| `.tar.gz` recompressed at level 1 | a member of `g22-11-aj5-replication/bundles.tar.gz` | **recompressed (content intact)** | 10 × recompressed (content intact) |
| `.tar.gz` with that member removed | same | **missing member** | 10 × recompressed (content intact) |
| `.tar.gz` with that member's bytes altered (one byte appended) | same | **digest mismatch** | 10 × recompressed (content intact) |
| gzip file with altered content | `random3__164_15.rup.gz` | **digest mismatch** | none listed |

All five are detected as expected.

Because the container's raw digest is kept beside the content digest, a recompression can be told apart from a content change. The content digest alone cannot show a recompression. Without the raw digest, a removed or altered member also shows up only at that member's own location; the other locations in the rebuilt archive would not reveal the change.

## Limits

- **Only what I22-05 lists.** Other members of the same archives are not recorded. The zip and bare-tar layer paths are implemented but no listed location uses them.
- **Single gzip members.** A gzip file is decompressed as one stream. Multi-member gzip files are handled by Python's `gzip`, but none occur here.
