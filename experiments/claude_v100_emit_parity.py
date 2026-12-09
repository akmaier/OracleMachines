"""V100: verifier coverage for parity certificates with RUP exclusions (V98) and exactly-k groups (V99).

Emits, in the `oracle-cert-1` format, every UNSAT certificate of
  * V98's encoded-at-most-one matchings and odd exact covers: `eo_xor` with
    "rup_exclusions": true (exclusions derived by unit propagation);
  * V99's even-colouring instances: `ek_xor`;
runs verifier/verify_certificate.py and a tamper suite:
  drop_group      remove one group
  flip_literal    negate one literal of one group
  shift_k         (ek_xor) change one group's k by one
  sat_honest      on every SAT control: all genuine groups found there
Run from the repository root: python3 -m experiments.claude_v100_emit_parity [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V100.
"""
from collections import Counter
from itertools import combinations
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v96_parity_principle as V96
import experiments.claude_v98_parity_heldout as V98
import experiments.claude_v99_even_colouring as V99
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v100-parity-certificates')
DEFAULT = OUT / 'certs'


def dimacs(clauses):
    nv = max((abs(l) for c in clauses for l in c), default=0)
    return f'p cnf {nv} {len(clauses)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses)


def write(d, name, clauses, cert):
    src = dimacs([list(c) for c in clauses]).encode()
    (d / f'{name}.cnf').write_bytes(src)
    (d / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1',
                                                         cnf_sha256=hashlib.sha256(src).hexdigest(), **cert)))


def prepass_groups(cnf):
    cs = {frozenset(c) for c in cnf}
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    gs = []
    for c in cnf:
        if 2 <= len(c) <= 40 and len({abs(l) for l in c}) == len(c) and \
                all(frozenset((-a, -b)) in cs or e.assumptions_conflict([a, b]) for a, b in combinations(c, 2)):
            gs.append(tuple(c))
    return list(dict.fromkeys(gs))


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
    rows, tampered = [], {}
    for fam, m, raw, truth in V98.instances():
        cnf = [tuple(c) for c in raw]
        name = f'v98__{fam}_{m}'
        gs = prepass_groups(cnf)
        if truth:
            if gs:
                write(bad, f'{name}__sat_honest', cnf, dict(kind='eo_xor', rup_exclusions=True, groups=[list(g) for g in gs]))
                tampered[f'{name}__sat_honest'] = 'sat_honest'
            continue
        sel = V40.solve([V96.equation(g) for g in gs]) if gs else None
        if sel is None:
            rows.append(dict(name=name, status='not_found'))
            continue
        groups = [list(gs[i]) for i in sel]
        write(d, name, cnf, dict(kind='eo_xor', rup_exclusions=True, groups=groups))
        rows.append(dict(name=name, status='emitted', kind='eo_xor', groups=len(groups)))
        write(bad, f'{name}__drop_group', cnf, dict(kind='eo_xor', rup_exclusions=True, groups=groups[:-1]))
        tampered[f'{name}__drop_group'] = 'drop_group'
        g2 = [list(g) for g in groups]
        g2[0][0] = -g2[0][0]
        write(bad, f'{name}__flip_literal', cnf, dict(kind='eo_xor', rup_exclusions=True, groups=g2))
        tampered[f'{name}__flip_literal'] = 'flip_literal'
    for fam, v, raw, truth in V99.instances():
        cnf = [tuple(c) for c in raw]
        name = f'v99__{fam}_{v}'
        if truth:
            gs = V99.groups(cnf)
            if gs:
                write(bad, f'{name}__sat_honest', cnf, dict(kind='ek_xor', groups=[[list(l), k] for l, k in gs]))
                tampered[f'{name}__sat_honest'] = 'sat_honest'
            continue
        cert = V99.find(cnf)
        if cert is None:
            rows.append(dict(name=name, status='not_found'))
            continue
        ok = V99.check(cnf, cert)
        write(d, name, cnf, dict(kind='ek_xor', groups=cert['groups']))
        rows.append(dict(name=name, status='emitted', kind='ek_xor', in_run_check=ok, groups=len(cert['groups'])))
        write(bad, f'{name}__drop_group', cnf, dict(kind='ek_xor', groups=cert['groups'][:-1]))
        tampered[f'{name}__drop_group'] = 'drop_group'
        g2 = [[list(l), k] for l, k in cert['groups']]
        g2[0][1] += 1
        write(bad, f'{name}__shift_k', cnf, dict(kind='ek_xor', groups=g2))
        tampered[f'{name}__shift_k'] = 'shift_k'
    ver = verify(d)
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    tv = verify(bad)
    s = dict(emitted=dict(Counter(r.get('kind') for r in rows if r['status'] == 'emitted')),
             verified=dict(Counter(r.get('kind') for r in rows if r.get('verified'))),
             not_found=[r['name'] for r in rows if r['status'] != 'emitted'],
             disagreements=[r['name'] for r in rows if 'in_run_check' in r and r['in_run_check'] != r['verified']],
             failed=[(r['name'], r['reason']) for r in rows if r['status'] == 'emitted' and not r['verified']],
             verify_cpu=round(sum(r.get('verify_cpu') or 0 for r in rows), 2),
             tampered={m: sum(v == m for v in tampered.values()) for m in sorted(set(tampered.values()))},
             tampered_accepted=[n for n, v in tv.items() if v['verified']],
             tampered_rejected=sum(not v['verified'] for v in tv.values()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
