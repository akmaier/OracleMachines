# X152: class proofs transported from the unrenamed sibling certify all 15 renamed k = 3 residual inputs within the 8 s shape slice (3.9–6.4 s, v4-verified on the renamed bytes)

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X152.

## Method (`experiments/claude_x152_class_proof_transport.py`; X103, X122, X54, X60, Y2 and verifier v4 unchanged)

* **Base run, once per sibling** (the base bytes of the same mix, k and n), using X122's pipeline:
  * holes, then X103's full canonical ordering (forced even when the split test does not fire, so that the forms are canonical);
  * classes by `canon_signed`, then X122's walk;
  * per class, V89 CDCL plus X54 trim;
  * stored per class: the walked representative's form, its literal order, the trimmed proof, and the totalizer's top variable.
* **Transport run, on the renamed input, timed per stage:**
  * holes and split;
  * X103's ordering with the base's pre-walk forms as its known set (stops at the first matching leaf);
  * classes and walk;
  * per class, map the stored proof: representative variable → `canon_signed`'s own index and sign → renamed variable. The verifier-built totalizer's fresh variables are mapped by position (base top + i → renamed top + i);
  * write the oracle-cert-4 certificate and **verify it with verify_certificate_v4 on the renamed bytes.** A wrong transport can only be rejected. **No solving on the renamed input.**
* **Inputs:** X133's 15 residual inputs (renamed K1–K3, k = 3, n = 32 / 40 UNSAT, 3 renamings each), which v7j could not certify in 10 s, and their 5 base siblings.
* **Run:**
  * **command:** `python3 -m experiments.claude_x152_class_proof_transport X133PANEL WORK`;
  * **base:** `43d0faaa`.
* **Results file:** `run.json` sha256 `a0348aa5…`.

## Result: 15 / 15 verified, all within 8 s

| inputs (×3 renamings) | classes | order | verify | transport | total |
|---|---|---|---|---|---|
| K1 k3 n40 | 3 | 2.33 s | 2.17 s | 0.06 s | **5.46–5.48 s** |
| K2 k3 n32 | 3 | 1.22–1.24 s | 2.02–2.06 s | 0.04 s | **3.86–3.90 s** |
| K2 k3 n40 | 3 | 2.12 s | 1.57–1.59 s | 0.03 s | **4.66–4.67 s** |
| K3 k3 n32 | 4 | 1.36–1.39 s | 2.51–2.62 s | 0.07–0.15 s | **4.64–4.69 s** |
| K3 k3 n40 | 4 | 2.39 s | 2.88–2.91 s | 0.08 s | **6.35–6.38 s** |

* **Each total also includes** parse, holes, split and walk, about 0.7–1.0 s together.
* **What transport saves, measured on the base siblings:** per class, CDCL 0.38–1.31 s plus X54 trim 0.32–1.60 s, with 999–2,239 trimmed lines. That is about 2–5 s per instance over its 3–4 classes, which is the margin the renamed inputs were missing.
* **Ordering against known forms is cheap:** 1.2–2.4 s here, against 3.0–6.1 s for the siblings' full canonical search.

## Consequence

* **The renamed k = 3, n ≥ 32 frontier is closed by cross-instance proof reuse, not by faster solving.** Given a sibling with the same classes, a renamed instance needs only ordering, transport and v4 verification, all within the slice.
* **It needs a source of the class proofs.** Here that is the unrenamed sibling, solved offline in up to 300 s per class. In a stream, that is X141's lazy memo keyed by class form instead of by component bytes. The verification on the actual input keeps it sound.
* **Next step:** a policy that keeps a class-proof cache keyed by `canon_signed` form across queries, measured on a stream of renamed presentations. That is X121's question with class forms as the shared part.

## Files

* Code: `experiments/claude_x152_class_proof_transport.py`
* Results: `experiments/results/x152-class-proof-transport/run.json`
