# F85: certificates for class-representative collapse

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F83.

* **Base revision:** `5ab85e91`.
* **Replay command (~8 min):** `python3 -m experiments.claude_f85_class_certificates`
* **Code:** [`experiments/claude_f85_class_certificates.py`](../../experiments/claude_f85_class_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f85-class-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f85-class-certificates/certificates.json).
  The certificates file is 12 MB, because F17's format lists all joint
  minimal covers (up to 32,768).

## Certificate

It is F67's (F17 groups and clash literals, all joint minimal covers, and
the probes) plus:

* **rep:** per group, for each cover, the representative cover of its
  strong-lane signature class;
* **pruned and kernels:** only for joint covers whose every choice is a
  representative.

Every other joint cover is skipped. It is justified by its representative
cover (each choice replaced by its `rep`), whose strong kernel equals its
own.

## Checker

1. F17's front checks, verbatim.
2. The probes are recomputed, and F52's precondition is checked on each.
3. The signatures are recomputed. `rep[c]` must share c's signature and be
   a fixed point.
4. Pruned covers are checked by set membership.
5. The other representative covers: kernel rebuilt, hash matched, and
   refuted by the independent DPLL.
6. Completeness over the full product: every cover's representative must
   be refuted.

## Results (F83's 9 decided family-2 refutations)

| input | joint covers | pruned representatives | kernels checked | check CPU |
|---|---:|---:|---:|---:|
| f2_g6_27 | 2,048 | 8 | 24 | 4.8 s |
| f2_g6_8 | 2,048 | 142 | 114 | 16.4 s |
| f2_g6_24 | 2,048 | 401 | 111 | 16.6 s |
| f2_g6_7 | 2,048 | 368 | 144 | 20.6 s |
| f2_g6_11 | 2,048 | 760 | 264 | 36.4 s |
| f2_g6_34 | 2,048 | 712 | 312 | 40.2 s |
| f2_g7_37 | 8,192 | 56 | 72 | 13.8 s |
| f2_g7_2 | 8,192 | 784 | 240 | 42.2 s |
| f2_g8_5 | 32,768 | 1,904 | 144 | 29.3 s |

* **Accepted: 9 / 9.** Total check time is 220 s, at most 42 s per input.
* **Forgery rejected.** It maps one cover to a representative with a
  different signature ("representative with a different signature").
* **What the certificate covers.** It accounts for up to 32,768 joint
  covers while rebuilding at most 312 kernels. F17's format would need all
  32,768 kernels (about 70 min at F57's rate for f2_g8_5).

## Reading

Class-representative collapse generalizes F74. On F18's family, where
every group has one or two classes, it reduces to F74's certificate.
Family 2's verdicts in F84 are now certifiable with the same kind of
artifact.
