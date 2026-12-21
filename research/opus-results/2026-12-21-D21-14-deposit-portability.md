# D21-14: portability of the D21-01 and D21-05 deposits

Written by Opus (Claude Opus 5.5) for todo.md task D21-14. Base `e2faa4ef3`. Module `experiments/claude_d21_14_deposit_portability.py`; results in `experiments/results/d21-14-deposit-portability/run.json`. All fixtures are built in memory, and nothing is extracted to disk.

## The check, before any file is materialised

`check(bundle, expected)` reads only headers until every structural test has passed. The tests:

- the bundle digest equals the one in its manifest / index;
- the gzip header has no file name and mtime 0;
- every member is a regular file, so no link, hardlink, directory or device;
- every name is safe: a bare 64-hex digest, with no absolute path, no `..` and no separator;
- no member is repeated;
- the members are in sorted order;
- every header is normalised: mode 0644, uid / gid 0, empty owner names, mtime 0;
- the member set equals the expected set exactly, with no unexpected and no missing object;
- each size matches.

Only after all of that does it read the bytes, in memory, and hash each one against its name.

## The two deposits

| Deposit | Accepted | Members | Member bytes | Bundle bytes | Rebuilt byte-identically from its members |
|---|---|---:|---:|---:|---|
| D21-01 (`d21-01-deposit/objects.tar.gz`, against `manifest.json`) | yes | 42 | 42,287,939 | 8,214,439 | yes |
| D21-05 (`d21-05-y2018-deposit/objects.tar.gz`, against `index.json`) | yes | 448 | 30,372,171 | 6,633,467 | yes |

"Rebuilt byte-identically" means that re-packing the members in the same normalised way reproduces the bundle's exact bytes. Member order, sizes, names and digests are therefore deterministic.

## Negative fixtures

Each fixture was built in memory from two real D21-01 members:

| Fixture | Rejected | Reason given |
|---|---|---|
| baseline (two real members) | accepted (as expected) | – |
| duplicate member | yes | repeated member |
| absolute path `/<digest>` | yes | unsafe path |
| parent path `../<digest>` | yes | unsafe path |
| nested path `x/<digest>` | yes | unsafe path |
| symlink member (to `/etc/passwd`) | yes | link member |
| hardlink member | yes | link member |
| directory member | yes | non-regular member |
| unexpected extra object | yes | unexpected object(s) |
| missing object | yes | missing object(s) |
| size differs from the manifest | yes | size mismatch |
| content does not hash to its name | yes | content does not hash to its name |
| unsorted order | yes | members not in sorted order |
| non-zero member mtime | yes | unnormalised header |
| non-default mode (0755) | yes | unnormalised header |
| gzip header with a name | yes | gzip header carries a file name |
| gzip header with a time | yes | gzip header carries a time |

All 17 behave as expected. All 16 rejections happen before any byte is written to disk, and only the content-hash test reads member bytes.

## Reproduce

```sh
python3 -m experiments.claude_d21_14_deposit_portability
```
