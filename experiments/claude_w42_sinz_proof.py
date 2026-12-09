"""W42: explicit polynomial certificates for weak PHP under the Sinz encoding.

Instance (V62.wphp(k, n, False, 'sinz')): m = k*n + 1 pigeons, n holes;
x(i, j) = i*n + j + 1; pigeon clauses (x(i,0) v ... v x(i,n-1)); for every
hole j, V62.enc_sinz over x(0,j), ..., x(m-1,j) with capacity k: registers
s[i][l] (i = 0..m-2, l = 0..k-1) and clauses
  (-x_0 v s[0][0]), (-s[0][l])                          l >= 1
  (-x_i v s[i][0]), (-s[i-1][0] v s[i][0])              1 <= i <= m-2
  (-x_i v -s[i-1][l-1] v s[i][l]), (-s[i-1][l] v s[i][l])   1 <= l < k
  (-x_i v -s[i-1][k-1])                                 1 <= i <= m-1
The standalone verifier's capacity rule (verifier/verify_certificate.py,
at_least) appends, over the hole literals in the listed order, an
at-least-(k+1) counter t[i][l] on fresh variables with clauses
  (t[m-1][k]), (-t[0][0] v x_0), (-t[0][l])             l >= 1
  (-t[i][0] v t[i-1][0] v x_i)
  (-t[i][l] v t[i-1][l] v x_i), (-t[i][l] v t[i-1][l] v t[i-1][l-1])   l >= 1
and requires a RUP refutation of (local clauses + counter).
Lemma family (in this order, i = 0 .. m-1):
  L(i, l) = (-t[i][l] v s[i][l])     for i <= m-2, 0 <= l <= k-1
  M(i)    = (-t[i][k])
then the empty clause.
  L(0, 0): t00 -> x_0 -> s00.  L(0, l >= 1): t[0][l] is false by a unit.
  L(i, 0): assume t[i][0], -s[i][0]; (-s[i-1][0] v s[i][0]) gives -s[i-1][0];
           L(i-1, 0) gives -t[i-1][0]; the counter gives x_i; (-x_i v s[i][0]) conflicts.
  L(i, l): as L(i, 0), and the second counter clause gives t[i-1][l-1], L(i-1, l-1)
           gives s[i-1][l-1], and (-x_i v -s[i-1][l-1] v s[i][l]) conflicts.
  M(0):    unit (-t[0][k]).
  M(i):    assume t[i][k]; M(i-1) gives -t[i-1][k]; the counter gives x_i and
           t[i-1][k-1]; L(i-1, k-1) gives s[i-1][k-1]; (-x_i v -s[i-1][k-1]) conflicts.
  empty:   the unit t[m-1][k] and M(m-1).
Each line is RUP (unit propagation over at most 5 clauses). Lines:
(m-1)*k + m + 1 = O(k^2 n). Every other hole's local clauses are the same
encoder on its own literals with its own registers, listed in the same order,
so its canonical form equals hole 0's and it may cite it by `ref`.
Certificate size: n holes x |local| = n * O(k m) literals, plus kn+1
pigeon clauses of n literals: O(k^2 n^2), linear in the input's O(k^2 n^2)
literals.

This module builds the certificate from the lemma family (not from V74's
search), checks it with verifier/verify_certificate.py for k = 2, 3 and
n = 8 .. 64, and compares sizes with W32's V74 certificates.

Run from the repository root: python3 -m experiments.claude_w42_sinz_proof
Written by Opus (Claude Opus 5.5) for todo.md task W42.
"""
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100

OUT = Path('experiments/results/w42-sinz-proof')


def instance(k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        start = fresh.n
        vs = [x(i, j) for i in range(m)]
        local = V62.enc_sinz(vs, k, fresh)
        s = [[start + i * k + l + 1 for l in range(k)] for i in range(m - 1)]
        holes.append((vs, [list(c) for c in local], s))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V62.wphp(k, n, False, 'sinz')]
    return raw, pigeons, holes


def lemma_proof(vs, local, s, k):
    m = len(vs)
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    c = k + 1
    t = [[top + i * c + l + 1 for l in range(c)] for i in range(m)]
    lines = []
    for i in range(m):
        if i <= m - 2:
            for l in range(k):
                lines.append([-t[i][l], s[i][l]])
        lines.append([-t[i][k]])
    lines.append([])
    return lines


def certificate(k, n):
    raw, pigeons, holes = instance(k, n)
    vs0, local0, s0 = holes[0]
    proof = lemma_proof(vs0, local0, s0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    w32 = {(r['encoding'], r['k'], r['n']): r for r in json.loads(Path('experiments/results/w32-certificate-growth/run.json').read_text())['rows']
           if r['presentation'] == 'original'}
    for k in (2, 3):
        for n in (8, 16, 32, 64):
            raw, cert, lines = certificate(k, n)
            name = f'sinz_{k}_{n}'
            V100.write(d, name, raw, cert)
            m = k * n + 1
            rows.append(dict(k=k, n=n, m=m, proof_lines=lines, formula_lines=(m - 1) * k + m + 1,
                             cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                             w32_proof_lines=w32.get(('sinz', k, n), {}).get('proof_lines'),
                             w32_cert_bytes=w32.get(('sinz', k, n), {}).get('cert_bytes')))
    ver = V100.verify(d)
    for r in rows:
        v = ver[f'sinz_{r["k"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
