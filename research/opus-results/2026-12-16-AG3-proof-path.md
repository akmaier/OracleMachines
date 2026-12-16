# AG3: Between V89 returning a refutation and the portfolio accepting it, the RUP proof is checked twice. V89.route checks it with V18.check, then the worker writes the certificate and verify_certificate.verify checks it again. Each check costs 1.6–1.9× the search. The route also searches a physically normalized clause order, which on 3 of the 4 sources yields longer proofs (12,019–14,467 lines against 9,066–13,222 as parsed). At load ≈ 5–7, the four "sub-10 s" AC1 sources need 18–24 s on v7k23's path, and none is decided by v7k22, v7k23 or, except one, standalone V89. The hard negative stays undecided everywhere

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG3.

## Method (`experiments/claude_ag3_proof_path.py`)

**Sources.** The four AC1 random3 UNSAT sources whose bare V89 discovery plus check was under 10 s in the noon audit:

| neutral name | source | noon audit, discovery + check |
|---|---|---|
| in0 | random3__164_15 | 4.10 s |
| in1 | random3__200_6 | 5.79 s |
| in2 | random3__200_12 | 6.01 s |
| in3 | random3__200_2 | 6.52 s |
| in4 (hard negative) | random3__200_1, unmodified | 50.1 s |

Each was regenerated from X253's seed and sha256-checked against the ledger. Truth was withheld from the workers.

**Arms.** Each runs in its own process, with the outer 10 s CPU clock set before reading:
* **v89:** standalone read, V89.cdcl, check_rup;
* **v7k22:** X248's worker;
* **v7k23:** X257's worker.

Artifacts are replayed by verifier v11.

**Profile.** The same workers under cProfile, with `resource.setrlimit` made a no-op so the full path shows past 10 s.

**Unprofiled stage timer** (`stages`). This replays v7k23's CDCL path step by step: V89.route's physical normalize, cdcl and self-check; serialization; and verify_certificate.verify. It also times V89.cdcl on the clauses as parsed.

**Host.** Load ≈ 5–7, much busier than at the noon audit.

**Results files:** `run.jsonl` `32e192b9…`, `stages.jsonl` `4e091807…`, `run.json` `e71a78d9…`.

## Source verdicts (one 10 s clock each)

| source | v89 standalone | v7k22 | v7k23 |
|---|---|---|---|
| in0 random3__164_15 | **certified, 6.70 s** (cdcl 2.34 + check 3.96; 9,066 lines) | timeout | timeout |
| in1 random3__200_6 | timeout | timeout | timeout |
| in2 random3__200_12 | timeout | timeout | timeout |
| in3 random3__200_2 | timeout | timeout | timeout |
| in4 random3__200_1 (hard negative) | timeout | timeout | timeout |

* **Accepted artifacts:** none from the two workers, so no replay was needed and no wrong answer is possible.
* **Hard negative:** no arm returned an artifact for it.

## Where v7k23's time goes (unprofiled CPU, s)

| source | pre-CDCL (startup, gates, probsat 0.3) | cdcl after physical normalize (lines) | **route self-check (V18.check)** | serialize | **verifier check (verify → check_rup)** | sum | cdcl as parsed (lines) |
|---|---|---|---|---|---|---|---|
| random3__164_15 | 0.79 | 4.17 (12,019) | **6.97** | 0.03 | **7.13** | 19.1 | 2.46 (9,066) |
| random3__200_6 | 0.75 | 5.18 (14,467) | **8.76** | 0.04 | **9.51** | 24.2 | 3.99 (12,638) |
| random3__200_12 | 0.80 | 3.90 (12,309) | **6.60** | 0.03 | **7.05** | 18.4 | 3.97 (12,085) |
| random3__200_2 | 0.76 | 5.23 (13,958) | **8.09** | 0.03 | **8.35** | 22.5 | 4.66 (13,222) |

The pre-CDCL column comes from the clocked runs' stage stamps. The profiled runs confirm the structure: exactly one V18.check inside V89.route and one check_rup inside verify, each about 42 s profiled on random3__164_15 against cdcl's 10 s. Reading and parsing cost under 0.01 s, and json and proof writing under 0.04 s.

**v7k22's path differs.** After the same gates and probsat slice, it spends a 7.35 s v67 slice before CDCL. At 8.14 s only about 1.9 s remain, so it cannot finish on any of these sources.

## Reading

* **The dominant overhead is the duplicated check.** The worker pays for the RUP check twice, about 2 × 1.7 × the search, plus about 0.8 s before search. Removing V89.route's self-check leaves the verifier check as the only one, which is the one that matters: it runs on the emitted artifact. On random3__164_15 / 200_12 that would give about 12.1 / 11.8 s at this load. That is still over 10 s here, but likely under it at the noon host's lower load, where the bare check was 2.5–3.7 s.
* **Physical normalization costs proof length.** The route searches the physically normalized clause order, and on these instances V89 then finds longer refutations: +33 % lines on 164_15, +6–14 % on the 200s. Every extra line is paid twice in checking.
* **Load explains the standalone gap.** Bare V89 decided 164_15 here (6.7 s) but not the three 200s. Their cdcl-as-parsed alone took 4.0–4.7 s against the noon audit's 2.2–2.4 s, about 1.8× (AD9).
* **Suggested change (not made; v7k23 frozen).** A candidate v7k23r could drop V89.route's self-check for the RUP case and trust the in-clock verifier, and search the clauses as parsed. It would then need the usual paired panel and an unchanged replay rate.

## Files

* Harness: `experiments/claude_ag3_proof_path.py` (clocked arms, profiles, `stages`)
* Results: `experiments/results/ag3-proof-path/run.jsonl`, `stages.jsonl`, `run.json`
