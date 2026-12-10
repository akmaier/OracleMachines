"""W69: UP-exclusivity for at-most-k.

Definition. An at-most-k encoding E over x_0 .. x_{m-1} is UP-k-exclusive
if, for every k-subset S, unit propagation on E plus the units S sets
every other x_i false without a conflict.

Theorem. Then weak PHP's hole problem (E plus the verifier's sequential
counter at c = k, with the unit t[m-1][k]) has a RUP refutation of
O(m^k) lines (k fixed), on one hole; the other holes reference it.
Lines, in order of p = 0 .. m-1 (P = {x_0 .. x_p}):
  Z(p, l)    = (-t[p][l])                       for p < l <= k
  A(p, l, U) = (-t[p][l] v OR_{x in P \\ U} x)   for l <= min(p, k-1), U an l-subset of P
  E(p, T)    = (-t[p][k] v OR_{x in T} -x)       for p >= k, T a subset of {x_0 .. x_{p-1}},
               |T| = k-1, k-2, .., 0 (E(p, {}) = (-t[p][k]))
then the empty clause.
Z: both counter alternatives t[p-1][l], t[p-1][l-1] are Z lines (or
counter units at p = 0).
A (counter only, no encoding): negate; if x_p is not in U, the first
counter clause gives t[p-1][l], falsifying A(p-1, l, U); if x_p in U,
U' = U - x_p: A(p-1, l-1, U') gives -t[p-1][l-1], and A(p-1, l, U' + y)
for any y in P_{p-1} \\ U' gives -t[p-1][l] (or Z(p-1, l) when l = p),
falsifying the second counter clause. l = 0: U = {}.
E (uses the encoding once): |T| = k-1: E(p-1, {}) = -t[p-1][k] and the
counter give x_p and t[p-1][k-1]; T + x_p are k true literals, so UP sets
every other x false, and A(p-1, k-1, T) gives -t[p-1][k-1]: conflict.
|T| < k-1: E(p, T + y) for every y in P_{p-1} \\ T sets those y false;
A(p-1, k-1, U) for a (k-1)-superset U of T in P_{p-1} gives
-t[p-1][k-1], and with -t[p-1][k] the second counter clause fails.
Line count: sum_p [ sum_{l<=min(p,k-1)} C(p+1, l) + sum_{j<k} C(p, j) ]
+ O(k^2) = O(m^k).

Measured: UP-k-exclusivity (all k-subsets, n <= 16; sampled 2,000 subsets
above) for V62's subset / Sinz / totalizer and V72's bubble / commander /
order / adder; certificates for k = 2 (n = 8 .. 64) and k = 3 (n = 8 .. 32) where exclusive,
checked by the standalone verifier; line counts against W42 / W43 / W63.

Run from the repository root: python3 -m experiments.claude_w69_up_k_exclusive
Written by Opus (Claude Opus 5.5) for todo.md task W69.
"""
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w46_commander_proof as W46

OUT = Path('experiments/results/w69-up-k-exclusive')
ENC = dict(subset=V62.enc_subset, sinz=V62.enc_sinz, totalizer=V62.enc_totalizer, bubble=V72.enc_bubble,
           commander=V72.enc_commander, order=V72.enc_order, adder=V72.enc_adder)


def php(k, n, enc):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        holes.append((vs, [list(c) for c in ENC[enc](vs, k, fresh)]))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local in holes for c in local]
    gen = V62.wphp if enc in V62.ENC else V72.wphp
    assert raw == [tuple(c) for c in gen(k, n, False, enc)]
    return raw, pigeons, holes


def up(local, units):
    val = {abs(u): u > 0 for u in units}
    changed = True
    while changed:
        changed = False
        for c in local:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            free = [l for l in c if abs(l) not in val]
            if not free:
                return None
            if len(free) == 1:
                val[abs(free[0])] = free[0] > 0
                changed = True
    return val


def k_exclusive(vs, local, k, sample=None, seed=69):
    subsets = combinations(vs, k)
    if sample:
        rng = random.Random(seed)
        subsets = [tuple(rng.sample(vs, k)) for _ in range(sample)]
    for S in subsets:
        val = up(local, S)
        if val is None or any(val.get(v) is not False for v in vs if v not in S):
            return False
    return True


def proof(vs, local, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    t, _ = W46.counter(vs, k + 1, top)
    lines = []
    for p in range(len(vs)):
        P = vs[:p + 1]
        for l in range(p + 1, k + 1):
            lines.append([-t[p][l]])
        for l in range(min(p, k - 1) + 1):
            for U in combinations(P, l):
                lines.append([-t[p][l]] + [x for x in P if x not in U])
        if p >= k:
            for j in range(k - 1, -1, -1):
                for T in combinations(vs[:p], j):
                    lines.append([-t[p][k]] + [-x for x in T])
    lines.append([])
    return lines


def predicted(k, m):
    from math import comb
    total = 0
    for p in range(m):
        total += max(0, k - p)
        total += sum(comb(p + 1, l) for l in range(min(p, k - 1) + 1))
        if p >= k:
            total += sum(comb(p, j) for j in range(k))
    return total + 1


def certificate(k, n, enc):
    raw, pigeons, holes = php(k, n, enc)
    vs0, local0 = holes[0]
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof(vs0, local0, k))]
    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), holes


def earlier(path, enc_key=None):
    p = Path(path)
    if not p.exists():
        return {}
    rows = json.loads(p.read_text()).get('rows', [])
    return {(r['k'], r['n']): r.get('proof_lines') for r in rows if enc_key is None or r.get('encoding', enc_key) == enc_key}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    prev = dict(sinz=earlier('experiments/results/w42-sinz-proof/run.json'),
                totalizer=earlier('experiments/results/w43-totalizer-proof/run.json'),
                commander=earlier('experiments/results/w63-commander-explicit/run.json'))
    rows = []
    for enc in ENC:
        for k in (2, 3):
            for n in (8, 16, 32, 64):
                if k == 3 and n == 64:             # O(m^3): about 2.4M lines per certificate; not built
                    continue
                raw, pigeons, holes = php(k, n, enc)
                vs0, local0 = holes[0]
                excl = k_exclusive(vs0, local0, k, sample=None if n <= 16 else 2000)
                row = dict(encoding=enc, k=k, n=n, m=k * n + 1, clauses=len(raw), up_k_exclusive=excl,
                           exclusivity='all subsets' if n <= 16 else 'sample 2000', predicted_lines=predicted(k, k * n + 1),
                           earlier_proof_lines=prev.get(enc, {}).get((k, n)))
                if excl or n == 8:                 # n = 8: also try the proof where exclusivity fails (expect rejection)
                    _, cert, _ = certificate(k, n, enc)
                    name = f'{enc}_{k}_{n}'
                    V100.write(d, name, raw, cert)
                    row['proof_lines'] = len(cert['holes'][0]['proof'])
                    row['cert'] = name
                rows.append(row)
                print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        if 'cert' in r:
            v = ver[r['cert']]
            r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
