"""W78: shorter proofs for UP-k-exclusive at-most-k encodings.

W69's generic refutation has counter lemmas A(p, l, U) at every level and
E(p, T) for |T| = k-1 .. 0. A greedy deletion (k = 2, n = 8; subset, Sinz,
totalizer and order alike) kept only E(p, {x_i}) with i <= p - 2. The
pattern below generalises it: no counter lemmas at all.

Lines (P_p = x_0 .. x_p; T in lexicographic order of positions):
  E(p, T) = (-t[p][k] v OR_{x in T} -x)  for p = 0 .. m-1, T a (k-1)-subset of
                                         x_0 .. x_{p-2}
  tail:     E(m-1, T) for |T| = k-2, .., 0, T a subset of x_0 .. x_{m-3}
  then the empty clause.
Why E(p, T) is RUP (assume t[p][k] and T; let b = max position in T):
  * earlier lines at the same p, E(p, T') with T' lexicographically
    smaller and sharing all but one element with T, falsify every x_j,
    j < b, j not in T (with T's other members true) -- so every literal
    up to b is fixed;
  * unit propagation then evaluates the verifier's counter FORWARD exactly
    up to b: (-t[0][0] v x_0), (-t[0][j]) and (-t[q][l] v t[q-1][l] v x_q),
    (-t[q][l] v t[q-1][l] v t[q-1][l-1]) give -t[q][l] whenever fewer than
    l + 1 of x_0 .. x_q are true;
  * -t[p-1][k]: if b <= p-3 it is E(p-1, T); if b = p-2 it follows forward
    (t[b][k-1] and t[b][k] are false, so t[p-1][k] is too);
  * the counter clauses of t[p][k] then give x_p and t[p-1][k-1]; T + x_p
    are k true literals, so UP-k-exclusivity sets every other literal
    false, the forward evaluation gives -t[p-1][k-1]: conflict.
The tail and the empty clause: with t[m-1][k] true, the tail lines from
|T| = k-2 down to 0 are justified the same way (the top lines E(m-1, .)
force the remaining literals once k-1 of them are true), and E(m-1, {})
contradicts the unit t[m-1][k].
Lines: C(m-1, k) + sum_{j<k-1} C(m-2, j) + 1 = O(m^k / k!), against W69's
roughly 2 C(m, k).

Measured: certificates for the six UP-k-exclusive encodings of W69 (subset,
Sinz, totalizer, bubble, commander, order), k = 2 (n = 8..64) and k = 3
(n = 8..16); standalone verifier; lines against W69's formula and the
encoding-specific proofs (W42, W43, W70) where recorded.
Run from the repository root: python3 -m experiments.claude_w78_short_up_k
Written by Opus (Claude Opus 5.5) for todo.md task W78.
"""
from itertools import combinations
from math import comb
import json
from pathlib import Path

import experiments.claude_v100_emit_parity as V100
import experiments.claude_w46_commander_proof as W46
import experiments.claude_w69_up_k_exclusive as W69

OUT = Path('experiments/results/w78-short-up-k')
ENCS = ('subset', 'sinz', 'totalizer', 'bubble', 'commander', 'order')


def proof(vs, local, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    t, _ = W46.counter(vs, k + 1, top)
    m = len(vs)
    lines = []
    for p in range(m):
        for T in combinations(vs[:max(0, p - 1)], k - 1):
            lines.append([-t[p][k]] + [-x for x in T])
    for j in range(k - 2, -1, -1):
        for T in combinations(vs[:m - 2], j):
            lines.append([-t[m - 1][k]] + [-x for x in T])
    return lines + [[]]


def predicted(k, m):
    return comb(m - 1, k) + sum(comb(m - 2, j) for j in range(k - 1)) + 1


def certificate(k, n, enc):
    raw, pigeons, holes = W69.php(k, n, enc)
    vs0, local0 = holes[0]
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof(vs0, local0, k))]
    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def earlier():
    out = {}
    for tag, path in (('w42', 'experiments/results/w42-sinz-proof/run.json'),
                      ('w43', 'experiments/results/w43-totalizer-proof/run.json'),
                      ('w70', 'experiments/results/w70-commander-small/run.json')):
        p = Path(path)
        if p.exists():
            for r in json.loads(p.read_text()).get('rows', []):
                if 'k' in r and 'n' in r and r.get('proof_lines'):
                    out[(tag, r['k'], r['n'])] = r['proof_lines']
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    prev = earlier()
    special = dict(sinz='w42', totalizer='w43', commander='w70')
    rows = []
    for enc in ENCS:
        for k, ns in ((2, (8, 16, 32, 64)), (3, (8, 12, 16))):
            for n in ns:
                raw, cert = certificate(k, n, enc)
                name = f'{enc}_{k}_{n}'
                V100.write(d, name, raw, cert)
                m = k * n + 1
                rows.append(dict(encoding=enc, k=k, n=n, m=m, proof_lines=len(cert['holes'][0]['proof']),
                                 predicted=predicted(k, m), w69_lines=W69.predicted(k, m),
                                 specific_lines=prev.get((special.get(enc), k, n)), cert=name))
                print(json.dumps(rows[-1]), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[r['cert']]
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    s = dict(n=len(rows), verified=sum(r['verified'] for r in rows),
             rejected=[(r['encoding'], r['k'], r['n'], r['reason']) for r in rows if not r['verified']])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
