# J22-04 · Direct and manifest-dependent receipt identities

Opus (Claude Opus 5.5), 2026-12-22. Base `704088fee`. Records, git history and disposable copies: no solver run, no regeneration.

```sh
python3 -m experiments.claude_j22_04_receipt_binding     # about 80 s (two disposable I22-08 runs); a rerun is byte-identical
```

Output: [`binding.json`](../../experiments/results/j22-04-receipt-binding/binding.json), sha256 `902b8b04…`.

## Direct versus manifest-dependent

| Ledger | Rows | Receipt fields besides the arms | Identity |
|---|---:|---|---|
| X255 grid run 1 | 94 | `set`, `id`, `truth`, `run` | **manifest-dependent** |
| X255 | 278 | same | manifest-dependent |
| X259 | 330 | same | manifest-dependent |
| X260 | 276 | same | manifest-dependent |
| W6 X255 / X260 | 3,500 / 3,500 | `bytes_sha256` in every row | **direct** |

No panel receipt carries a digest, a source path or the manifest it came from. Every panel digest is therefore a lookup.

The lookup re-implements I22-08's rule:
- take every tracked `run.jsonl` under `experiments/results/<set>-*`;
- keep the ones whose wphp id list (for x246, the `enc_k_n` list) equals the ledger's first-row ids;
- a key resolves only if every matching manifest gives it the same digest.

All 270 keys of each ledger resolve, 90 for grid run 1. Every digest agrees with I22-08's map.

## Commands, code and paths

### Commands

| Ledger | Documented command | Manifest arguments named | Missing |
|---|---|---|---|
| X255 grid run 1 | **none** (X255 note line 35 names the log; the reproduce block has `grid` and `pair`, but no command for run 1) | none | the whole command |
| X255 | X255 note line 116: `pair WORK X246WORK x195-heldout2=DIR ... x243-heldout11/j1=DIR` | `x195-heldout2`, `x243-heldout11/j1` | 8 elided arguments |
| X259 | X259 note line 70, same shape | same | 8 elided arguments |
| X260 | X260 note line 110, same shape | same | 8 elided arguments |

All three `pair` commands elide x202, x211, x215, x225, x228, x237, x239 and x240 with `...`. The `DIR` and `WORK` paths are scratch directories that are not tracked.

### Code

| Ledger | Freeze commit | Ledger commit | Harness chain (X240, X248, X249, own module): freeze = ledger = HEAD |
|---|---|---|---|
| X255 grid run 1 | `7c11ba504` | `7c54e37a8` | yes |
| X255 | `7c11ba504` | `7c54e37a8` | yes |
| X259 | `0a06cb167` | `7dd1982f0` | yes |
| X260 | `ad98e86aa` | `362c15c9e` | yes |

### Paths, per set

| Set | Matching manifests | How the ledger is bound to it |
|---|---|---|
| x195 | `x195-heldout2/run.jsonl` | named by the command |
| x202 … x240 (8 sets) | one each (`x202-heldout3` … `x240-heldout10`) | **set prefix and id list only** (command elided) |
| x243 | **two**: `x243-heldout11/j1` and `j3` | the command names `j1`. Today both give the same 18 digests. |
| x246 | `x246-wphp-stops/run.jsonl` | path fixed in the X248 / X255 code, used by `grid` and `pair` |

Every selected manifest has a single commit. That commit is an ancestor of each ledger commit, and the file is unchanged since.

### Conditional assertions

The identity of the bytes rests on assertions that held only under conditions the receipts do not record:

| Assertion | Condition |
|---|---|
| X240's `pair` (X248's for x246) asserts `sha256(<dir>/src/<id>.cnf) == manifest sha256` before the run | It runs only without `python -O`, and only for items the run reached. The receipts do not record that it ran. |
| The manifest bytes read at run time are the tracked bytes | The commit history supports it. Whether the working tree matched the commit is not recorded. |
| X243 rows came from `j1` | This rests only on the documented command line. The receipts' set `x243` matches `j1` and `j3` equally. |
| X255 grid run 1's items | They are bound by id list only, because no command is documented for this log. |

## Disposable test: a differing digest in an X243 manifest

The test used a minimal git copy: the harness modules, I22-08's module, X260's panel files and the tracked `run.jsonl` manifests of the panel sets. One wphp digest (`x243:wphp__sinz_4_28`, originally `2791bcdb…`) was set to `000…0`, in one X243 manifest at a time. Both this binder and I22-08's unchanged module were run on the copy.

| Altered manifest | This binder | I22-08 `digests_agree_across_matches` | I22-08 assigns |
|---|---|---|---|
| `j3` (the second) | **ambiguous** (the other 17 X243 keys still resolve) | **false** | `2791bcdb…` from `j1` |
| `j1` (the first) | **ambiguous** | **false** | **`000…0` from `j1`** |

The differing digest is detected both ways:
- this binder marks exactly the altered key as ambiguous and assigns nothing;
- I22-08 sets `digests_agree_across_matches: false` for x243 and lists x243 under `manifests_ambiguous`.

I22-08 still fills its key map from the first matching manifest in path order. When the first manifest is the altered one, its map carries the altered digest. On the real files the two X243 manifests agree, so I22-08's 270 digests are unaffected. Any reuse of its key map should check `digests_agree_across_matches` first.

## Limits

- **The bytes the harness read are not recorded.**
  - The binding shows which tracked manifest a receipt key can come from, and that the harness code would have asserted those digests.
  - It does not show that the assertion ran: assertions may have been disabled with `-O`, and the source directories (`DIR`) are scratch.
- **The elided command arguments are inferred.** They rest on the set prefix and the id list. Each of those eight sets has a single candidate manifest today.
- **Grid run 1 has no documented command.** Its harness is inferred from the module and the X255 note.
