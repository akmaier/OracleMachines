"""V97: `eo_xor` certificates in the standalone verifier.

Emits every UNSAT certificate V96's search finds on V96's families (original
and renamed) in the `oracle-cert-1` format, applies V96's in-run checker,
runs verifier/verify_certificate.py, and a tamper suite:
  drop_group       remove one group (the equations no longer sum to 0 = 1)
  drop_exclusion   remove one pairwise exclusion of a used group from the CNF (re-hashed)
  flip_literal     negate one literal of one group (its clause is not in the source)
  sat_honest       on each even (SAT) control: all of its genuine exactly-one groups
                   (right-hand sides sum to 0, not 1)
Run from the repository root: python3 -m experiments.claude_v97_emit_eo_xor [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V97.
"""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

import experiments.claude_v96_parity_principle as V96

OUT = Path('experiments/results/claude-v97-eo-xor-certificates')
DEFAULT = OUT / 'certs'


def dimacs(clauses):
    nv = max((abs(l) for c in clauses for l in c), default=0)
    return f'p cnf {nv} {len(clauses)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses)


def write(d, name, clauses, groups):
    src = dimacs([list(c) for c in clauses]).encode()
    (d / f'{name}.cnf').write_bytes(src)
    (d / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', kind='eo_xor',
                                                         cnf_sha256=hashlib.sha256(src).hexdigest(),
                                                         groups=groups)))


def verify(d):
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(d)], capture_output=True, text=True)
    return {json.loads(l)['certificate'][:-len('.cert.json')]: json.loads(l)
            for l in out.stdout.splitlines() if l.startswith('{"certificate"')}


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    bad = d.parent / (d.name + '-tampered')
    d.mkdir(parents=True, exist_ok=True)
    bad.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(97)
    rows, tampered = [], {}
    for fam, m, raw, truth in V96.instances():
        cnf = [tuple(c) for c in raw]
        name = f'{fam}_{m}'
        if truth:
            gs = [list(g) for g in V96.groups(cnf)]
            write(bad, f'{name}__sat_honest', cnf, gs)
            tampered[f'{name}__sat_honest'] = 'sat_honest'
            continue
        cert = V96.find(cnf)
        if cert is None:
            rows.append(dict(name=name, status='not_found'))
            continue
        ok = V96.check(cnf, cert)
        write(d, name, cnf, cert['groups'])
        rows.append(dict(name=name, status='emitted', in_run_check=ok, groups=len(cert['groups'])))
        gs = cert['groups']
        write(bad, f'{name}__drop_group', cnf, gs[:-1])
        tampered[f'{name}__drop_group'] = 'drop_group'
        g = gs[rng.randrange(len(gs))]
        a, b = g[0], g[1]
        cnf2 = [c for c in cnf if set(c) != {-a, -b}]
        write(bad, f'{name}__drop_exclusion', cnf2, gs)
        tampered[f'{name}__drop_exclusion'] = 'drop_exclusion'
        gs3 = [list(x) for x in gs]
        gs3[0][0] = -gs3[0][0]
        write(bad, f'{name}__flip_literal', cnf, gs3)
        tampered[f'{name}__flip_literal'] = 'flip_literal'
    ver = verify(d)
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
    tv = verify(bad)
    acc = [n for n, v in tv.items() if v['verified']]
    s = dict(emitted=sum(r['status'] == 'emitted' for r in rows), verified=sum(r.get('verified', False) for r in rows),
             disagreements=[r['name'] for r in rows if r['status'] == 'emitted' and r['in_run_check'] != r['verified']],
             not_found=[r['name'] for r in rows if r['status'] != 'emitted'],
             verify_cpu=round(sum(r.get('verify_cpu') or 0 for r in rows), 3),
             tampered={m: sum(v == m for v in tampered.values()) for m in sorted(set(tampered.values()))},
             tampered_accepted=acc, tampered_rejected=sum(not v['verified'] for v in tv.values()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
