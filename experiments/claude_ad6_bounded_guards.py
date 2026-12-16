"""AD6: AC12's fixes as new guards -- AB1b (table chains) and AB2b (adder chains) -- and AC12's families rerun.

AB1b = AB1.recognize_guarded with one change: the first pass rejects as soon as a literal's ID exceeds 1.5 m (m =
clauses), before the ID is inserted into any set. Members never exceed it: AB1 members have n = (t + 1) s + t <= m.
AB2b = AB2.recognize_guarded with the same ID bound (AB2 members have n <= 1.5 m; AB2 already rejected n > 1.5 m, but
only after hashing every ID) and AC12's indexed end-set scan (clauses bucketed by variable set in one pass; each
candidate width reads only its own bucket).
With the bound, every hashed ID is an int <= 1.5 m < 2^61 - 1, which CPython hashes to itself; distinct such ints
collide only modulo the table size, so no input can force quadratic probing from IDs alone.
Measured, with AC12's instrumented counters (ab1_counted / ab2_counted carry the same changes here):
  all AC12 families (pad, divisor, collide, exclude, sparse) -- work counters and CPU for AB1 / AB1b / AB2 / AB2b
  verdicts asserted equal to AB1 / AB2 on every AC12 input, on AB1's and AB2's members (rebuilt), and on all W6 sources
  W6: CPU per guard (old vs new; host load recorded)
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad6_bounded_guards W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AD6.
"""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_aa16_fixed_scheme as AA16
import experiments.claude_ab1_guarded_recognizer as AB1
import experiments.claude_ab2_adder_recognizer_audit as AB2
import experiments.claude_ac12_guard_bounds as AC12
import experiments.claude_x150_adder_route as X150
import experiments.claude_y11_recursive_rule as Y11

OUT = Path('experiments/results/ad6-bounded-guards')
W = AC12.W


def first_pass(cnf, bound):
    vs, units, n = set(), set(), 0
    for c in cnf:
        for l in c:
            v = -l if l < 0 else l
            if v > bound:
                return None
            vs.add(v)
            if v > n:
                n = v
        if len(c) == 1:
            units.add(c[0])
    return vs, units, n


def recognize_ab1b(cnf):
    m = len(cnf)
    if m == 0 or any(len(c) == 0 for c in cnf):
        return None
    fp = first_pass(cnf, 3 * m // 2)
    if fp is None:
        return None
    vs, units, n = fp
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
        if Counter(map(AA16.key, ref)) == Counter(map(AA16.key, cnf)):
            return s, t, R


def recognize_ab2b(cnf):
    m = len(cnf)
    if m == 0 or any(len(c) == 0 for c in cnf):
        return None
    fp = first_pass(cnf, 3 * m // 2)
    if fp is None:
        return None
    vs, units, n = fp
    if len(vs) != n:
        return None
    index = None
    for s in range(1, n + 1):
        W['loop'] += 1
        if n % s or (n // s - 1) % 2 or (n // s - 1) // 2 < 1:
            continue
        t = (n // s - 1) // 2
        M = AB2.M_adder(s, t)
        if M > m or not all(-b in units for b in range(1, s + 1)):
            continue
        if index is None:
            index = defaultdict(list)
            for c in cnf:
                index[frozenset(-l if l < 0 else l for l in c)].append(c)
            W['scan_literals'] += sum(map(len, cnf))
        xt = frozenset(t * s + b + 1 for b in range(s))
        bucket = [c for c in index.get(xt, ()) if len(c) == s]
        W['scans'] += 1
        W['scan_literals'] += sum(map(len, bucket))
        R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in bucket})
        if len(R) != m - M:
            continue
        ref, *_ = AA5.adder_build(s, t, R)
        W['rebuilds'] += 1
        W['rebuilt_literals'] += sum(map(len, ref))
        if Counter(map(X150.key, ref)) == Counter(map(X150.key, cnf)):
            return s, t, R
    return None


def same(a, b):
    return (a is None) == (b is None) and (a is None or (a[0], a[1], list(a[2])) == (b[0], b[1], list(b[2])))


def measure(fn, cnf):
    W.clear()
    t0 = time.process_time()
    r = fn(cnf)
    return r, dict(cpu=round(time.process_time() - t0, 5), **dict(W))


def families():
    out = []
    for s in range(3, 13):
        out.append(('pad', f's={s}', AC12.pad_family(s)))
    for n in (105, 945, 10395, 135135):
        out.append(('divisor', f'n={n}', AC12.divisor_family(n)))
    P = 2 ** 61 - 1
    for k in (1000, 2000, 4000, 8000):
        out.append(('collide', f'k={k}', [(7 + i * P,) for i in range(k)]))
    for s in range(2, 7):
        out.append(('exclude', f'AB1 s={s}', Y11.build(s, 2, list(range(2 ** s)))[0]))
    for s in range(2, 9):
        out.append(('exclude', f'AB2 s={s}', AA5.adder_build(s, 4, list(range(2 ** s)))[0]))
    base, *_ = Y11.build(3, 2, [0, 1])
    nmax = max(abs(l) for c in base for l in c)
    for k in (10, 1000, 4000):
        out.append(('sparse', f'10^{k}', [tuple((1 if l > 0 else -1) * (10 ** k if abs(l) == nmax else abs(l)) for l in c) for c in base]))
    return out


def members():
    out = []
    for s in range(1, 6):
        for t in (1, s, 2 * s):
            reach = sorted({j % 2 ** s for j in range(t, 2 * t + 1)})
            for R in (reach, reach[:-1]):
                cnf = Y11.build(s, t, R)[0]
                out.append((f'Y11 {s} {t} {len(R)}', random.Random(f'ad6:{s}:{t}:{len(R)}').sample(cnf, len(cnf))))
    for s in (2, 4, 8, 12):
        for t in (4, 16, 64):
            reach = sorted({j % 2 ** s for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            for R in (reach, reach[:-1]):
                cnf = AA5.adder_build(s, t, R)[0]
                out.append((f'AA5 {s} {t} {len(R)}', random.Random(f'ad6:a:{s}:{t}:{len(R)}').sample(cnf, len(cnf))))
    return out


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fam, label, cnf in families():
        row = dict(fam=fam, label=label, bytes=AC12.nbytes(cnf))
        for name, fn, old in (('AB1', AC12.ab1_counted, None), ('AB1b', recognize_ab1b, AB1.recognize_guarded),
                              ('AB2', AC12.ab2_counted, None), ('AB2b', recognize_ab2b, AB2.recognize_guarded)):
            r, w = measure(fn, cnf)
            if old is not None:
                assert same(r, old(cnf)), (name, fam, label)
            row[name] = dict(w, result='reject' if r is None else [r[0], r[1]])
        rows.append(row)
        print(json.dumps(row), flush=True)
    mem = []
    for label, cnf in members():
        a, b = AB1.recognize_guarded(cnf), recognize_ab1b(cnf)
        c, d = AB2.recognize_guarded(cnf), recognize_ab2b(cnf)
        mem.append(dict(label=label, ab1=same(a, b), ab2=same(c, d), accepted=[a is not None, c is not None]))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    w6rows = []
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    tot = Counter()
    for s in srcs:
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        res = {}
        for name, fn in (('AB1', AB1.recognize_guarded), ('AB1b', recognize_ab1b), ('AB2', AB2.recognize_guarded), ('AB2b', recognize_ab2b)):
            t0 = time.process_time()
            res[name] = fn(cnf)
            tot[name] += time.process_time() - t0
        assert same(res['AB1'], res['AB1b']) and same(res['AB2'], res['AB2b']), s['id']
        w6rows.append(s['id'])
    s = dict(families=rows, members=dict(n=len(mem), ab1_same=sum(m['ab1'] for m in mem), ab2_same=sum(m['ab2'] for m in mem),
                                         accepted_ab1=sum(m['accepted'][0] for m in mem), accepted_ab2=sum(m['accepted'][1] for m in mem)),
             w6=dict(n=len(w6rows), verdicts_equal=len(w6rows), cpu_total={k: round(v, 2) for k, v in tot.items()}),
             load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'families'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
