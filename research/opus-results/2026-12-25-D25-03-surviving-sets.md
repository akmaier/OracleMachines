# D25-03 — The two surviving selected sets, and two inputs that survive through other sets

Task (todo.md D25-03): for 02894 and 4779d39ea2f2b052, identify each surviving copy in the 41 deposits, and check the recorded answer from another copy with the existing verifier. Then resolve the two additional inputs that survive only with a different set, or give a counterexample.

Script: `experiments/claude_d25_03_surviving_sets.py`, base `4bbcdf376`. Output: `experiments/results/d25-03-surviving-sets/surviving.json` (sha256 `c200cbfe…`, identical on rerun; about 20 s per run).

Inputs:

- The checked sets and their contents come from the unchanged Dec 25 morning-review module. Its output must equal its pinned `audit.json`.
- The alternative sets' checkers are those recorded in the Dec 25 early review's `checked_alternatives`.
- The four ids must equal D25-01's export survivors (asserted).

Method:

- Every copy was re-read from its deposit and hashed against the role digest.
- Replays ran the unchanged checker as the receipts did, in a temporary directory: `python3 -I verifier/<checker> w.<witness>`, with the proof under the name the certificate gives.

## The two selected sets that survive every single omission

| Original | Roles | Copies in the export | Copy replayed | Checker | Result |
|---|---|---|---|---|---|
| 02894 (UNSAT) | cnf `afe6b19c…`, cert.json `a5f2d103…` | G22-02 `successes.tar.gz` (the manifest location) and G22-02 `leftovers.tar.gz`, each holding both roles as members named by digest | **leftovers** | `verify_certificate_v11.py` | `ACCEPT` |
| 4779d39ea2f2b052 (SAT) | cnf `4779d39e…`, model.json `f551d1e1…` | E21-01 `k20-21.tar.gz` (the manifest location) and D21-01 `objects.tar.gz` | **D21-01** | `verify_model.py` | `{"total": 1, "failed": 0}` |

- **Each original has one checked set.** Both roles of that set have exactly two copies, in two different export deposits. Omitting either deposit leaves the other complete, so the selected set survives every one of the 41 single omissions.
- **Both copies were replayed.** The manifest locations were also replayed and accepted, so each answer passes from both copies.
- **Limit.** Both copies of 02894 are in G22-02. Losing two files would lose this answer; one file is not enough.

## The two inputs that survive only through another set

992c071e4b8fe218 and a2e7b37318bada8d (both UNSAT, run T19-24-R19-08) have the same shape. Each has four checked sets that share one cnf and one RUP proof; the sets differ only in the certificate.

| Original | Shared cnf / rup copies | Certificates | Where |
|---|---|---|---|
| 992c071e… | cnf `992c071e…` and rup `7e133426…`, each in both D21-01 and E21-01 k20-21 | `1af6505e…` **(selected)**, `6e9b68e8…`, `d171a0bb…` | k20-21 only |
| | | `8c95fcfd…` (alternative, Dec 25 early review) | D21-01 only |
| a2e7b373… | cnf `a2e7b373…` and rup `ef9ffc61…`, each in both | `e2cf3277…` **(selected)**, `1ad82a09…`, `fd32965f…` | k20-21 only |
| | | `6506c192…` (alternative) | D21-01 only |

**Why the selected set does not survive.** Its certificate is held only by k20-21, so omitting k20-21 removes it.

**Why the original survives.** The two deposits that hold any of its roles were each omitted, and a set rebuilt from the other deposit only was replayed:

| Original | Omitted | Sets still complete | Set replayed (read from the remaining deposit only) | Result |
|---|---|---:|---|---|
| 992c071e… | D21-01 | 3 | selected, cert `1af6505e…`, all roles from k20-21 | `ACCEPT` (v11) |
| 992c071e… | E21-01 k20-21 | 1 | alternative, cert `8c95fcfd…`, all roles from D21-01 | `ACCEPT` (v11) |
| a2e7b373… | D21-01 | 3 | selected, cert `e2cf3277…`, all roles from k20-21 | `ACCEPT` (v11) |
| a2e7b373… | E21-01 k20-21 | 1 | alternative, cert `6506c192…`, all roles from D21-01 | `ACCEPT` (v11) |

Each of these four originals depends on a pair of deposits. For each original, 39 of the 41 single omissions leave both deposits in its pair present. The pair for 02894 differs from the pair for the other three originals.

**No counterexample.** For all four originals, every one of the 41 single omissions leaves at least one complete checked set. The script asserts this for each omission. The four originals can be lost only by a double omission: both G22-02 files for 02894, or both D21-01 and k20-21 for the other three.

## Controls

| Control | Output | Result |
|---|---|---|
| Swapped source: 992c071e…'s D21-01 certificate with the cnf of a2e7b373… | `REJECT: cnf hash mismatch` | not accepted |
| Absent role: the same set without its proof file | `FileNotFoundError … '992c071e4b8fe218.rup'` | unavailable |

## Limits

- **Two certificates per input were not replayed.** In k20-21, 992c071e… has two further certificates (`6e9b68e8…`, `d171a0bb…`) and a2e7b373… has two (`1ad82a09…`, `fd32965f…`). This task replayed neither pair. They were accepted by the earlier replays the morning review counts. Neither is needed for single-omission survival.
- **Earlier record kept.** The alternative certificates' acceptance here repeats the Dec 25 early review's record. That record lists the same `survives_when_omitted: k20-21`.

Reproduce from the repository root: `python3 -m experiments.claude_d25_03_surviving_sets`.
