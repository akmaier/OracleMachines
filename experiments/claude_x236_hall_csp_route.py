"""X236: X230's Hall CSP as v7k16's hall SAT route (v7k17h).

X230: a CSP over the left vertices' choices with Regin's all-different filter finds verified models for 26 / 32 rate-2
shaped-Hall SAT sources the panels left uncertified (<= 10 s in some seed); median 0.7 s.
v7k17h = v7k16 (X227) with X212's hall step replaced: when X212's tight gate fires, X230's CSP runs first (on the
recognized matching, slice CSP = 4 s, seeded by the source hash), and a model it returns is written and checked by
verify_model.verify (route 'hall_csp'); otherwise X212's adaptive probSAT runs for the rest of X212's 5 s hall slot
(at least 1 s). Everything else, including the gate itself, is v7k16's code.
Measured (the gate is unchanged, so v7k17h and v7k16 run identical code wherever it does not fire):
  w6     the 24 W6 sources where X212's gate fires (X226's profile), three alternating runs each
  panels the 144 shaped_hall sources of X195 / X202 / X211 / X215 / X225 / X228 (UNSAT and SAT), one paired run, two
         more for changed verdicts
10 s CPU, X207's v8 replay. First run (v7k17h.json / v7k17h.jsonl): +19 -2 on the panels, the two losses because probSAT
got only 1 s after the CSP; v7k17h2 (worker_full: probSAT's full 5 s after the CSP) rerun on the same items (full/).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x236_hall_csp_route run W6DIR WORK x195-heldout2=DIR x202-heldout3=DIR ...
  python3 -m experiments.claude_x236_hall_csp_route one CNF TRUTH OUTDIR NAME   (v7k17h worker)
Written by Opus (Claude Opus 5.5) for todo.md task X236.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x236-hall-csp-route')
CSP = 4.0
PROBSAT_FULL = [False]
ARMS = {'v7k17h': 'experiments.claude_x236_hall_csp_route', 'v7k16': 'experiments.claude_x227_v7k16'}


def hall_worker(cnf_path, truth, outdir, name):
    """X212.worker with X230's CSP in front of the probSAT slot."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x151_matching_search as X151
    import experiments.claude_x160_weighted_probsat as X160
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x230_hall_csp as X230
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    cnf = [tuple(c) for c in parsed]
    out = Path(outdir)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)

    def emit(route, true, t0):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))
        ok, why = VM.verify(p)
        wrong = truth == 'False'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt=route, result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route=route, answer=True, sha256=h)
            return True
        for q in out.glob(f'{name}.*'):
            q.unlink()
        return False
    t0 = time.process_time()
    g = X212.gate(cnf)
    say(attempt='hall_gate', result='fired' if g else 'none', route_cpu=round(time.process_time() - t0, 3))
    if g:
        t0 = time.process_time()
        edge, noise, n = X151.recognize(cnf)
        D, stats = X230.solve(edge, noise, n, random.Random(f'x236:{h}'), t0 + CSP)
        if D is not None and D != 'UNSAT':
            chosen = {(u, next(iter(D[u]))) for u in range(n)}
            if emit('hall_csp', sorted(v for v, e in edge.items() if e in chosen), t0):
                return
        else:
            say(attempt='hall_csp', result='none' if D is None else 'unsat_claimed_ignored', nodes=stats['nodes'],
                route_cpu=round(time.process_time() - t0, 3))
        t1 = time.process_time()
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'x212:{h}'), t1 + (X212.SLOT if PROBSAT_FULL[0] else max(1.0, X212.SLOT - (t1 - t0))), True)
        if model is not None:
            if emit('hall_probsat', sorted(v for v, b in model.items() if b), t1):
                return
        else:
            say(attempt='hall_probsat', result='none', route_cpu=round(time.process_time() - t1, 3))
    import experiments.claude_x209_v7k13 as X209
    X209.worker(cnf_path, truth, outdir, name)


def worker_full(cnf_path, truth, outdir, name):
    """v7k17h2: v7k17h with X212's full 5 s probSAT slot after the CSP (where the gate fires, v7k16 certifies only through
    hall_probsat, so the clock after a failed hall slot is otherwise unused)."""
    PROBSAT_FULL[0] = True
    worker(cnf_path, truth, outdir, name)


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x212_tight_gate as X212
    X212.worker = hall_worker
    import experiments.claude_x227_v7k16 as X227
    X227.worker(cnf_path, truth, outdir, name)


def run(w6, work, *pairs):
    """Arm labels are 'v7k17h' / 'v7k16'; with X236_FULL=1 in the environment the 'v7k17h' arm runs worker_full (v7k17h2)
    and the results go to OUT / 'full'."""
    import os
    global OUT
    if os.environ.get('X236_FULL') == '1':
        ARMS['v7k17h'] = 'experiments.claude_x236_hall_csp_route_full'
        OUT = OUT / 'full'
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    prof = [json.loads(l) for l in open('experiments/results/x226-shared-gates/profile.jsonl')]
    w6items = [dict(set='w6', id=r['id'], name=r['name'], truth=None, path=str(Path(w6) / 'src' / f"{r['id']}.cnf")) for r in prof if r['hall']['fired']]
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    for it in w6items:
        it['truth'] = srcs[it['id']].get('truth')
    pitems = []
    for res, d in (x.split('=') for x in pairs):
        for r in map(json.loads, open(f'experiments/results/{res}/run.jsonl')):
            if r['family'] == 'shaped_hall':
                p = Path(d) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                pitems.append(dict(set=res.split('-')[0], id=r['id'], name=r['id'], truth=r['truth'], path=str(p)))

    def one_pair(it, k, tag):
        row = dict(set=it['set'], id=it['id'], name=it['name'], truth=it['truth'], run=tag)
        for a in (('v7k17h', 'v7k16') if k % 2 == 0 else ('v7k16', 'v7k17h')):
            nm = f"{it['set']}_{it['id']}{tag}__{a}"
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm)
            r.pop('attempts', None)
            row[a] = r
        return row
    jobs = [(it, k, f'_w{k}') for it in w6items for k in range(3)] + [(it, i, '') for i, it in enumerate(pitems)]
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda j: one_pair(*j), jobs))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if r['set'] != 'w6' and ok(r, 'v7k17h') != ok(r, 'v7k16')]
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [(next(it for it in pitems if (it['set'], it['id']) == (r['set'], r['id'])), k, f'_r{k}') for r in changed for k in range(2)]))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    truth_of = lambda r: r['truth'] if isinstance(r['truth'], bool) else None
    s = dict(w6=dict(sources=len(w6items), runs=sum(r['set'] == 'w6' for r in rows),
                     certified={a: sum(ok(r, a) for r in rows if r['set'] == 'w6') for a in ARMS},
                     per_source={r['name']: {a: sum(ok(x, a) for x in rows if x['set'] == 'w6' and x['id'] == r['id']) for a in ARMS}
                                 for r in rows if r['set'] == 'w6'}),
             panels=dict(sources=len(pitems), certified={a: sum(ok(r, a) for r in rows if r['set'] != 'w6') for a in ARMS},
                         by_panel={p: {a: sum(ok(r, a) for r in rows if r['set'] == p) for a in ARMS} for p in sorted({it['set'] for it in pitems})},
                         changed={f"{r['set']}:{r['id']}": dict(first='v7k17h' if ok(r, 'v7k17h') else 'v7k16',
                                  replays=[{a: x[a]['result'] for a in ARMS} for x in rep if (x['set'], x['id']) == (r['set'], r['id'])]) for r in changed}),
             routes_v7k17h={rt: sum(1 for r in rows if ok(r, 'v7k17h') and r['v7k17h']['route'] == rt) for rt in ('hall_csp', 'hall_probsat')},
             wrong=sum(ok(r, a) and truth_of(r) is not None and ans(r, a) is not None and ans(r, a) != truth_of(r) for r in rows + rep for a in ARMS),
             replay_failures=[(r['set'], r['id'], r['run'], a) for r in rows + rep for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             over_9_5={a: sorted((r['set'], r['id'], r[a]['cpu']) for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], *sys.argv[4:])
    else:
        worker(*sys.argv[2:6])
