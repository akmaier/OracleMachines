"""V71: tree counters in the standalone verifier; emit V68 / V70 certificates.

verifier/verify_certificate.py's `capacity_hall` kind accepts `counter: tree`
(an at-least totalizer over the hole's literals built by the verifier). This
script re-derives, with V68's / V70's `find`, every UNSAT certificate those
runs decided (V68 on V62's frozen panel; V70 on V69's, the fresh, and V62's
panels), applies the in-run checker, writes the certificates, runs the
standalone verifier and a tamper suite:
  switch_counter   flip one proving hole's counter (sequential <-> tree)
  swap_literals    swap the first two literals of one proving hole (its counter changes)
  truncate_proof   keep the first half of one refutation
  raise_capacity   raise every counted capacity by 1
Run from the repository root: python3 -m experiments.claude_v71_emit_tree [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V71.
"""
import json
from pathlib import Path
import random
import subprocess
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v64_emit_capacity as V64
import experiments.claude_v68_direct_proofs as V68

OUT = Path('experiments/results/claude-v71-tree-certificates')
DEFAULT = OUT / 'certs'


def holes_out(cert):
    out = []
    for h in cert['holes']:
        e = dict(lits=h['vars'], c=h['c'], local=h['local'], counter=h.get('counter', 'sequential'))
        for key in ('proof', 'ref', 'carrier'):
            if key in h:
                e[key] = h[key]
        out.append(e)
    return out


def sources():
    yield from (('v68', f'{f}_{k}_{n}', raw, (f, k, n)) for f, k, n, raw, truth in V62.instances() if not truth)
    p70 = Path('experiments/results/claude-v70-robust-holes/run.json')
    if p70.exists():
        import experiments.claude_v69_timetabling as V69
        import experiments.claude_v70_robust_holes as V70
        yield from (('v70', f'v69_a{a}_k{k}_n{nz}_{s}', raw, ('v69', f'a{a}_k{k}_n{nz}_{s}'))
                    for a, k, nz, s, sat, raw in V69.instances() if not sat)
        yield from (('v70', f'fresh_a{a}_k{k}_n{nz}_{s}', raw, ('fresh', f'a{a}_k{k}_n{nz}_{s}'))
                    for a, k, nz, s, sat, raw in V70.fresh() if not sat)


def decided():
    d68 = {(r['family'], r['k'], r['size']) for r in json.loads((V68.OUT / 'run.json').read_text())['rows']
           if not r['truth'] and r['v68']}
    p70 = Path('experiments/results/claude-v70-robust-holes/run.json')
    d70 = set()
    if p70.exists():
        d70 = {(r['set'], r['name']) for r in json.loads(p70.read_text())['rows'] if not r['truth'] and r['v70']}
    return d68, d70


def tamper(d):
    rng = random.Random(71)
    bad = d.parent / (d.name + '-tampered')
    bad.mkdir(exist_ok=True)
    made = {}
    for cp in sorted(d.glob('*.cert.json')):
        cert = json.loads(cp.read_text())
        base = cp.name[:-len('.cert.json')]
        holes = cert['holes']
        proving = [i for i, h in enumerate(holes) if 'proof' in h]
        mode = rng.choice(['switch_counter', 'swap_literals', 'truncate_proof', 'raise_capacity'])
        if not proving:
            mode = 'raise_capacity'
        if mode == 'switch_counter':
            h = holes[rng.choice(proving)]
            h['counter'] = 'tree' if h.get('counter', 'sequential') == 'sequential' else 'sequential'
        elif mode == 'swap_literals':
            h = holes[rng.choice(proving)]
            h['lits'][0], h['lits'][1] = h['lits'][1], h['lits'][0]
        elif mode == 'truncate_proof':
            h = holes[rng.choice(proving)]
            h['proof'] = h['proof'][:len(h['proof']) // 2]
        else:
            for h in holes:
                if not h.get('carrier'):
                    h['c'] += 1
        (bad / f'{base}.cnf').write_bytes((d / f'{base}.cnf').read_bytes())
        (bad / f'{base}.cert.json').write_text(json.dumps(cert))
        made[base] = mode
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(bad)], capture_output=True, text=True)
    res = [json.loads(l) for l in out.stdout.splitlines() if l.startswith('{"certificate"')]
    return dict(modes={m: sum(v == m for v in made.values()) for m in sorted(set(made.values()))},
                accepted=[(r['certificate'], made[r['certificate'][:-len('.cert.json')]]) for r in res if r['verified']],
                rejected=sum(not r['verified'] for r in res))


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    d.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    d68, d70 = decided()
    import experiments.claude_v70_robust_holes as V70
    rows = []
    for src, name, raw, key in sources():
        if (src == 'v68' and key not in d68) or (src == 'v70' and key not in d70):
            continue
        cnf = [tuple(c) for c in raw]
        mod = V68 if src == 'v68' else V70
        cert = mod.find(cnf)
        full = f'{src}__{name}'
        if cert is None:
            rows.append(dict(name=full, status='not_reproduced'))
            continue
        V64.write(d, full, raw, holes_out(cert), cert['pigeons'])
        rows.append(dict(name=full, status='emitted', source=src, in_run_check=V68.check(cnf, cert),
                         tree=sum(h.get('counter') == 'tree' for h in cert['holes'])))
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(d)], capture_output=True, text=True)
    ver = {json.loads(l)['certificate'][:-len('.cert.json')]: json.loads(l)
           for l in out.stdout.splitlines() if l.startswith('{"certificate"')}
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    t = tamper(d)
    s = dict(emitted=sum(r['status'] == 'emitted' for r in rows), not_reproduced=[r['name'] for r in rows if r['status'] != 'emitted'],
             in_run_ok=sum(bool(r.get('in_run_check')) for r in rows), verified=sum(r['verified'] for r in rows),
             with_tree_holes=sum(r.get('tree', 0) > 0 for r in rows),
             disagreements=[r['name'] for r in rows if r['status'] == 'emitted' and bool(r['in_run_check']) != r['verified']],
             by_source={x: sum(r.get('source') == x for r in rows) for x in ('v68', 'v70')},
             verify_cpu=round(sum(r['verify_cpu'] or 0 for r in rows), 2), tamper=t)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    V62.PER_HOLE = 30.0
    main()
