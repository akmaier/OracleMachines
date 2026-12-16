"""AH7: AG9's encoded-hole failures (W6 wphp sinz / bubble / commander / order / adder at n = 64) certified with ONE
capacity proof per hole class plus signed references.

Per source (own process, 60 s CPU cap): AF6.structure (pigeons, holes); each hole's literals ordered by pigeon order,
local clauses and literals in source order; hole classes = equal v4.canon_signed keys. Per class: the first hole carries
AE5.hole_capacity's proof (CDCL + trim against v4's sequential counter, capacity c); every other hole of the class is
{lits, c, local, ref: carrier, signed: true}. Capacities must stay below #pigeons (the Hall set is all pigeons / holes
when fam > sum c; otherwise AF6's matching would be needed -- reported). The oracle-cert-4 certificate is verified by
verifier v4 on the original bytes. Reported: classes, proof lines, search CPU (structure + classes + proofs + build) and
v4 replay CPU, against AG9's per-hole route.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah7_hole_classes W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AH7.
"""
from collections import OrderedDict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ah7-hole-classes')
IDS = ('02582', '02798', '02806', '02830', '02838', '02870', '02894', '02902')


def child(path, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (60, 61))
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae5_new_routes_audit as AE5
    import experiments.claude_af6_hall_fixes as AF6
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(path).read_bytes()
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    fam, holes, rule = AF6.structure(cnf)
    pos = {l: k for k, p in enumerate(fam) for l in p}
    out_holes, classes, proofs = [], OrderedDict(), []
    for h in holes:
        lits = sorted(h['lits'], key=lambda l: pos.get(l, 10 ** 9))
        local = [list(c) for c in h['local']]
        key = V4.canon_signed(lits, [tuple(c) for c in local])
        if key not in classes:
            c, pf = AE5.hole_capacity(dict(lits=lits, local=local))
            if pf is None:
                print(json.dumps(dict(result='no capacity proof', cpu=round(time.process_time() - t0, 3))))
                return
            classes[key] = (len(out_holes), c)
            proofs.append(len(pf))
            out_holes.append(dict(lits=lits, c=c, local=local, counter='sequential', proof=pf))
        else:
            r, c = classes[key]
            out_holes.append(dict(lits=lits, c=c, local=local, counter='sequential', ref=r, signed=True))
    total = sum(h['c'] for h in out_holes)
    if total >= len(fam):
        print(json.dumps(dict(result='capacity not below #pigeons (needs a Hall subset)', cpu=round(time.process_time() - t0, 3))))
        return
    d = Path(work)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                 pigeons=[list(x) for x in fam], holes=out_holes)))
    build = round(time.process_time() - t0, 3)
    t1 = time.process_time()
    ok, why = V4.verify(p)
    print(json.dumps(dict(result='certified' if ok else f'rejected {why}', rule=rule, pigeons=len(fam), holes=len(holes), classes=len(classes),
                          proof_lines=proofs, capacity=total, search_cpu=build, verify_cpu=round(time.process_time() - t1, 3))))


def one(item):
    sid, path, work = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ah7_hole_classes', 'child', path, work, sid], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return dict(id=sid, **(ev[-1] if ev else dict(result='timeout (60 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')))


def main(w6, work):
    import os
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    U = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x251-php-table/w6/run.jsonl')}
    ag9 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag9-c6-certificates/run.jsonl')}
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, [(i, str(Path(w6) / 'src' / f'{i}.cnf'), work) for i in IDS])
    for r in rows:
        r['name'] = U[r['id']]['name']
        r['ag9'] = ag9[r['id']]['result']
        r['within_10s'] = r['result'] == 'certified' and r['search_cpu'] + r['verify_cpu'] < 10
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
