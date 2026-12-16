"""AC12: worst-case recognition bounds in input bytes for AB1's and AB2's guards, with adversarial families.

Guards: AB1.recognize_guarded (table chains, Y11) and AB2.recognize_guarded (adder chains, AA5), unchanged. Work is
counted by instrumented copies of the guard bodies (same control flow, counters added; asserted to return the guards'
own verdicts): width-loop steps, candidates that reach the end-set scan (each a pass over all clauses), rebuilds and
rebuilt literals, and literals compared in the final multiset comparison. B = DIMACS bytes, L = literal occurrences.
Adversarial families:
  pad      AB1 near-misses: t = 1, width s, the units -1 .. -s, one width-s end clause over x_1, every variable 1 .. n
           present, padded with duplicate units to exactly M(s, 1) + 1 clauses: every guard check passes, a rebuild of
           (s + 2)-wide clauses runs, the multiset comparison rejects. Rebuilt literals / B is measured against s ~ log B.
  divisor  AB2 colliding candidate widths: odd n with many divisors, units -1 .. -(n / 3) (every divisor s <= n / 3 has
           its start units), every variable present, padded to m = 3.5 n clauses (so M(s, t) <= m for every divisor):
           each divisor is a candidate that scans all clauses for its end set. Scans and CPU vs d(n).
  divisor+ the same inputs through ab2_indexed: AB2's guard with the end-set scan replaced by one pass that indexes the
           width-s clauses by variable set (each candidate then looks only at its own index bucket); same verdicts.
  collide  hash collisions: k distinct IDs v_i = 7 + i * (2^61 - 1) (CPython hashes ints modulo 2^61 - 1, so all collide),
           one unit clause each; both guards' first pass inserts them into a set. CPU vs k, against k random IDs of the
           same digit length (control).
  exclude  maximal terminal exclusions: members with |R| = 2^s (every end value excluded) for AB1 (s = 2 .. 6) and AB2
           (s = 2 .. 8): accepted, work linear in m.
  long     long literals: one clause with a D-digit literal, D = 100 .. 4,300 (CPython's default int_max_str_digits) and
           4,301: verify_model.read_dimacs's int() cost per byte, and the ValueError beyond the limit.
  sparse   huge sparse IDs: a member with its largest variable renamed to 10^k, k = 10 .. 4,000 digits: both guards
           reject; CPU vs digits (the width loop's big-int arithmetic).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac12_guard_bounds
Written by Opus (Claude Opus 5.5) for todo.md task AC12.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_aa16_fixed_scheme as AA16
import experiments.claude_ab1_guarded_recognizer as AB1
import experiments.claude_ab2_adder_recognizer_audit as AB2
import experiments.claude_x150_adder_route as X150
import experiments.claude_y11_recursive_rule as Y11

OUT = Path('experiments/results/ac12-guard-bounds')
W = Counter()


def nbytes(cnf):
    return sum(len(' '.join(map(str, c))) + 3 for c in cnf)


def ab1_counted(cnf):
    m = len(cnf)
    if m == 0 or any(len(c) == 0 for c in cnf):
        return None
    vs, units, n = set(), set(), 0
    for c in cnf:
        for l in c:
            v = abs(l)
            vs.add(v)
            if v > n:
                n = v
        if len(c) == 1:
            units.add(c[0])
    s = 0
    while True:
        s += 1
        W['loop'] += 1
        if s * 2 ** (s + 1) > m:
            return None
        if (n - s) % (s + 1) or (n - s) // (s + 1) < 1:
            continue
        t = (n - s) // (s + 1)
        M = s + t * s * 2 ** (s + 1)
        if not M <= m <= M + 2 ** s:
            continue
        if len(vs) != n or not all(-b in units for b in range(1, s + 1)):
            continue
        W['scans'] += 1
        W['scan_literals'] += sum(map(len, cnf))
        xt = {t * s + b + 1 for b in range(s)}
        R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in cnf if len(c) == s and {abs(l) for l in c} == xt})
        if len(R) != m - M:
            continue
        ref, *_ = Y11.build(s, t, R)
        W['rebuilds'] += 1
        W['rebuilt_literals'] += sum(map(len, ref))
        W['compared_literals'] += sum(map(len, ref)) + sum(map(len, cnf))
        if Counter(map(AA16.key, ref)) == Counter(map(AA16.key, cnf)):
            return s, t, R


def ab2_counted(cnf, indexed=False):
    m = len(cnf)
    if m == 0 or any(len(c) == 0 for c in cnf):
        return None
    vs, units, n = set(), set(), 0
    for c in cnf:
        for l in c:
            v = abs(l)
            vs.add(v)
            if v > n:
                n = v
        if len(c) == 1:
            units.add(c[0])
    if 2 * n > 3 * m or len(vs) != n:
        return None
    index = None
    for s in range(1, n + 1):
        W['loop'] += 1
        if n % s or (n // s - 1) % 2 or (n // s - 1) // 2 < 1:
            continue
        t = (n // s - 1) // 2
        M = AB2.M_adder(s, t)
        if M > m:
            continue
        if not all(-b in units for b in range(1, s + 1)):
            continue
        xt = {t * s + b + 1 for b in range(s)}
        if indexed:
            if index is None:                              # one pass: clauses grouped by their variable set
                index = defaultdict(list)
                for c in cnf:
                    index[frozenset(abs(l) for l in c)].append(c)
                W['scan_literals'] += sum(map(len, cnf))
            bucket = [c for c in index.get(frozenset(xt), ()) if len(c) == s]
            W['scans'] += 1
            W['scan_literals'] += sum(map(len, bucket))
            R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in bucket})
        else:
            W['scans'] += 1
            W['scan_literals'] += sum(map(len, cnf))
            R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in cnf if len(c) == s and {abs(l) for l in c} == xt})
        if len(R) != m - M:
            continue
        ref, *_ = AA5.adder_build(s, t, R)
        W['rebuilds'] += 1
        W['rebuilt_literals'] += sum(map(len, ref))
        W['compared_literals'] += sum(map(len, ref)) + sum(map(len, cnf))
        if Counter(map(X150.key, ref)) == Counter(map(X150.key, cnf)):
            return s, t, R
    return None


def measure(fn, cnf, ref=None):
    W.clear()
    t0 = time.process_time()
    r = fn(cnf)
    cpu = time.process_time() - t0
    if ref is not None:
        rr = ref(cnf)
        assert (r is None) == (rr is None) and (r is None or (r[0], r[1], list(r[2])) == (rr[0], rr[1], list(rr[2])))
    return dict(result='reject' if r is None else [r[0], r[1]], cpu=round(cpu, 5), **dict(W))


def pad_family(s):
    t = 1
    n = (t + 1) * s + t
    M = s + t * s * 2 ** (s + 1)
    cnf = [(-b,) for b in range(1, s + 1)]
    cnf.append(tuple(-(t * s + b + 1) for b in range(s)))                # end clause R = {2^s - 1}
    cnf += [(v,) for v in range(s + 1, n + 1)]
    while len(cnf) < M + 1:
        cnf.append((-1,))
    return cnf


def divisor_family(n):
    m = int(3.5 * n) + 1
    cnf = [(-b,) for b in range(1, n // 3 + 1)]
    cnf += [(v, -(v - 1)) for v in range(n // 3 + 1, n + 1)]
    while len(cnf) < m:
        cnf.append((-1, 2))
    return cnf


def ndiv_candidates(n):
    return sum(1 for s in range(1, n + 1) if n % s == 0 and (n // s - 1) % 2 == 0 and (n // s - 1) // 2 >= 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    def add(fam, label, **kw):
        row = dict(fam=fam, label=label, **kw)
        rows.append(row)
        print(json.dumps(row), flush=True)
    for s in range(3, 13):
        cnf = pad_family(s)
        r = measure(ab1_counted, cnf, AB1.recognize_guarded)
        add('pad', f's={s}', s=s, clauses=len(cnf), literals=sum(map(len, cnf)), bytes=nbytes(cnf), ab1=r,
            rebuilt_literals_per_byte=round(r.get('rebuilt_literals', 0) / nbytes(cnf), 3))
    for n in (105, 315, 945, 3465, 10395, 45045, 135135):
        cnf = divisor_family(n)
        a = measure(ab2_counted, cnf, AB2.recognize_guarded)
        b = measure(lambda c: ab2_counted(c, indexed=True), cnf, AB2.recognize_guarded)
        add('divisor', f'n={n}', n=n, candidates=ndiv_candidates(n), clauses=len(cnf), literals=sum(map(len, cnf)), bytes=nbytes(cnf), ab2=a, ab2_indexed=b,
            scan_literals_per_literal=round(a['scan_literals'] / sum(map(len, cnf)), 2))
    P = 2 ** 61 - 1
    for k in (1000, 2000, 4000, 8000):
        col = [(7 + i * P,) for i in range(k)]
        rng = random.Random(f'ac12:{k}')
        ctl = [(rng.randrange(10 ** 18, 7 + k * P),) for _ in range(k)]
        assert len({hash(c[0]) for c in col}) == 1
        add('collide', f'k={k}', k=k, bytes=nbytes(col), control_bytes=nbytes(ctl),
            ab1=measure(ab1_counted, col), ab2=measure(ab2_counted, col),
            ab1_control=measure(ab1_counted, ctl), ab2_control=measure(ab2_counted, ctl))
    for s in range(2, 7):
        t = 2
        cnf, *_ = Y11.build(s, t, list(range(2 ** s)))
        add('exclude', f'AB1 s={s} t={t} |R|=2^s', clauses=len(cnf), bytes=nbytes(cnf), ab1=measure(ab1_counted, cnf, AB1.recognize_guarded))
    for s in range(2, 9):
        t = 4
        cnf, *_ = AA5.adder_build(s, t, list(range(2 ** s)))
        add('exclude', f'AB2 s={s} t={t} |R|=2^s', clauses=len(cnf), bytes=nbytes(cnf), ab2=measure(ab2_counted, cnf, AB2.recognize_guarded))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    for D in (100, 500, 1000, 2000, 4300, 4301):
        raw = ('1' + '7' * (D - 1) + ' 0\n').encode() * 50
        t0 = time.process_time()
        try:
            VM.read_dimacs(raw)
            res = 'parsed'
        except ValueError as e:
            res = f'ValueError: {str(e)[:60]}'
        cpu = time.process_time() - t0
        add('long', f'D={D}', digits=D, bytes=len(raw), result=res, cpu=round(cpu, 5), ns_per_byte=round(cpu / len(raw) * 1e9, 1))
    base, *_ = Y11.build(3, 2, [0, 1])
    nmax = max(abs(l) for c in base for l in c)
    for k in (10, 100, 1000, 4000):
        big = 10 ** k
        cnf = [tuple((1 if l > 0 else -1) * (big if abs(l) == nmax else abs(l)) for l in c) for c in base]
        add('sparse', f'10^{k}', digits=k + 1, bytes=nbytes(cnf), ab1=measure(ab1_counted, cnf, AB1.recognize_guarded),
            ab2=measure(ab2_counted, cnf, AB2.recognize_guarded))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__':
    main()
