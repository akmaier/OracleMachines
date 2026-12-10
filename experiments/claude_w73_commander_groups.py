"""W73: W70's decision-list lemmas beyond V72's commander group size.

W70's argument needs, per group G, commanders c_i for i = 1 .. min(k + 1, |G|)
with all subset clauses, and the register chain; V72 fixes |G| = k + 2.
Here the same commander-with-registers encoding (W46's construction) with
group size g = 3 .. k + 4 (so the last group may be a single literal), and
weak PHP(kn + 1, n) built from it. W70's proof generator is applied
unchanged; each certificate is checked by the standalone verifier.
Also: g = 2 for k >= 2 (groups smaller than k + 1, so c_{l+1} does not
exist for large l; W70's argument uses c_{l+1} only when j = l < |G|,
so it should still apply) -- reported as found.
(A two-level commander is not built; see the doc.)

Run from the repository root: python3 -m experiments.claude_w73_commander_groups
Written by Opus (Claude Opus 5.5) for todo.md task W73.
"""
from itertools import combinations
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w70_commander_small as W70

OUT = Path('experiments/results/w73-commander-groups')


def commander_g(vs, k, fresh, g):
    groups = [vs[i:i + g] for i in range(0, len(vs), g)]
    out, cs = [], []
    for G in groups:
        c = [fresh() for _ in range(min(k + 1, len(G)))]
        for j in range(1, len(c) + 1):
            for S in combinations(G, j):
                out.append(tuple(-x for x in S) + (c[j - 1],))
        cs.append(c)
    prev, regs = None, []
    for c in cs:
        Rh = [fresh() for _ in range(k + 1)]
        for j in range(1, k + 2):
            if prev is not None:
                out.append((-prev[j - 1], Rh[j - 1]))
            for i in range(1, len(c) + 1):
                if i == j:
                    out.append((-c[i - 1], Rh[j - 1]))
                elif i < j and prev is not None:
                    out.append((-prev[j - i - 1], -c[i - 1], Rh[j - 1]))
        regs.append(Rh)
        prev = Rh
    out.append((-prev[k],))
    return out, groups, regs


def certificate(k, n, g):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, groups, regs = commander_g(vs, k, fresh, g)
        holes.append((vs, [list(c) for c in local], groups, regs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for h in holes for c in h[1]]
    vs0, local0, groups0, regs0 = holes[0]
    proof = W70.small_proof(vs0, local0, groups0, regs0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=h[0], c=k, local=h[1], counter='sequential', ref=0) for h in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof), [len(G) for G in groups0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for k in (2, 3, 4):
        for g in range(2, k + 5):
            for n in (8, 16, 32, 64):
                raw, cert, lines, sizes = certificate(k, n, g)
                name = f'k{k}_g{g}_n{n}'
                V100.write(d, name, raw, cert)
                rows.append(dict(k=k, g=g, n=n, m=k * n + 1, last_group=sizes[-1], proof_lines=lines, clauses=len(raw),
                                 cert=name, cert_bytes=(d / f'{name}.cert.json').stat().st_size))
                print(json.dumps(rows[-1]), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[r['cert']]
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    s = dict(n=len(rows), verified=sum(r['verified'] for r in rows),
             rejected=[(r['k'], r['g'], r['n'], r['reason']) for r in rows if not r['verified']])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
