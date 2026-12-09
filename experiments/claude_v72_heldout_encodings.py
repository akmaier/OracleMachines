"""V72: held-out at-most-k encodings for the capacity certificates.

V68's direct proofs and V70's hole builder were developed against subset,
Sinz and totalizer encodings. Four encodings neither has seen:
  bubble     k+1 bubble passes of comparators (max = a v b, min = a ^ b,
             upward clauses a -> max, b -> max, a ^ b -> min); after pass p
             the last p outputs hold the p largest values; at-most-k forbids
             the (k+1)-th largest.
  commander  groups of g = k + 2 inputs; per group unary counters
             c_{g,j} <- every j-subset of the group (j <= k + 1); a weighted
             sequential adder over the groups R_{h,j} <- R_{h-1,j},
             R_{h-1,j-i} ^ c_{h,i} -> R_{h,j}; R_{*,k+1} forbidden.
  order      a sequential counter with both directions (s_{i,j} <->
             s_{i-1,j} v (x_i ^ s_{i-1,j-1})), forbidding count k+1.
  adder      binary sums: a balanced tree of ripple-carry adders with full
             Tseitin equivalences for XOR / majority, then a lexicographic
             comparison sum <= k.
Every encoding is validated by brute force before the freeze (all inputs of
n <= 7: satisfiable with the input fixed iff at most k are true).
Panel (seed 20261272, frozen before inspection): weak PHP (k*n + 1 pigeons,
n holes of capacity k; SAT control k*n) with k = 2, 3, 4, n = 8, 16, 32, 64
(while <= 400k clauses), and scheduling a = 100, 400 with k = 2, 4; truth by
construction. Routes: V70 (current capacity step), V66 (CDCL per hole),
V48's frozen dispatch; 10 CPU s each.

Run from the repository root:
  python3 -m experiments.claude_v72_heldout_encodings --validate
  python3 -m experiments.claude_v72_heldout_encodings --freeze   (once; commit)
  python3 -m experiments.claude_v72_heldout_encodings
Written by Opus (Claude Opus 5.5) for todo.md task V72.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v72-heldout-encodings')
MANIFEST = OUT / 'manifest.json'
SEED = 20261272
MAX_CLAUSES = 400_000


def enc_bubble(vs, k, fresh):
    n = len(vs)
    if n <= k:
        return []
    cur, out = list(vs), []
    for p in range(k + 1):
        for i in range(n - 1 - p):
            a, b = cur[i], cur[i + 1]
            mx, mn = fresh(), fresh()
            out += [(-a, mx), (-b, mx), (-a, -b, mn)]
            cur[i], cur[i + 1] = mn, mx
    out.append((-cur[n - 1 - k],))
    return out


def enc_commander(vs, k, fresh):
    n = len(vs)
    if n <= k:
        return []
    g = k + 2
    groups = [vs[i:i + g] for i in range(0, n, g)]
    out, cs = [], []
    for G in groups:
        c = [fresh() for _ in range(min(k + 1, len(G)))]
        for j in range(1, len(c) + 1):
            for S in combinations(G, j):
                out.append(tuple(-x for x in S) + (c[j - 1],))
        cs.append(c)
    prev = None
    for h, c in enumerate(cs):
        Rh = [fresh() for _ in range(k + 1)]
        for j in range(1, k + 2):
            if prev is not None:
                out.append((-prev[j - 1], Rh[j - 1]))
            for i in range(1, len(c) + 1):
                if i == j:
                    out.append((-c[i - 1], Rh[j - 1]))
                elif i < j and prev is not None:
                    out.append((-prev[j - i - 1], -c[i - 1], Rh[j - 1]))
        prev = Rh
    out.append((-prev[k],))
    return out


def enc_order(vs, k, fresh):
    n = len(vs)
    if n <= k:
        return []
    s_prev, out = None, []
    for i, x in enumerate(vs):
        s = [fresh() for _ in range(k + 1)]
        for j in range(k + 1):
            # s[j] <-> s_prev[j] v (x ^ s_prev[j-1]); s_prev[-1] = true, s_prev missing = false
            up_a = s_prev[j] if s_prev else None
            up_b = (s_prev[j - 1] if j > 0 else True) if s_prev else (True if j == 0 else None)
            if up_a is not None:
                out.append((-up_a, s[j]))
            if up_b is True:
                out.append((-x, s[j]))
            elif up_b is not None:
                out.append((-x, -up_b, s[j]))
            # downward: s[j] -> s_prev[j] v x ; s[j] -> s_prev[j] v s_prev[j-1]
            cl1 = [-s[j], x] + ([up_a] if up_a is not None else [])
            out.append(tuple(cl1))
            if up_b is not True:
                cl2 = [-s[j]] + ([up_a] if up_a is not None else []) + ([up_b] if up_b is not None else [])
                out.append(tuple(cl2))
        s_prev = s
    out.append((-s_prev[k],))
    return out


def enc_adder(vs, k, fresh):
    n = len(vs)
    if n <= k:
        return []
    out = []

    def xor3(a, b, c):
        z = fresh()
        for sa, sb, sc in product((1, -1), repeat=3):
            # row: a = (sa > 0), b = ..., c = ...; z = a xor b xor c
            zval = ((sa > 0) + (sb > 0) + (sc > 0)) % 2
            out.append((-sa * a, -sb * b, -sc * c, z if zval else -z))
        return z

    def maj(a, b, c):
        z = fresh()
        out.extend([(-a, -b, z), (-a, -c, z), (-b, -c, z), (a, b, -z), (a, c, -z), (b, c, -z)])
        return z

    def xor2(a, b):
        z = fresh()
        out.extend([(-a, -b, -z), (a, b, -z), (a, -b, z), (-a, b, z)])
        return z

    def and2(a, b):
        z = fresh()
        out.extend([(-a, -b, z), (a, -z), (b, -z)])
        return z

    def add(A, B):
        if len(A) < len(B):
            A, B = B, A
        S, carry = [], None
        for i in range(len(A)):
            b = B[i] if i < len(B) else None
            if b is None and carry is None:
                S.append(A[i])
            elif b is None:
                S.append(xor2(A[i], carry))
                carry = and2(A[i], carry)
            elif carry is None:
                S.append(xor2(A[i], b))
                carry = and2(A[i], b)
            else:
                S.append(xor3(A[i], b, carry))
                carry = maj(A[i], b, carry)
        if carry is not None:
            S.append(carry)
        return S

    def tree(xs):
        if len(xs) == 1:
            return [xs[0]]
        return add(tree(xs[:len(xs) // 2]), tree(xs[len(xs) // 2:]))
    S = tree(list(vs))
    K = [(k >> i) & 1 for i in range(len(S))]
    if k >= 1 << len(S):
        return out
    for i in range(len(S)):
        if K[i] == 0:
            cl = [-S[i]] + [-S[j] for j in range(i + 1, len(S)) if K[j]] + [S[j] for j in range(i + 1, len(S)) if not K[j]]
            out.append(tuple(cl))
    return out


ENC = dict(bubble=enc_bubble, commander=enc_commander, order=enc_order, adder=enc_adder)


def validate():
    """Brute force: with the inputs fixed, the encoding is satisfiable iff at most k inputs are true."""
    import experiments.claude_v36_cdcl_rup as V36
    bad = []
    for name, enc in ENC.items():
        for n in range(1, 8):
            for k in range(1, 5):
                vs = list(range(1, n + 1))
                cl = enc(vs, k, V62.Fresh(n))
                for bits in product((0, 1), repeat=n):
                    units = [(v if b else -v,) for v, b in zip(vs, bits)]
                    cnf = [tuple(c) for c in R.physical_normalize(cl + units, Counter())] if cl else units
                    sat = V36.cdcl(cnf, Counter())[0] == 'SAT' if () not in cnf else False
                    if sat != (sum(bits) <= k):
                        bad.append((name, n, k, bits))
                        break
    print(json.dumps(dict(checked=list(ENC), failures=bad[:10], n_failures=len(bad))))
    return not bad


def wphp(k, n, sat, enc):
    m = k * n + (0 if sat else 1)
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    for j in range(n):
        raw += ENC[enc]([x(i, j) for i in range(m)], k, fresh)
    return raw


def sched(rng, k, a, sat, enc):
    saved = V62.ENC
    V62.ENC = ENC
    try:
        return V62.sched(rng, k, a, sat, enc)
    finally:
        V62.ENC = saved


def instances():
    rng = random.Random(SEED)
    out = []
    for enc in ENC:
        for k in (2, 3, 4):
            for n in (8, 16, 32, 64):
                u = wphp(k, n, False, enc)
                if len(u) > MAX_CLAUSES:
                    break
                out += [(f'wphp_{enc}', k, n, u, False), (f'wphp_{enc}_sat', k, n, wphp(k, n, True, enc), True)]
        for k in (2, 4):
            for a in (100, 400):
                out += [(f'sched_{enc}', k, a, sched(rng, k, a, False, enc), False),
                        (f'sched_{enc}_sat', k, a, sched(rng, k, a, True, enc), True)]
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(family=f, k=k, size=n, truth=t, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for f, k, n, raw, t in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v48_ordered_certified as V48
    import experiments.claude_v66_hole_reuse as V66
    import experiments.claude_v70_robust_holes as V70
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(f, k, n) for f, k, n, _, _ in insts] == [(m['family'], m['k'], m['size']) for m in man]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, k, n, raw, truth), m in zip(insts, man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(family=f, k=k, size=n, truth=truth, clauses=len(raw))
            for tag, r in (('v70', V70.route), ('v66', V66.route), ('v48', V48.route)):
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                if tag == 'v70':
                    row['direct'] = t['work'].get('v68_direct', 0)
                    row['fallback'] = t['work'].get('v68_fallback', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for enc in ENC:
        for fam in (f'wphp_{enc}', f'sched_{enc}'):
            for k in (2, 3, 4):
                g = [r for r in rows if r['family'] == fam and r['k'] == k]
                if g:
                    s[f'{fam}|k{k}'] = dict(sizes=[r['size'] for r in g], v70=[int(r['v70']) for r in g],
                                            v66=[int(r['v66']) for r in g], v48=[int(r['v48']) for r in g],
                                            direct=sum(r['direct'] for r in g), fallback=sum(r['fallback'] for r in g))
    s['unsat'] = {t: sum(r[t] for r in rows if not r['truth']) for t in ('v70', 'v66', 'v48')} | dict(
        n=sum(not r['truth'] for r in rows))
    s['sat_certified'] = dict(v70=sum(r['v70'] for r in rows if r['truth']), v66=sum(r['v66'] for r in rows if r['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if '--validate' in sys.argv:
        sys.exit(0 if validate() else 1)
    freeze() if '--freeze' in sys.argv else run()
