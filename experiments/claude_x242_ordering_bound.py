"""X242: where the ordering route leaves the 10 s clock as n grows, step by step (growing-family bound).

X237-X243: orderings certify at n = 140 (8.6 / 9.8 s) and n = 145 renamed (10.1 s); n = 135 / 145 / 150 X75-transformed
and n = 150 renamed time out. The route (X225 / X227): parse (X225's fast reader), X222.fast_detect on the clauses of
length >= 2, X192.cert_for (oracle-cert-8 ordering certificate), and the in-process check: an index of the parse and
verify_certificate_v10.check_ordering.
Here every step is timed alone in a fresh process (60 s caps), for V43 orderings n = 100-180 in steps of 10 (2 processes: n = 140 is 2.7 M clauses, 54 MB), X75-
transformed and V88-renamed (as the panels build them), 2 seeds each, plus the standalone v8 replay of the certificate.
Reported: per (form, n) the step CPUs, clause count, the sum, the first n whose sum (plus the worker's measured fixed
overhead of the earlier steps, here only the parse) passes 9.5 s, and the dominating step.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x242_ordering_bound run WORK
Written by Opus (Claude Opus 5.5) for todo.md task X242.
"""
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x242-ordering-bound')
NS = tuple(range(100, 181, 10))


def one(cfg):
    n, form, i, work = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_x225_v7k15 as X225
    X225.install()
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x192_ordering_kind as X192
    import experiments.claude_x222_ordering_index as X222
    import experiments.claude_x75_class_invariance as X75
    import verify_certificate_v10 as V10
    import verify_model as VM
    raw0 = [tuple(c) for c in V43.ordering(n)]
    cnf0 = X75.transform(raw0, f'x242:ord:{n}:{i}') if form == 'transformed' else V88.rename(raw0, f'x242:ord:{n}:{i}:r')
    nv = max(abs(l) for c in cnf0 for l in c)
    raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
    h = hashlib.sha256(raw).hexdigest()
    row = dict(n=n, form=form, seed=i, clauses=len(cnf0), bytes=len(raw), sha256=h)
    T = time.process_time

    def step(name, f, cap=60):
        t = T()
        try:
            v = V93.run_slice(f, cap)
        except (V93.Slice, TimeoutError):
            v = 'slice'
        row[name] = round(T() - t, 3)
        return v
    parsed = step('parse', lambda: VM.read_dimacs(raw))
    cnf = [tuple(c) for c in parsed]
    d = step('detect', lambda: X222.fast_detect([c for c in cnf if len(c) >= 2]))
    if d in (None, 'slice'):
        row['result'] = 'detect ' + str(d)
        return row
    cert = step('cert_for', lambda: X192.cert_for(d[0], d[1], raw))
    idx = step('index', lambda: {tuple(sorted(set(c))) for c in cnf})
    res = step('check', lambda: V10.check_ordering(idx, cert))
    row['checked'] = res if res == 'slice' else bool(res[0])
    row['sum'] = round(row['parse'] + row['detect'] + row['cert_for'] + row['index'] + row['check'], 3)
    nm = f'ord_{n}_{form}_{i}'
    dd = Path(work)
    (dd / f'{nm}.cnf').write_bytes(raw)
    (dd / f'{nm}.cert.json').write_text(json.dumps(cert))
    t0 = time.time()
    pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v8.py', str(dd / f'{nm}.cert.json')], capture_output=True, text=True)
    row['v8_replay'] = pr.stdout.strip()[:40]
    row['v8_wall'] = round(time.time() - t0, 2)
    for q in dd.glob(f'{nm}.*'):
        q.unlink()
    row['result'] = 'ok'
    return row


def run(work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    cfgs = [(n, f, i, work) for n in NS for f in ('renamed', 'transformed') for i in range(2)]
    rows = []
    with Pool(2, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: (r['form'], r['n'], r['seed']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    steps = ('parse', 'detect', 'cert_for', 'index', 'check')
    by = {}
    for f in ('renamed', 'transformed'):
        for n in NS:
            g = [r for r in rows if r['form'] == f and r['n'] == n and r.get('result') == 'ok']
            if g:
                by[f'{f}_{n}'] = dict(clauses=g[0]['clauses'], **{s: round(max(r[s] for r in g), 3) for s in steps + ('sum',)},
                                      dominant=max(steps, key=lambda s: max(r[s] for r in g)), checked=all(r['checked'] is True for r in g),
                                      v8=sorted({r['v8_replay'] for r in g}))
    s = dict(configs=len(rows), ok=sum(r.get('result') == 'ok' for r in rows), not_ok=[(r['form'], r['n'], r.get('result')) for r in rows if r.get('result') != 'ok'],
             by=by, first_n_over_9_5={f: next((n for n in NS if by.get(f'{f}_{n}', {}).get('sum', 99) > 9.5), None) for f in ('renamed', 'transformed')})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        print(json.dumps(one((int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]))))
