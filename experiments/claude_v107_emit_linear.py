"""V107: `linear_modq` certificates in the standalone verifier.

Emits V105's UNSAT certificates (Tseitin mod 3, original and renamed) in the
`oracle-cert-1` format (vertices refer to groups by index), runs
verifier/verify_certificate.py and a tamper suite:
  wrong_charge     shift one vertex term's c by one
  foreign_clause   add a clause that is not in the source to a vertex's local list
  wrong_mult       change one term's multiplier
  sat_honest       on every SAT control: all its valid edge and vertex equations
                   with multiplier 1 (they do not sum to 0 = nonzero)
Run from the repository root: python3 -m experiments.claude_v107_emit_linear [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V107.
"""
import json
from pathlib import Path
import sys

import experiments.claude_v100_emit_parity as V100
import experiments.claude_v105_tseitin_mod3 as V105

OUT = Path('experiments/results/claude-v107-linear-certificates')
DEFAULT = OUT / 'certs'


def to_file(cert):
    gindex = {tuple(g): i for i, g in enumerate(cert['groups'])}
    verts = [[[gindex[tuple(g)] for g in gs], local] for gs, local in cert['vertices']]
    return dict(kind='linear_modq', q=cert['q'], groups=cert['groups'], vertices=verts, terms=cert['terms'])


def honest(cnf):
    groups, verts = V105.structure(cnf)
    terms = [dict(kind='edge', index=i, coef={str(l): 1 for l in g}, c=1, mult=1) for i, g in enumerate(groups)]
    for vi, (gs, local) in enumerate(verts):
        for coef, c in V105.vertex_equations(gs, local):
            terms.append(dict(kind='vertex', index=vi, coef={str(l): a for l, a in coef.items()}, c=c, mult=1))
    return to_file(dict(q=3, groups=[list(g) for g in groups], terms=terms,
                        vertices=[[[list(g) for g in gs], [list(c) for c in local]] for gs, local in verts]))


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    bad = d.parent / (d.name + '-tampered')
    d.mkdir(parents=True, exist_ok=True)
    bad.mkdir(parents=True, exist_ok=True)
    rows, tampered = [], {}
    for fam, v, raw, truth in V105.instances():
        cnf = [tuple(c) for c in raw]
        name = f'{fam}_{v}'
        if truth:
            V100.write(bad, f'{name}__sat_honest', cnf, honest(cnf))
            tampered[f'{name}__sat_honest'] = 'sat_honest'
            continue
        cert = V105.find(cnf)
        if cert is None:
            rows.append(dict(name=name, status='not_found'))
            continue
        ok = V105.check(cnf, cert)
        f = to_file(cert)
        V100.write(d, name, cnf, f)
        rows.append(dict(name=name, status='emitted', in_run_check=ok, terms=len(f['terms'])))
        vt = next((i for i, t in enumerate(f['terms']) if t['kind'] == 'vertex'), None)
        if vt is not None:
            g = json.loads(json.dumps(f))
            g['terms'][vt]['c'] = (g['terms'][vt]['c'] + 1) % 3
            V100.write(bad, f'{name}__wrong_charge', cnf, g)
            tampered[f'{name}__wrong_charge'] = 'wrong_charge'
            g = json.loads(json.dumps(f))
            vi = g['terms'][vt]['index']
            top = max(abs(l) for c in cnf for l in c)
            g['vertices'][vi][1].append([top + 1, top + 2])
            V100.write(bad, f'{name}__foreign_clause', cnf, g)
            tampered[f'{name}__foreign_clause'] = 'foreign_clause'
        g = json.loads(json.dumps(f))
        g['terms'][0]['mult'] = (g['terms'][0]['mult'] + 1) % 3 or 1
        V100.write(bad, f'{name}__wrong_mult', cnf, g)
        tampered[f'{name}__wrong_mult'] = 'wrong_mult'
    ver = V100.verify(d)
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    tv = V100.verify(bad)
    s = dict(emitted=sum(r['status'] == 'emitted' for r in rows), verified=sum(r.get('verified', False) for r in rows),
             disagreements=[r['name'] for r in rows if r['status'] == 'emitted' and r['in_run_check'] != r['verified']],
             failed=[(r['name'], r['reason']) for r in rows if r['status'] == 'emitted' and not r['verified']],
             not_found=[r['name'] for r in rows if r['status'] != 'emitted'],
             verify_cpu=round(sum(r.get('verify_cpu') or 0 for r in rows), 2),
             tampered={m: sum(x == m for x in tampered.values()) for m in sorted(set(tampered.values()))},
             tampered_accepted=[(n, tampered.get(n)) for n, x in tv.items() if x['verified']],
             tampered_rejected=sum(not x['verified'] for x in tv.values()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
