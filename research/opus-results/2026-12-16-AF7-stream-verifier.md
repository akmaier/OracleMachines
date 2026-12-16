# AF7 (claim fails on cost, equivalence confirmed): The new verifier `verifier/verify_ordering_stream.py` (a bulk fast accept path, falling back to verifier v10) gives the same verdict as v10 on all 30 ordering certificates: 24 accepted, 6 rejected, including 7 deliberate mutations. It is 22–30 % cheaper on accepted certificates. At n = 160 it still needs 8.3 s / 9.8 s of CPU (v10: 11.3 s / 12.6 s) at load ≈ 4, so "< 5 s at n = 160" fails; < 5 s holds only up to n = 130

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF7.

## Verifier (`verifier/verify_ordering_stream.py`, new; v10 unchanged)

**Fallback rule.** The fast path may only accept. Whenever it does not accept, v10's full check decides, unchanged, so the new verifier accepts exactly what v10 accepts.

**Fast path.** It requires all of the following:

* **Certificate.** Format oracle-cert-10, kind ordering, a matching hash, and v10's matrix conditions. In addition, every off-diagonal entry must have a distinct absolute value. That rules out tautological or repeated-literal required clauses.
* **Layout.** Only `c` / `p` lines up to the `p cnf` line. After it, the body contains only digits, `-`, spaces and newlines. Every non-empty line ends in ` 0`, and no `0` token appears inside a line. Each body line is then exactly the clause that v10's per-line reader indexes.
* **Index.** `set(map(frozenset, map(bytes.split, lines)))`, built in C with no Python bytecode per line.
* **Check.** v10's three conditions with canonical decimal literals. Predecessor and antisymmetry clauses are looked up directly. Transitivity is checked per (i, j) with one `set.issuperset` call over k ≠ i, j.

**Why acceptance implies v10 acceptance.** A matched key is the token set of one single-clause body line with canonical nonzero literals. v10 indexes that line as `tuple(sorted(set(literals)))`. The required clause has distinct, non-complementary literals, so v10's `present` holds for it too.

**The CLI exits with `os._exit`.** It skips freeing the roughly n³ index objects, which costs about 2 s at n = 160.

The name "stream" is loose. The fast path does not check clauses as the bytes are read; it builds one bulk index in C and then checks against it.

## Panel (`experiments/claude_af7_stream_verifier.py`)

**Certificates (30).**

| group | count | what |
|---|---|---|
| found in scratch work dirs | 13 | all ordering certificates there (X226's n = 60 union certificates, the union's n = 52 certificate). They are oracle-cert-8, whose ordering conditions are v10's, relabelled oracle-cert-10. |
| fresh from AE11's route | 10 | X253 n = 160, AC5 n = 130 / 140 / 150, AD2's restored decoy n = 155, and the broken-transitivity decoy n = 100 |
| mutations of the n = 52 certificate and source | 7 | listed below |

* **No certificate produced (4 sources):** n = 52, because it is below AE11's long-line threshold, and the two drop_pred SAT sources, which are not orderings.
* **Repository certificates:** none are committed.

**Method.** Each certificate is run through both CLIs in separate processes. CPU is the child's user + system time. Load was 3.3 at the start and 3.9 at the end.

**Results files:** `run.jsonl` `825f14b5…`, `run.json` `8949b46f…`.

## Result

**Equivalence: identical verdicts on 30 / 30** (24 ACCEPT, 6 REJECT). The fast path accepts 22 and refuses 8:

| mutation | v10 | new | fast path refused at |
|---|---|---|---|
| two entries swapped | REJECT | REJECT | predecessor 1 |
| one entry negated | REJECT | REJECT | antisymmetry (3, 4) |
| an entry replaced by another's variable | REJECT | REJECT | repeated variable |
| one transitivity clause deleted | REJECT | REJECT | transitivity (0, 1) |
| inner-zero line (a duplicate of a required clause) | ACCEPT | ACCEPT | inner zero (v10 decides) |
| CRLF line endings | ACCEPT | ACCEPT | body bytes (v10 decides) |
| unterminated line before a required clause | REJECT | REJECT | line layout |
| (decoy) broken transitivity, n = 100 | REJECT | REJECT | transitivity (0, 1) |

**Cost of accepted certificates (CPU s, load ≈ 4):**

| n | MB | v10 | new | saving |
|---|---|---|---|---|
| 52 | 2.3 | 0.39 | 0.29 | 26 % |
| 60 | 3.7–3.8 | 0.56–0.59 | 0.41–0.43 | 26 % |
| 130 renamed / transformed | 42.2 | 5.91 / 6.54 | **4.28** / 5.05 | 28 / 23 % |
| 140 | 53.5 | 7.49 / 8.36 | 5.57 / 6.61 | 26 / 21 % |
| 150 | 66.6 | 9.19 / 10.27 | 6.79 / 8.05 | 26 / 22 % |
| 155 (restored decoy) | 73.9 | 11.44 | 8.89 | 22 % |
| 160 renamed / transformed | 81.7 | 11.29 / 12.57 | **8.30 / 9.80** | 26 / 22 % |

**Rejections cost more.** The failed fast path is paid on top of v10: 3.36 s against 2.02 s on the n = 100 decoy. This matters only for invalid certificates.

## Reading

* **Equivalence holds, but the speed target does not.** The fast path costs about 1 µs per source clause: frozenset index construction is 3.0 s at n = 160, transitivity 1.9 s, and the rest is reading and hashing. In pure Python without numpy, the index alone takes most of a 5 s budget at 4 M clauses.
* **Load matters.** The same fast path took 6.1 s in process at load 6 (profiled), and 8.3 s as a CLI here, including interpreter start and reading. A quiet host would narrow the gap but not reach 5 s.
* **What would reach < 5 s at n = 160:**
  * a compiled checker (not available: no package downloads);
  * or a certificate that names the source line of each required clause, so the verifier checks ~4 M line indices against bytes it already split instead of building a 4 M-entry set. That is a format change (a new oracle-cert version); not done here.

## Files

* Verifier: `verifier/verify_ordering_stream.py`
* Panel: `experiments/claude_af7_stream_verifier.py`
* Results: `experiments/results/af7-stream-verifier/run.jsonl`, `run.json`
