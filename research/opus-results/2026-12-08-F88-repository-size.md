# F88: what makes the repository 37 GB

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F86.
**Analysis only. Nothing was deleted or moved.**

* **Base revision:** `43908543`.
* **Method:** `git ls-files` with file sizes, and F86's trace of the files
  F82's replay opens (Python audit hook on `open`).

## Size

| part | size |
|---|---:|
| `.git` (history) | 7.0 GB |
| tracked `experiments/results` (93,068 files) | 32.4 GB |
| · `cnf-*` directories (615 directories) | **32.28 GB** |
| · `claude-*` directories (92 directories, this session's F/A/B/R tasks) | 0.038 GB |
| · other | 0.11 GB |

**By file type:** `.json` 18.2 GB, `.gz` 12.1 GB, `.part-000N` split
archives about 2 GB.

**Largest directories** (each holds tens of files such as `cases.json`,
`checkpoint.json`, `checks.json`, `analysis.json` and logs):

| directory | size |
|---|---:|
| cnf-probe-lifetime | 1.22 GB |
| cnf-probe-binary-lazy | 1.21 GB |
| cnf-selective-width-buckets | 1.13 GB |
| cnf-guard-probe-selection | 1.01 GB |
| cnf-probe-handoff | 0.84 GB |
| cnf-whole-pool-priority | 0.83 GB |
| cnf-whole-proof-reuse | 0.80 GB |
| cnf-probe-binary-census | 0.78 GB |
| cnf-whole-affine | 0.69 GB |
| cnf-reuse-expansion | 0.67 GB |

## What the twelfth union's replays need

* **F82's certificate replay** (all 227 UNSAT verdicts) opens **219 files,
  31 MB**. That is the Python sources plus 39 result files (28 MB).
  * The largest dependency is `cnf-polarity-horn` (19.8 MB), read through
    the input chain.
  * The other 38 are `claude-*` certificate and run files and
    `cnf-one-bit-bounds`.
* **F75's frozen union.** Its trace is pending in F86, which will report
  the combined set.
* **None of the ten largest `cnf-*` directories is opened by F82.**

## Proposal for the main agent to decide

Nothing here has been done.

1. **Reviewer-minimal checkout.** Use `git clone --filter=blob:none
   --sparse` plus `git sparse-checkout set` with the traced paths. F86
   tests this, and will add the exact path list to the repository as a
   file.
2. **Archive the bulky outputs that no replay needs.** For example, move
   `cnf-*` directories whose result docs record only summaries into a
   release asset or Git LFS, keeping their `run.json` and summaries in
   the tree. Each `cnf-*` directory's owner (the main agent; these were
   committed by the user's account) should confirm which files its
   replay command needs before anything moves.
3. **New experiments.** Write bulky per-case outputs to an untracked
   directory, and commit only manifests, summaries and certificates.
   This session's `claude-*` tasks total 38 MB for about 90 tasks.
