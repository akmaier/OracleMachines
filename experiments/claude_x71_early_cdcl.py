"""X71: a short CDCL slice before w8 for structure-less sources (measured alternative, after X70).

X70: 4 of the 44 W6 sources open after X59 are decided by V89 CDCL alone in
0.7-2.0 s, yet X59 spends 1.5 s (w8) + 4.5 s (v67) first and the final CDCL
route does not finish. Arm 'x71' = X59's frozen worker with, in-process
(X59's files unchanged, hashes checked): when neither sat-shape passed nor
X47's pre-filter passed (no PHP structure route ran), X1's w6order plan
becomes [cdcl 1.0 s, w8 1.5 s, v67 4.5 s, cdcl rest] (X22's interleave
order) instead of [w8 1.5 s, v67 4.5 s, cdcl rest]; every other source runs
exactly as X59.
Paired with X59's worker on W6's 3,500, interleaved (arm order alternates
by source), 3 jobs, cold RLIMIT_CPU = 10 s, in venv2. Watched: X22's SAT
late-CDCL losses (sources X59 certifies by its final CDCL after v67).

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x71_early_cdcl W6DIR
  python3 -m experiments.claude_x71_early_cdcl one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X71.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x71-early-cdcl')
EARLY = 1.0


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x47_prefiltered_construct as X47
    import experiments.claude_x57_pair_first_route as X57
    import experiments.claude_x59_combined_policy as X59
    seen = dict(shape=False, pre=False)
    ss, pf = X57.sat_shape, X47.prefilter

    def sat_shape(cnf):
        r = ss(cnf)
        seen['shape'] = seen['shape'] or r
        return r

    def prefilter(cnf):
        r = pf(cnf)
        seen['pre'] = seen['pre'] or r[0]
        return r
    X57.sat_shape, X47.prefilter = sat_shape, prefilter
    w = X1.worker

    def x1_worker(policy, *a):
        if policy == 'w6order' and not seen['shape'] and not seen['pre']:
            X1.PLANS['x71'] = [('cdcl', EARLY)] + list(X1.PLANS['w6order'])
            print(json.dumps(dict(attempt='early_cdcl_plan', result='on')), flush=True)
            return w('x71', *a)
        return w(policy, *a)
    X1.worker = x1_worker
    X59.worker(cnf_path, truth, outdir, name)


def one_x71(w6dir, row):
    d = Path(w6dir) / 'certs_x71'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x71'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x71_early_cdcl', 'one',
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    early = any(e.get('attempt') == 'early_cdcl_plan' for e in ev)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], early=early)
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, early=early,
                stderr=None if to else pr.stderr[-300:])


def main(w6dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x59_combined_policy as X59
    man = json.loads(X59.MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after X59 was frozen'
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()
    items = [(i, g, r) for i, (g, r) in enumerate(X1.inputs(w6dir, full=True)) if r['id'] not in done]

    def pair(t):
        i, g, r = t
        res = {}
        for a in (('x71', 'x59') if i % 2 == 0 else ('x59', 'x71')):
            if a == 'x71':
                res[a] = one_x71(w6dir, r)
            else:
                x = X59.one_x59(w6dir, r)
                res[a] = dict(result=x['result'], route=x.get('route'), cpu=x.get('cpu'))
        return dict(id=r['id'], group=g, truth=r['truth'], **res)
    with ThreadPoolExecutor(3) as ex, log.open('a') as f:
        for row in ex.map(pair, items):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    ok = lambda r, a: r[a]['result'] == 'certified'
    plus = sum(ok(r, 'x71') and not ok(r, 'x59') for r in rows)
    minus = sum(ok(r, 'x59') and not ok(r, 'x71') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    s = dict(n=len(rows), x71=sum(ok(r, 'x71') for r in rows), x59=sum(ok(r, 'x59') for r in rows), x71_only=plus, x59_only=minus,
             sign_test_p=p, early_plan=sum(r['x71'].get('early') for r in rows),
             gains_by_truth=dict(Counter(str(r['truth']) for r in rows if ok(r, 'x71') and not ok(r, 'x59'))),
             losses_by_truth=dict(Counter(str(r['truth']) for r in rows if ok(r, 'x59') and not ok(r, 'x71'))),
             losses_by_x59_route=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59') and not ok(r, 'x71'))),
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('x59', 'x71')),
             errors=sum(r[a]['result'] == 'error' for r in rows for a in ('x59', 'x71')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


def order_diagnosis(w6dir):
    """X71 v2: X1's final 'cdcl' route is V89.route, which first applies physical_normalize (clause /
    variable order) before CDCL; X70 timed V89.cdcl on the raw order. Time both, 60 s slice each, on
    X70's 8 CDCL-decided sources (the answers are not certified here; X70 checked them)."""
    import time
    from collections import Counter as C
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    d = json.load(open('experiments/results/x70-open-anatomy/run.json'))
    out = []
    for r in d['rows']:
        if not (r['decided_by'] and r['decided_by'][0] == 'cdcl'):
            continue
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6dir) / 'src' / f"{r['id']}.cnf").read_bytes())]
        row = dict(name=r['name'], truth=r['truth'])
        for arm, fn in (('raw', lambda: V89.cdcl(cnf, C())), ('route', lambda: V89.route(cnf, C()))):
            t = time.process_time()
            try:
                res = V93.run_slice(fn, 60.0)
            except (V93.Slice, TimeoutError):
                res = None
            row[arm] = dict(answer=None if res is None else str(res[0]), cpu=round(time.process_time() - t, 2))
        out.append(row)
        print(json.dumps(row), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'order_diagnosis.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'order':
        order_diagnosis(sys.argv[2])
    else:
        main(sys.argv[1])
