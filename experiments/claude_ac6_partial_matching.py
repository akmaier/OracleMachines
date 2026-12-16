"""AC6: does preserving one checked partial matching across restarts reduce X241's seed sensitivity on Hall SAT source
2ccd271d6c67... (X253 shaped_hall__sat_345_2_2)?

Arms (same CPU cap per run, nodes reported for equal-work comparison):
  wdeg   X241.solve_wdeg unchanged
  pm     X241.solve_wdeg with one transfer rule, frozen before the fresh siblings were drawn:
         the solver keeps ONE partial matching -- the singleton-domain assignment of the deepest search state that passed
         full propagation (injective, Regin-feasible, no noise clause falsified: 'checked'); it is replaced only by a
         strictly deeper checked state. At every branching on vertex u, if u is in the kept matching and its value is
         still in u's domain, that value is tried first; the remaining values keep X241's random order. Variable order,
         weights, restarts (Luby x 64 failures) and propagation are X241's.
On a failure (timeout) the kept partial matching is completed by augmenting paths over the root domains (count of
augmentations = vertices it leaves unmatched that need an augmenting path) and the noise clauses falsified by that
completed assignment are counted (for both arms; X241's arm keeps the same record without using it for branching).
Sources: the X253 source (hash checked) with 10 seeds; 20 fresh SAT siblings (V54.sat_instance(a = 345) + V54.noise(2a,
model), seed 'ac6:sat') with 10 seeds each; 10 matched UNSAT controls (V52.planted(a = 345, 1) + noise(2a), seed
'ac6:unsat') with 3 seeds each; X151 declines these (unused right vertices), so the solver is given the generator's
edge / noise structure directly (marked 'structure': 'generator'). Cap 10 s per run (CPU incl. parse and recognition). Every returned full assignment is
written as a model and verified by verify_model on the original bytes; an 'UNSAT' claim on a SAT source would be a
soundness failure.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac6_partial_matching run X253WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AC6.
"""
from collections import Counter
import hashlib
import inspect
import json
from multiprocessing import Pool
from pathlib import Path
import random
import statistics
import sys
import time

import experiments.claude_x241_csp_wdeg as X241

OUT = Path('experiments/results/ac6-partial-matching')
SRC_ID = 'shaped_hall__sat_345_2_2'
SRC_SHA = '2ccd271d6c6784ab7ff6094afeb6959ed5b73aa0d0d615ece9ad775898a27d55'
CAP = 10.0
KEPT = {}


def _build():
    src = inspect.getsource(X241.solve_wdeg)
    src = src.replace('def solve_wdeg(edge, noise, n, rng, deadline):', 'def solve_pm(edge, noise, n, rng, deadline, use=True):')
    src = src.replace("""        stats['best'] = max(stats['best'], n - len(free))
""", """        stats['best'] = max(stats['best'], n - len(free))
        if n - len(free) > KEPT['depth']:
            KEPT['depth'] = n - len(free)
            KEPT['pm'] = {x: next(iter(D[x])) for x in range(n) if len(D[x]) == 1}
""")
    src = src.replace("""        vals = list(D[u])
        rng.shuffle(vals)
""", """        vals = list(D[u])
        rng.shuffle(vals)
        if use and u in KEPT['pm'] and KEPT['pm'][u] in D[u]:
            vals.remove(KEPT['pm'][u])
            vals.insert(0, KEPT['pm'][u])
""")
    assert src.count('KEPT') == 7
    ns = dict(X241.__dict__)
    ns['KEPT'] = KEPT
    exec(compile(src, X241.__file__, 'exec'), ns)
    return ns['solve_pm']


solve_pm = _build()


def failure_record(edge, noise, n):
    D0 = {}
    for u, w in edge.values():
        D0.setdefault(u, set()).add(w)
    M = dict(KEPT['pm'])
    mate = {w: u for u, w in M.items()}
    aug = 0
    for u0 in range(n):
        if u0 in M:
            continue
        prev, stack, seen, found = {}, [u0], {u0}, None
        while stack and found is None:
            x = stack.pop()
            for w in D0.get(x, ()):
                if w in prev:
                    continue
                prev[w] = x
                y = mate.get(w)
                if y is None:
                    found = w
                    break
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        if found is None:
            continue
        aug += 1
        w = found
        while True:
            x = prev[w]
            nxt = M.get(x)
            M[x] = w
            mate[w] = x
            if x == u0:
                break
            w = nxt
    chosen = {(u, w) for u, w in M.items()}
    viol = 0
    for c in noise:
        if not any(((edge[abs(l)][0], edge[abs(l)][1]) in chosen) == (l > 0) for l in c):
            viol += 1
    return dict(kept_depth=KEPT['depth'], augmentations=aug, completed=len(M), violated_noise=viol, noise=len(noise))


def one(cfg):
    sid, path, raw_hex, seed, arm, work, truth = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_x151_matching_search as X151
    import verify_model as VM
    raw = Path(path).read_bytes() if path else bytes.fromhex(raw_hex)
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    rec = X151.recognize(cnf)
    row = dict(id=sid, seed=seed, arm=arm, truth=truth, recognized=rec is not None)
    if rec is None and sid.startswith('unsat_'):
        rec = generator_rec(int(sid.split('_')[-1]))           # X151 declines these; the generator's own structure
        row['structure'] = 'generator'
    if rec is None:
        return row
    edge, noise, n = rec
    KEPT.clear()
    KEPT.update(depth=-1, pm={})
    from experiments.claude_x230_hall_csp import Fail
    try:
        D, stats = solve_pm(edge, noise, n, random.Random(f'x241:{sid}:{seed}'), t0 + CAP, use=(arm == 'pm'))
    except Fail:                                         # root propagation (matching / Regin) fails: Hall violation
        D, stats = 'UNSAT', dict(root_fail=True)
    row.update(stats, n=n, cpu=round(time.process_time() - t0, 3))
    if D is None:
        row['result'] = 'timeout'
        row['failure'] = failure_record(edge, noise, n)
        return row
    if D == 'UNSAT':
        row['result'] = 'unsat_claimed'
        return row
    chosen = {(u, next(iter(D[u]))) for u in range(n)}
    h = hashlib.sha256(raw).hexdigest()
    nm = f'{h[:12]}_{arm}_{seed}'
    d = Path(work)
    (d / f'{nm}.cnf').write_bytes(raw)
    p = d / f'{nm}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, e in edge.items() if e in chosen))))
    ok, why = VM.verify(p)
    row['result'] = 'model' if ok else f'rejected {why}'
    for q in d.glob(f'{nm}.*'):
        q.unlink()
    return row


def generator_rec(k):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    rng = random.Random('ac6:unsat')
    for i in range(k + 1):
        L, R, E = V52.planted(rng, 345, 1)
        raw, var = V52.matching_cnf(L, R, E)
        nz = V54.noise(rng, len(var), 690)
    return {v: e for e, v in var.items()}, nz, len(L)


def sources(x253work):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    p = Path(x253work) / 'src' / f'{SRC_ID}.cnf'
    assert hashlib.sha256(p.read_bytes()).hexdigest() == SRC_SHA
    out = [('x253:' + SRC_ID, str(p), '', 10, True)]

    def enc(cnf):
        nv = max(abs(l) for c in cnf for l in c)
        return (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode().hex()
    rng = random.Random('ac6:sat')
    for i in range(20):
        raw, var, model = V54.sat_instance(rng, 345)
        out.append((f'sat_345_{i}', '', enc(raw + V54.noise(rng, len(var), 690, model)), 10, True))
    rng = random.Random('ac6:unsat')
    for i in range(10):
        L, R, E = V52.planted(rng, 345, 1)
        raw, var = V52.matching_cnf(L, R, E)
        out.append((f'unsat_345_{i}', '', enc(raw + V54.noise(rng, len(var), 690)), 3, False))
    return out


def run(x253work, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    cfgs = [(sid, p, hx, s, arm, work, truth) for sid, p, hx, k, truth in sources(x253work) for s in range(k) for arm in ('wdeg', 'pm')]
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: (r['id'], r['arm'], r['seed']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    s = {}
    for grp, f in (('x253', lambda i: i.startswith('x253')), ('fresh_sat', lambda i: i.startswith('sat_')), ('unsat', lambda i: i.startswith('unsat_'))):
        g = {}
        for arm in ('wdeg', 'pm'):
            rs = [r for r in rows if f(r['id']) and r['arm'] == arm]
            ids = sorted({r['id'] for r in rs})
            per = {i: [r for r in rs if r['id'] == i] for i in ids}
            cpus = [r['cpu'] for r in rs if r.get('result') == 'model']
            g[arm] = dict(runs=len(rs), outcomes=dict(Counter(r.get('result') for r in rs)),
                          seeds_solved_per_source=sorted(sum(r.get('result') == 'model' for r in v) for v in per.values()),
                          all_seeds=sum(all(r.get('result') == 'model' for r in v) for v in per.values()),
                          cpu_median=round(statistics.median(cpus), 3) if cpus else None, cpu_max=max(cpus) if cpus else None,
                          nodes_median=statistics.median([r.get('nodes', 0) for r in rs]) if rs else None,
                          failure_violated_noise=sorted(r['failure']['violated_noise'] for r in rs if 'failure' in r),
                          failure_augmentations=sorted(r['failure']['augmentations'] for r in rs if 'failure' in r),
                          failure_kept_depth=sorted(r['failure']['kept_depth'] for r in rs if 'failure' in r))
        s[grp] = g
    s['soundness'] = dict(rejected_models=[(r['id'], r['arm'], r['seed']) for r in rows if str(r.get('result', '')).startswith('rejected')],
                          unsat_claims_on_sat=[(r['id'], r['arm'], r['seed']) for r in rows if r['truth'] and r.get('result') == 'unsat_claimed'],
                          models_on_unsat=[(r['id'], r['arm'], r['seed']) for r in rows if not r['truth'] and r.get('result') == 'model'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'summarize':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
