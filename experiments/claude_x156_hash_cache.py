"""X156: trusting a checked cache entry in query streams (measured alternative to X141's re-check on every repeat).

X141's lazy memo re-checks the cached answer on every repeated boundary (40-50 % of a cold query). Hash arm: on the
first request for a key (component bytes hash, boundary), solve and check (AA15's solve_checked) and store
(sha256 of the query's canonical bytes, verdict, sha256 of the checked certificate / model); on a repeat, hash the
query's bytes and return the stored verdict iff the hash equals the stored one, otherwise solve and check again
(counted as a mismatch).
Trust statement: a repeated answer is then trusted on (1) the check performed when the entry was stored, (2) the
collision resistance of SHA-256 on the query bytes, and (3) the integrity of the cache between store and use; nothing
is re-verified on the repeat itself (X141's lazy arm re-verifies every time).
Streams: X141's (AA15's shared F1-F3, shared4 F1-F3, unrelated), plus a forced-mismatch stream: shared F1 where every
other repeat appends one extra clause to the component (same key, different bytes), which must be solved anew.
Arms per stream in one process, all without tracemalloc: cold, lazy (X141's logic, untraced: X141 and AA15 measured
under tracemalloc, which inflates absolute CPU about 3x but applied to every arm), hash. CPU by process_time.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x156_hash_cache
Written by Opus (Claude Opus 5.5) for todo.md task X156.
"""
import hashlib
import json
from pathlib import Path
import time

import experiments.claude_aa15_stream_reuse as AA15
import experiments.claude_x141_lazy_cache as X141

OUT = Path('experiments/results/x156-hash-cache')


def qbytes(q):
    return ('\n'.join(' '.join(map(str, c)) for c in q)).encode()


def hashed(queries):
    memo, cpu, answers, solves, hits, mism = {}, 0.0, [], 0, 0, 0
    for key, A, sep, sig in queries:
        t = time.process_time()
        q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, sig)]
        h = hashlib.sha256(qbytes(q)).hexdigest()
        k = (key, sig)
        e = memo.get(k)
        if e and e[0] == h:
            st, ok = e[1], True
            hits += 1
        else:
            if e:
                mism += 1
            st, res, ok = AA15.solve_checked(q)
            memo[k] = (h, st, hashlib.sha256(repr(sorted(res.items()) if isinstance(res, dict) else res).encode()).hexdigest())
            solves += 1
        cpu += time.process_time() - t
        answers.append((st, ok))
    return dict(cpu=round(cpu, 3), solves=solves, hits=hits, mismatches=mism, all_checked=all(a[1] for a in answers)), [a[0] for a in answers]


def lazy(queries):
    """X141's lazy arm without tracemalloc (X141 traces memory, which inflates its CPU about 3x)."""
    memo, cur, cpu, verdicts = {}, None, 0.0, []
    for key, A, sep, sig in queries:
        t = time.process_time()
        if key != cur:
            memo, cur = {}, key
        q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, sig)]
        if sig in memo:
            st, res = memo[sig]
            assert AA15.check_cached(q, st, res)
        else:
            st, res, ok = AA15.solve_checked(q)
            assert ok
            memo[sig] = (st, res)
        cpu += time.process_time() - t
        verdicts.append(st)
    return dict(cpu=round(cpu, 3), all_checked=True), verdicts


def cold(queries):
    cpu, verdicts = 0.0, []
    for key, A, sep, sig in queries:
        t = time.process_time()
        q = [tuple(c) for c in A] + [(v if b else -v,) for v, b in zip(sep, sig)]
        st, _, ok = AA15.solve_checked(q)
        assert ok
        cpu += time.process_time() - t
        verdicts.append(st)
    return round(cpu, 3), verdicts


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    S = X141.streams()
    base = S['shared_F1']
    forced = []
    seen = {}
    for i, (key, A, sep, sig) in enumerate(base):
        seen[sig] = seen.get(sig, 0) + 1
        if seen[sig] == 2:                                 # the repeat of every boundary: change one clause's bytes
            A = A + [A[0]]                                 # a duplicated clause: same formula, different bytes
        forced.append((key, A, sep, sig))
    S['forced_mismatch_F1'] = forced
    res = {}
    for name, queries in S.items():
        c, cv = cold(queries)
        lz, lv = lazy(queries)
        hs, hv = hashed(queries)
        r = dict(queries=len(queries), cold_cpu=c, lazy_cpu=lz['cpu'], hash_cpu=hs['cpu'], hash_hits=hs['hits'], hash_solves=hs['solves'],
                 hash_mismatches=hs['mismatches'], hash_vs_lazy=round(hs['cpu'] / lz['cpu'], 3), hash_vs_cold=round(hs['cpu'] / c, 3),
                 verdicts_agree=cv == lv == hv, all_checked=hs['all_checked'] and lz['all_checked'])
        res[name] = r
        print(name, json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
