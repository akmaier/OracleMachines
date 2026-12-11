"""X55: X48's generator-free shape construct on untouched W6 / W24 sources.

Every source of W6 (3,500) and W24 (380), SAT and UNSAT, read from the
prepared directories (bytes untouched), goes through X48.construct alone in
a fresh process (RLIMIT_CPU = 60 s); a certificate is checked by
verifier/verify_certificate_v4.py on the source bytes.
Requirements: every SAT source declined (structure / shape / hole_sat); 0
verified certificates on SAT sources.
Comparators: X47's construct (84 on W6), X51's construct (80 on W24), and
X47 / W106 overall coverage (sources certified by nothing before).

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x55_shape_untouched run W6DIR W24DIR
  python3 -m experiments.claude_x55_shape_untouched one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X55.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x55-shape-untouched')
LIMIT = 60


def worker(cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    import experiments.claude_x48_shape_construct as X48
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    cert, info = X48.construct(cnf)
    out = dict(build_cpu=round(time.process_time() - t0, 3), **{('found_' + a if a in ('k', 'n', 'm') else a): v for a, v in info.items()})
    if cert is None:
        out['result'] = 'declined'
    else:
        name = Path(cnf_path).stem
        (Path(outdir) / f'{name}.cnf').write_bytes(raw)
        p = Path(outdir) / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        t1 = time.process_time()
        ok, why = V4.verify(p)
        out.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t1, 3))
    print(json.dumps(out), flush=True)


def one(panel, pdir, s, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x55_shape_untouched', 'one',
                         str(Path(pdir) / 'src' / f'{s["id"]}.cnf'), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    a = s['aliases'][0]
    row = dict(panel=panel, id=s['id'], group=a.get('group'), name=a['name'], truth=s['truth'])
    row.update(ev[-1] if ev else dict(result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-300:]))
    return row


def run(w6dir, w24dir):
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for panel, pdir in (('w6', w6dir), ('w24', w24dir)):
        d = Path(pdir) / 'certs_x55'
        d.mkdir(exist_ok=True)
        items += [(panel, pdir, s, d) for s in json.loads((Path(pdir) / 'sources.json').read_text())]
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: one(*t), items))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    x47 = {r['id']: r for r in map(json.loads, open('experiments/results/x47-prefiltered-construct/run.jsonl'))}
    x51 = {r['id']: r for r in map(json.loads, open('experiments/results/x51-construct-transfer/run.jsonl'))}
    w106 = {r['id']: r for r in map(json.loads, open('experiments/results/w106-cold-v3/run.jsonl')) if r['panel'] == 'w24'}
    v = lambda r: r['result'] == 'verified'
    s = {}
    for panel in ('w6', 'w24'):
        g = [r for r in rows if r['panel'] == panel]
        sat = [r for r in g if r['truth'] is True or str(r['truth']) == 'True']
        e = dict(n=len(g), verified=sum(v(r) for r in g), rejected=sum(r['result'] == 'rejected' for r in g),
                 timeouts=sum(r['result'] == 'timeout' for r in g), errors=sum(r['result'] == 'error' for r in g),
                 sat_n=len(sat), sat_verified=sum(v(r) for r in sat),
                 declines=dict(Counter(r.get('stage') for r in g if r['result'] == 'declined')))
        if panel == 'w6':
            e['x47_construct'] = sum(x47[r['id']]['x47'].get('route') == 'construct' for r in g if r['id'] in x47)
            e['new_vs_x47_construct'] = sum(v(r) and x47.get(r['id'], {}).get('x47', {}).get('route') != 'construct' for r in g)
            e['new_vs_x47_any'] = sum(v(r) and x47.get(r['id'], {}).get('x47', {}).get('result') != 'certified'
                                      and x47.get(r['id'], {}).get('x1', {}).get('result') != 'certified' for r in g)
            e['x47_construct_missed'] = sum(not v(r) and x47.get(r['id'], {}).get('x47', {}).get('route') == 'construct' for r in g)
        else:
            e['x51_construct'] = sum(x51[r['id']]['result'] == 'verified' for r in g if r['id'] in x51)
            e['new_vs_x51'] = sum(v(r) and x51.get(r['id'], {}).get('result') != 'verified' for r in g)
            e['new_vs_w106'] = sum(v(r) and w106.get(r['id'], {}).get('status') != 'certified' for r in g)
            e['x51_missed'] = sum(not v(r) and x51.get(r['id'], {}).get('result') == 'verified' for r in g)
        vc = sorted(r['build_cpu'] + r['verify_cpu'] for r in g if v(r))
        e['construct_cpu'] = dict(median=vc[len(vc) // 2], max=vc[-1], within_10s=sum(c <= 10 for c in vc)) if vc else None
        s[panel] = e
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:4])
    else:
        run(sys.argv[2], sys.argv[3])
