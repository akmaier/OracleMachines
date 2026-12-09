"""V64: verifier coverage for capacity-k Hall certificates (V61, V62 / V66).

Emits, in verifier/verify_certificate.py's `oracle-cert-1` format, every UNSAT
certificate that V61 (subset holes) and V66 (per-hole RUP refutations with
canonical-form reuse) produced in their runs, recomputed with their `find`;
the in-run checker is applied to the same certificate. Then runs the
standalone verifier and a tamper suite:
  lower_capacity   lower one counted hole's capacity by 1, so its justification must fail
  raise_capacity   raise every counted hole's capacity by 1, so the sum is no longer below #pigeons
  drop_local       remove one clause from a hole's local list (proof or canonical form breaks)
  truncate_proof   keep only the first half of a carrier / proving hole's refutation
  drop_subset      remove one subset clause from the CNF and re-hash it (the subset check must fail)
Run from the repository root:
  python3 -m experiments.claude_v64_emit_capacity [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V64.
"""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

import experiments.claude_v61_capacity_hall as V61
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v66_hole_reuse as V66

OUT = Path('experiments/results/claude-v64-capacity-certificates')
DEFAULT = OUT / 'certs'


def dimacs(clauses):
    nv = max((abs(l) for c in clauses for l in c), default=0)
    return f'p cnf {nv} {len(clauses)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses)


def write(d, name, raw, holes, pigeons):
    src = dimacs([list(c) for c in raw]).encode()
    (d / f'{name}.cnf').write_bytes(src)
    cert = dict(format='oracle-cert-1', kind='capacity_hall', cnf_sha256=hashlib.sha256(src).hexdigest(),
                pigeons=pigeons, holes=holes)
    (d / f'{name}.cert.json').write_text(json.dumps(cert))


def emit(d):
    rows = []
    v61 = {(r['family'], r['k'], r['size']): r for r in json.loads((V61.OUT / 'run.json').read_text())['rows']}
    for fam, k, n, raw, truth in V61.instances():
        if truth or not v61[(fam, k, n)]['v61']:
            continue
        cnf = [tuple(c) for c in raw]
        cert = V61.find(cnf)
        name = f'v61__{fam}_{k}_{n}'
        if cert is None:
            rows.append(dict(name=name, status='not_reproduced'))
            continue
        holes = [dict(lits=lits, c=c, subsets=True) for lits, c in cert['holes']]
        write(d, name, raw, holes, cert['pigeons'])
        rows.append(dict(name=name, status='emitted', source='v61', in_run_check=V61.check(cnf, cert),
                         holes=len(holes)))
    v66 = {(r['family'], r['k'], r['size']): r for r in json.loads((V66.OUT / 'run.json').read_text())['rows']}
    for fam, k, n, raw, truth in V62.instances():
        if truth or not v66[(fam, k, n)]['v66']:
            continue
        cnf = [tuple(c) for c in raw]
        cert = V66.find(cnf)
        name = f'v66__{fam}_{k}_{n}'
        if cert is None:
            rows.append(dict(name=name, status='not_reproduced'))
            continue
        holes = []
        for h in cert['holes']:
            e = dict(lits=h['vars'], c=h['c'], local=h['local'])
            for key in ('proof', 'ref', 'carrier'):
                if key in h:
                    e[key] = h[key]
            holes.append(e)
        write(d, name, raw, holes, cert['pigeons'])
        rows.append(dict(name=name, status='emitted', source='v66', in_run_check=V66.check(cnf, cert),
                         holes=len(holes), proofs=sum('proof' in h for h in holes)))
    return rows


def tamper(d):
    rng = random.Random(64)
    bad = d.parent / (d.name + '-tampered')
    bad.mkdir(exist_ok=True)
    made = {}
    for cp in sorted(d.glob('*.cert.json')):
        cert = json.loads(cp.read_text())
        base = cp.name[:-len('.cert.json')]
        cnf_text = (d / f'{base}.cnf').read_text()
        holes = cert['holes']
        counted = [i for i, h in enumerate(holes) if not h.get('carrier')]
        proving = [i for i, h in enumerate(holes) if 'proof' in h]
        if holes[0].get('subsets'):
            mode = rng.choice(['lower_capacity', 'raise_capacity', 'drop_subset'])
        else:
            mode = rng.choice(['lower_capacity', 'raise_capacity', 'drop_local', 'truncate_proof'])
        i = rng.choice(counted)
        if mode == 'lower_capacity':
            if holes[i]['c'] == 1:
                mode = 'raise_capacity'
            else:
                holes[i]['c'] -= 1                    # justification for c-1 must fail
        if mode == 'raise_capacity':
            for h in holes:                           # every counted hole one more: sum >= #pigeons
                if not h.get('carrier'):
                    h['c'] += 1
        elif mode == 'drop_local':
            h = holes[i]
            h['local'] = h['local'][1:]
        elif mode == 'truncate_proof':
            h = holes[rng.choice(proving)]
            h['proof'] = h['proof'][:len(h['proof']) // 2]
        elif mode == 'drop_subset':
            h = holes[i]
            lines = cnf_text.splitlines()
            target = sorted(-l for l in h['lits'][:h['c'] + 1])
            keep = [ln for ln in lines if ln.startswith('p') or
                    sorted(int(t) for t in ln.split()[:-1]) != target]
            cnf_text = '\n'.join(keep) + '\n'
            cert['cnf_sha256'] = hashlib.sha256(cnf_text.encode()).hexdigest()
        (bad / f'{base}.cnf').write_text(cnf_text)
        (bad / f'{base}.cert.json').write_text(json.dumps(cert))
        made[base] = mode
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(bad)], capture_output=True, text=True)
    res = [json.loads(l) for l in out.stdout.splitlines() if l.startswith('{"certificate"')]
    return dict(modes={m: sum(v == m for v in made.values()) for m in sorted(set(made.values()))},
                accepted=[(r['certificate'], made[r['certificate'][:-len('.cert.json')]]) for r in res if r['verified']],
                rejected=sum(not r['verified'] for r in res))


def main():
    V62.PER_HOLE = 30.0                     # outside trial(): V66 found these holes within 10 s there
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    d.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = emit(d)
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(d)], capture_output=True, text=True)
    ver = {json.loads(l)['certificate'][:-len('.cert.json')]: json.loads(l)
           for l in out.stdout.splitlines() if l.startswith('{"certificate"')}
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = v and v['verified']
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    t = tamper(d)
    s = dict(emitted=sum(r['status'] == 'emitted' for r in rows), not_reproduced=sum(r['status'] != 'emitted' for r in rows),
             in_run_ok=sum(bool(r.get('in_run_check')) for r in rows), verified=sum(bool(r['verified']) for r in rows),
             disagreements=[r['name'] for r in rows if r['status'] == 'emitted' and bool(r['in_run_check']) != bool(r['verified'])],
             by_source={s_: sum(r.get('source') == s_ for r in rows) for s_ in ('v61', 'v66')},
             proofs_carried=sum(r.get('proofs', 0) for r in rows), holes=sum(r.get('holes', 0) for r in rows),
             verify_cpu=round(sum(r['verify_cpu'] or 0 for r in rows), 2), tamper=t)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
