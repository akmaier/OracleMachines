"""S19-12: AQ9 / AR2's Costas route as a union front gate. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k28 = v7k23 (experiments.claude_x257_cdcl_first) with a front gate: AQ9's route (recognition + Welch / Lempel-Golomb /
backtracking construction, model checked on every clause) in a 2 s CPU slice; on SAT its model is written as
NAME.model.json (oracle-model-1) beside NAME.cnf, checked in-process by verify_model, and reported as certified (route
'costas'); on any decline or slice expiry v7k23 runs unchanged.
Sources: AO11's 8 and AN4's 14 frozen blinded sources (regenerated with their generators and blinding seeds, sha256
checked against the manifests). Arms v7k28 and v7k23, one AE6.call each per source, order alternating, v11 replay;
changed rows repeated twice per arm. Prediction: every plain (SAT) member decided by v7k28 within 10 s; prefix (UNSAT)
members unchanged; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_s19_12_v7k28 run WORK
  python3 -m experiments.claude_s19_12_v7k28 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task S19-12.
"""
from collections import Counter
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/s19-12-v7k28')
ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_aq9_costas_route as AQ9
    import experiments.claude_v93_cdcl_slice as V93
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    try:
        r = V93.run_slice(lambda: AQ9.route(cnf), 2.0)
    except (V93.Slice, Exception):
        r = None
    print(json.dumps(dict(attempt='costas', result=r[0] if r else 'slice', cpu=round(time.process_time(), 3))), flush=True)
    if r and r[0] == 'SAT' and AQ9.LAST_MODEL:
        out = Path(outdir)
        h = hashlib.sha256(raw).hexdigest()
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in AQ9.LAST_MODEL.items() if b))))
        ok, why = VM.verify(p)
        if ok:
            print(json.dumps(dict(final='certified', route='costas', answer=True, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
            return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for fam, mod, tag, res in (('AN4', 'experiments.claude_an4_costas', 'an4', 'an4-costas'), ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas')):
        man = {m['canonical_sha256']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for meta, cnf in importlib.import_module(mod).instances():
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            raw = AC17.dimacs(AC17.blind(cnf, f'{tag}:blind:{ch}'))
            assert hashlib.sha256(raw).hexdigest() == man[ch]['sha256']
            p = work / 'src' / f"{man[ch]['name']}.cnf"
            p.write_bytes(raw)
            items.append(dict(family=fam, n=meta['n'], kind=meta['kind'], truth=meta['truth'], name=man[ch]['name'], path=str(p)))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')

    def pair(k, it, tag=''):
        row = dict(family=it['family'], n=it['n'], kind=it['kind'], truth=it['truth'], name=it['name'], run=tag)
        for a in (('v7k28', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k28')):
            nm = f"{it['name']}{tag}__{a}"
            r = AE6.call(ARMS[a], Path(it['path']), certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = dict(load=round(os.getloadavg()[0], 2), **r)
        print(json.dumps(row), flush=True)
        return row
    rows = [pair(k, it) for k, it in enumerate(items)]
    changed = [(k, it) for k, (it, r) in enumerate(zip(items, rows)) if ok(r['v7k28']) != ok(r['v7k23'])]
    rep = [pair(k + j + 1, it, f'_r{j}') for k, it in changed for j in range(2)]
    ans = lambda x: {'model': True, 'cert': False}.get(str(x.get('replay', '')).split(':')[0])
    s = dict(sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             changed=[(r['family'], r['n'], r['kind']) for r in rows if ok(r['v7k28']) != ok(r['v7k23'])],
             stable=[(it['family'], it['n'], it['kind'], all(ok(x['v7k28']) and not ok(x['v7k23']) for x in rep if x['name'] == it['name'])) for k, it in changed],
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r[a]))) for a in ARMS},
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
