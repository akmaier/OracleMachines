"""T19-05: AS2 / AT8's Latin route as a union front gate. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k32 = v7k23 (experiments.claude_x257_cdcl_first) with a front gate: the Latin route (AS2.route with AT8's
incremental arc consistency, PROBE off) in a 3 s CPU slice; on SAT its model (AS2's module-level LAST_MODEL, the
checked assignment) is written as NAME.model.json, verified in-process by verify_model, and reported as certified
(route 'latin'); otherwise (decline, 'no solution', slice expiry) v7k23 runs unchanged -- the route's 'no solution' is
not certified, so UNSAT stays with the union.
Sources: AR4's 20 and AS9's 12 frozen Futoshiki sources (SCRATCH/ar4/src, SCRATCH/as9/src, sha256 checked against the
manifests). Arms v7k32 and v7k23, one AE6.call each per source, order alternating, v11 replay; changed rows repeated twice.
Prediction: AS9 n = 11 k = 0 SAT gained; every SAT member decided by the gate; no loss; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_t19_05_v7k32 run SCRATCH WORK
  python3 -m experiments.claude_t19_05_v7k32 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task T19-05.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-05-v7k32')
ARMS = {'v7k32': 'experiments.claude_t19_05_v7k32', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_v93_cdcl_slice as V93
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    AS2.LAST_MODEL = None
    try:
        r = V93.run_slice(lambda: AS2.route(cnf), 3.0)
    except (V93.Slice, Exception):
        r = None
    print(json.dumps(dict(attempt='latin', result=r[0] if r else 'slice', cpu=round(time.process_time(), 3))), flush=True)
    if r and r[0] == 'SAT' and getattr(AS2, 'LAST_MODEL', None):
        out = Path(outdir)
        h = hashlib.sha256(raw).hexdigest()
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in AS2.LAST_MODEL.items() if b))))
        ok, why = VM.verify(p)
        if ok:
            print(json.dumps(dict(final='certified', route='latin', answer=True, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
            return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for res, d in (('ar4-futoshiki', 'ar4'), ('as9-futoshiki-large', 'as9')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            p = scratch / d / 'src' / f"{m['name']}.cnf"
            assert hashlib.sha256(p.read_bytes()).hexdigest() == m['sha256']
            items.append(dict(set=res, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], name=m['name'], path=str(p)))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')

    def pair(k, it, tag=''):
        row = dict(set=it['set'], n=it['n'], k=it['k'], kind=it['kind'], truth=it['truth'], name=it['name'], run=tag)
        for a in (('v7k32', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k32')):
            nm = f"{it['name']}{tag}__{a}"
            r = AE6.call(ARMS[a], Path(it['path']), certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = dict(load=round(os.getloadavg()[0], 2), **r)
        print(json.dumps(row), flush=True)
        return row
    rows = [pair(k, it) for k, it in enumerate(items)]
    changed = [(k, it) for k, (it, r) in enumerate(zip(items, rows)) if ok(r['v7k32']) != ok(r['v7k23'])]
    rep = [pair(k + j + 1, it, f'_r{j}') for k, it in changed for j in range(2)]
    ans = lambda x: {'model': True, 'cert': False}.get(str(x.get('replay', '')).split(':')[0])
    s = dict(sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             changed=[(it['set'], it['n'], it['k'], it['kind'], all(ok(x['v7k32']) != ok(x['v7k23']) for x in rep if x['name'] == it['name'])) for k, it in changed],
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r[a]))) for a in ARMS},
             wrong=sum(ok(r[a]) and ans(r[a]) != r['truth'] for r in rows + rep for a in ARMS))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
