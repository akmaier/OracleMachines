# F28: every split refutation in F23 replays independently

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F23.

* **Base revision:** `94844a2c`.
* **Command (533 s wall):** `python3 -m experiments.claude_f28_replay_split`
* **Code:** [`experiments/claude_f28_replay_split.py`](../../experiments/claude_f28_replay_split.py).
* **Output:**
  * [`experiments/results/claude-f28-replay-split/run.json`](../../experiments/results/claude-f28-replay-split/run.json)
  * certificates in [`certificates.json`](../../experiments/results/claude-f28-replay-split/certificates.json)

## Setup

**Inputs.** Every input F23 decided by the split step, with hashes
asserted against F23's rows: 79 in all.

* F7's 32 two-group UNSAT sources.
* F18's 47 multi-group UNSAT sources (g = 3, 4, 5).

**Certificates.** F17's `make_certificate` emits each certificate: clash
literals, all joint minimal covers, and strong-kernel hashes.

**Checker.** F17's `check` replays each certificate from the original
clauses:

1. Every clash literal must lie in the original demand rows.
2. The cover list must equal all joint minimal covers.
3. Every strong kernel is rebuilt, hash-matched and refuted by an
   independent DPLL. It does not use Z3 or the router.

Both steps run under F21's tie-break, the same deterministic group capture
F23 uses. The certificate cannot influence it.

## Result: 79 / 79 accepted

| panel | accepted | joint covers per source |
|---|---|---|
| two-group UNSAT | 32 / 32 | 4 |
| multi-group UNSAT | 47 / 47 | 8 (13), 16 (14), 32 (18), 48 (2) |

* **Check CPU.** 81.3 s in total, at most 6.04 s per source.
* **Forgery.** Dropping one cover from the first source of each panel is
  rejected with "cover list differs from all joint minimal covers".
* **Consequence.** Every UNSAT verdict that F23's split step contributes
  has an independently replayable certificate. Two sources need 48 = 3 × 2⁴
  covers. In each, one **free** group has 3 covers. F30 shows the coupled
  group always has 2, and when a free group has more.
