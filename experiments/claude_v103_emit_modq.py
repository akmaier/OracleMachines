"""V103: `eo_modq` certificates in the standalone verifier.

Emits V101's UNSAT certificates (Count_3 families, original and renamed) in
the `oracle-cert-1` format, runs verifier/verify_certificate.py and a tamper
suite:
  drop_group       remove one group
  shift_coef       change one group's coefficient by one
  wrong_q          claim q = 2 (the mod-3 combination need not vanish mod 2)
  sat_honest       on every SAT control: all groups with coefficient 1
Run from the repository root: python3 -m experiments.claude_v103_emit_modq [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V103.
"""
import json
from pathlib import Path
import sys

import experiments.claude_v100_emit_parity as V100
import experiments.claude_v101_count3 as V101

OUT = Path('experiments/results/claude-v103-modq-certificates')
DEFAULT = OUT / 'certs'


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    bad = d.parent / (d.name + '-tampered')
    d.mkdir(parents=True, exist_ok=True)
    bad.mkdir(parents=True, exist_ok=True)
    rows, tampered = [], {}
    for fam, n, raw, truth in V101.instances():
        cnf = [tuple(c) for c in raw]
        name = f'{fam}_{n}'
        if truth:
            gs = V101.groups(cnf)
            V100.write(bad, f'{name}__sat_honest', cnf, dict(kind='eo_modq', q=3, groups=[[list(g), 1] for g in gs]))
            tampered[f'{name}__sat_honest'] = 'sat_honest'
            continue
        cert = V101.find(cnf)
        if cert is None:
            rows.append(dict(name=name, status='not_found'))
            continue
        ok = V101.check(cnf, cert)
        V100.write(d, name, cnf, dict(kind='eo_modq', q=3, groups=cert['groups']))
        rows.append(dict(name=name, status='emitted', in_run_check=ok, groups=len(cert['groups'])))
        V100.write(bad, f'{name}__drop_group', cnf, dict(kind='eo_modq', q=3, groups=cert['groups'][:-1]))
        g2 = [[list(g), c] for g, c in cert['groups']]
        g2[0][1] = (g2[0][1] + 1) % 3 or 1
        V100.write(bad, f'{name}__shift_coef', cnf, dict(kind='eo_modq', q=3, groups=g2))
        V100.write(bad, f'{name}__wrong_q', cnf, dict(kind='eo_modq', q=2, groups=cert['groups']))
        for m in ('drop_group', 'shift_coef', 'wrong_q'):
            tampered[f'{name}__{m}'] = m
    ver = V100.verify(d)
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
    tv = V100.verify(bad)
    s = dict(emitted=sum(r['status'] == 'emitted' for r in rows), verified=sum(r.get('verified', False) for r in rows),
             disagreements=[r['name'] for r in rows if r['status'] == 'emitted' and r['in_run_check'] != r['verified']],
             not_found=[r['name'] for r in rows if r['status'] != 'emitted'],
             verify_cpu=round(sum(r.get('verify_cpu') or 0 for r in rows), 2),
             tampered={m: sum(v == m for v in tampered.values()) for m in sorted(set(tampered.values()))},
             tampered_accepted=[(n, tampered.get(n)) for n, v in tv.items() if v['verified']],
             tampered_rejected=sum(not v['verified'] for v in tv.values()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
