"""S19-11: AR8's nonogram route as a union front gate. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k29 = v7k23 (experiments.claude_x257_cdcl_first) with a front gate: AR8 / AT12's nonogram route in a 3 s CPU slice;
on SAT its checked assignment (AR8.LAST_MODEL) is written as NAME.model.json beside NAME.cnf, verified in-process by
verify_model and reported as certified (route 'nonogram'); otherwise v7k23 runs unchanged.
Sources: AS5's audit panel (AN8's 220 + AO4, AO11, AN11, AP4, AQ4, AR4; 286 sources, regenerated via AM9.load and
written to WORK/src). Arms v7k29 and v7k23, one AE6.call each per source, order alternating, 3 sources in parallel, v11
replay; changed rows repeated twice per arm. Prediction: AP4's 15 x 15 solvable members gained; no stable loss (the
gate's decline costs up to ~1.7 s on 300k-clause inputs, AS5); 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_s19_11_v7k29 run WORK
  python3 -m experiments.claude_s19_11_v7k29 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task S19-11.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/s19-11-v7k29')
ARMS = {'v7k29': 'experiments.claude_s19_11_v7k29', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ar8_nonogram_route as AR8
    import experiments.claude_v93_cdcl_slice as V93
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    try:
        r = V93.run_slice(lambda: AR8.route(cnf), 3.0)
    except (V93.Slice, Exception):
        r = None
    print(json.dumps(dict(attempt='nonogram', result=r[0] if r else 'slice', cpu=round(time.process_time(), 3))), flush=True)
    if r and r[0] == 'SAT' and AR8.LAST_MODEL:
        out = Path(outdir)
        h = hashlib.sha256(raw).hexdigest()
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in AR8.LAST_MODEL.items() if b))))
        ok, why = VM.verify(p)
        if ok:
            print(json.dumps(dict(final='certified', route='nonogram', answer=True, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
            return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_as5_nonogram_audit as AS5
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for fam, mod, tag, res in AS5.EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    srcs = []
    for it in items:
        cnf, name, truth = AM9.load(it)
        raw = AC17.dimacs(cnf)
        nm = name or hashlib.sha256(raw).hexdigest()[:16]
        p = work / 'src' / f'{nm}.cnf'
        p.write_bytes(raw)
        srcs.append(dict(family=it['family'], name=nm, truth=bool(truth), path=str(p)))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')

    def pair(kit, tag=''):
        k, it = kit
        row = dict(family=it['family'], name=it['name'], truth=it['truth'], run=tag)
        for a in (('v7k29', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k29')):
            nm = f"{it['name']}{tag}__{a}"
            r = AE6.call(ARMS[a], Path(it['path']), certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    load0 = os.getloadavg()
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(srcs)))
    changed = [(k, it) for k, (it, r) in enumerate(zip(srcs, rows)) if ok(r['v7k29']) != ok(r['v7k23'])]
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: pair(*t), [((k + j + 1, it), f'_r{j}') for k, it in changed for j in range(2)]))
    stable = {}
    for k, it in changed:
        w = 'v7k29' if ok(rows[k]['v7k29']) else 'v7k23'
        l_ = 'v7k23' if w == 'v7k29' else 'v7k29'
        reps = [x for x in rep if x['name'] == it['name']]
        stable[it['name']] = dict(family=it['family'], first=w, stable=all(ok(x[w]) and not ok(x[l_]) for x in reps))
    ans = lambda x: {'model': True, 'cert': False}.get(str(x.get('replay', '')).split(':')[0])
    fams = defaultdict(Counter)
    for r in rows:
        fams[r['family']]['sources'] += 1
        for a in ARMS:
            fams[r['family']][a] += ok(r[a])
    s = dict(load=[load0, os.getloadavg()], sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             by_family={f: dict(c) for f, c in sorted(fams.items())},
             stable_gains=sorted(f"{v['family']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k29'),
             stable_losses=sorted(f"{v['family']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k23'),
             unstable=sorted(f"{v['family']}:{k}" for k, v in stable.items() if not v['stable']),
             gate_fired=sum(r['v7k29']['route'] == 'nonogram' for r in rows),
             wrong=sum(ok(r[a]) and ans(r[a]) != r['truth'] for r in rows + rep for a in ARMS))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
