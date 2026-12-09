"""W46: certificates for weak PHP under the commander encoding.

V72's commander at-most-k over x_0..x_{m-1}: groups of g = k + 2 literals;
per group commander variables c_j (j = 1 .. min(k+1, |G|)) with clauses
(-x_S v c_j) for every j-subset S; a chain of registers R_h[l]
(l = 0..k, 'at least l+1 among groups 0..h') with (-R_{h-1}[l] v R_h[l]),
(-c_{l+1} v R_h[l]), (-R_{h-1}[l-i] v -c_i v R_h[l]); the unit (-R_last[k]).
The verifier's sequential counter t[i][l] over the hole literals in order.
Invariants (explicit): at each group's last position e_h,
  L(h, l) = (-t[e_h][l] v R_h[l])        l = 0..k
then the empty clause (t[m-1][k] unit, L(last, k), the encoder unit).
Step proofs (constant-size gadgets, k fixed): for group h, V89's CDCL
refutes  gadget(h) + {t[e_h][l], -R_h[l]}  where gadget(h) = group h's
encoder clauses (commander + chain step) + the counter clauses of the
group's positions + L(h-1, .) as clauses; its RUP lines, extended by the
negated assumptions (-t[e_h][l] v R_h[l] v line), are emitted before L(h, l).
Every line is checked by the standalone verifier (verifier/verify_certificate.py)
inside the certificate, so the gadget search affects only proof length.
Size: n_groups x (k+1) gadget proofs of size depending on k only: O(m)
lines for fixed k.

Run from the repository root: python3 -m experiments.claude_w46_commander_proof
Written by Opus (Claude Opus 5.5) for todo.md task W46.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100

OUT = Path('experiments/results/w46-commander-proof')


def commander_with_regs(vs, k, fresh):
    n = len(vs)
    g = k + 2
    groups = [vs[i:i + g] for i in range(0, n, g)]
    out, cs, gclauses = [], [], []
    for G in groups:
        c = [fresh() for _ in range(min(k + 1, len(G)))]
        cl = []
        for j in range(1, len(c) + 1):
            for S in combinations(G, j):
                cl.append(tuple(-x for x in S) + (c[j - 1],))
        out += cl
        gclauses.append(cl)
        cs.append(c)
    prev, regs, chain = None, [], []
    for h, c in enumerate(cs):
        Rh = [fresh() for _ in range(k + 1)]
        cl = []
        for j in range(1, k + 2):
            if prev is not None:
                cl.append((-prev[j - 1], Rh[j - 1]))
            for i in range(1, len(c) + 1):
                if i == j:
                    cl.append((-c[i - 1], Rh[j - 1]))
                elif i < j and prev is not None:
                    cl.append((-prev[j - i - 1], -c[i - 1], Rh[j - 1]))
        out += cl
        chain.append(cl)
        regs.append(Rh)
        prev = Rh
    out.append((-prev[k],))
    return out, groups, gclauses, chain, regs


def counter(vs, c, top):
    n = len(vs)
    t = [[top + i * c + j + 1 for j in range(c)] for i in range(n)]
    out = {i: [] for i in range(n)}
    out[0] = [[-t[0][0], vs[0]]] + [[-t[0][j]] for j in range(1, c)]
    for i in range(1, n):
        out[i].append([-t[i][0], t[i - 1][0], vs[i]])
        for j in range(1, c):
            out[i] += [[-t[i][j], t[i - 1][j], vs[i]], [-t[i][j], t[i - 1][j], t[i - 1][j - 1]]]
    return t, out


def lemma_proof(vs, local, groups, gclauses, chain, regs, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    t, cnt = counter(vs, k + 1, top)
    lines, prev_L, end = [], [], -1
    for h, G in enumerate(groups):
        start, end = end + 1, end + len(G)
        gadget = [tuple(c) for c in gclauses[h]] + [tuple(c) for c in chain[h]]
        for i in range(start, end + 1):
            gadget += [tuple(c) for c in cnt[i]]
        gadget += [tuple(c) for c in prev_L]
        cur_L = []
        for l in range(k + 1):
            st, proof = V89.cdcl(gadget + [(t[end][l],), (-regs[h][l],)], Counter())
            assert st == 'UNSAT', (h, l)
            for line in proof:
                if line:
                    lines.append(list(line) + [-t[end][l], regs[h][l]])
            lem = [-t[end][l], regs[h][l]]
            lines.append(lem)
            cur_L.append(lem)
        prev_L = cur_L
    lines.append([])
    return lines


def certificate(k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, groups, gcl, chain, regs = commander_with_regs(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], groups, gcl, chain, regs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for h in holes for c in h[1]]
    assert raw == [tuple(c) for c in V72.wphp(k, n, False, 'commander')]
    vs0, local0, groups0, gcl0, chain0, regs0 = holes[0]
    proof = lemma_proof(vs0, local0, groups0, gcl0, chain0, regs0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=h[0], c=k, local=h[1], counter='sequential', ref=0) for h in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w32 = {(r['encoding'], r['k'], r['n']): r for r in json.loads(Path('experiments/results/w32-certificate-growth/run.json').read_text())['rows']
           if r['presentation'] == 'original'}
    rows = []
    for k in (2, 3):
        for n in (8, 16, 32, 64):
            raw, cert, lines = certificate(k, n)
            name = f'commander_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, proof_lines=lines, cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                             w32_proof_lines=w32.get(('commander', k, n), {}).get('proof_lines')))
    ver = V100.verify(d)
    for r in rows:
        v = ver[f'commander_{r["k"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
