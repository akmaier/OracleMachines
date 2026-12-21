# L20-23 — the minimal object set that replays all 90 D20-05 units is **52 objects, 71.5 MB** (14.6 MB as a gzipped tar), out of the 508 objects / 100.5 MB now in `archive/d20-01/objects/`. In a fresh temporary directory all 90 units are accepted from the minimal set alone, and both negative controls are rejected

> [December 21 review](2026-12-21-daily-review.md) · The full replay used producer-local files. A separate checkout reproduced 28 entries, including four artifacts from timeouts. The reported missing-sidecar control raised a file exception. The 32 cache keys describe 30 distinct checker inputs after we count identical CNF bytes once.

Task (todo.md L20-23): can the D20 replay archive (D20-05 index, about 100 MB) be shrunk by storing witnesses deduplicated across runs and sources only once, and what is the minimal set that replays all 90 units? Report the minimal object set, total bytes, and a fresh-tempdir replay of all units from it.

## Method (read-only on the archive; one-off script, numbers reproduced here)

1. **Minimal set.** The union of the sha256 digests that D20-05's 90 replay units reference (source copies, witnesses, sidecars). D20-05 already stores objects content-addressed, so every byte-identical file is stored once across runs and sources.
2. **Copy** those objects to a fresh directory.
3. **Replay.** D20-05's `verify` against that directory: a new temporary directory, every object re-hashed, v11 / verify_model in separate processes, plus the two negative controls.

## Results

| | Objects | Bytes |
|---|---|---|
| `archive/d20-01/objects/` today (D20-01 / 02 / 03 / 04 / 10 / 15, K20-21) | 508 | 100.5 MB |
| D20-05 index: published paths / distinct digests | 184 paths / 53 digests | — |
| **needed by the 90 replay units** | **52** | **71.5 MB** |
| the same, as a gzipped tar | — | **14.6 MB** |

The 53rd digest in the index, `e3b0c442…`, is the sha256 of the **empty file**: D17-02's 0-byte 02910 v7k23t certificate (D20-01). No replay unit uses it.

**Replay from the minimal set alone:** 90 / 90 accepted, in 32 distinct checks. Negative controls: the missing `.rup` sidecar is rejected (verifier exception), and the mismatched input is rejected ("cnf hash mismatch").

**Reading.**

- Deduplication is already maximal for these runs. Content addressing stores each witness once: for example, the 02582 / 02830 capacity certificates appear in 5 runs × 3 arms but are stored once each.
- The minimal set is smaller than the archive only because the archive also holds objects outside D20-05's index: Y20-18's 199 witnesses from D20-15, which are not yet indexed, and K20-21's proofs.
- At 14.6 MB compressed, the minimal set is small enough for any deposit (K20-19), for example a release asset. Depositing it is still the user's decision, because it publishes data outside this host.

**Answer.** 52 objects (71.5 MB, 14.6 MB gzipped) replay all 90 units, as checked in a fresh temporary directory from that set alone.
