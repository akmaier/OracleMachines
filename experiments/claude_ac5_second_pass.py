"""AC5: does a second pass over the DIMACS bytes account for X253's ordering misses? Profile from process launch, then
share one parse.

Trace (this module's `trace`): v7k23 (experiments/claude_x257_cdcl_first.py) reads the source bytes three times and parses
them twice -- X257's threshold test (pure 3-CNF, ratio >= 4.1) calls verify_model.read_dimacs (the original reader) before
the inner worker (X238b's) parses again with X225's fast reader and installs its parse memo.
v7k23s (worker_shared) = v7k23 with the same logical rule evaluated inside X1.worker's plan wrapper, i.e. only when a
random-gate plan is about to run, on verify_model.read_dimacs(raw) -- by then X238b's memo returns the one parse. Every
other step is v7k23's code; the decision rule is identical (same predicate on the same clause list).
Run under one clock from process launch (a launcher sets RLIMIT_CPU = 10 s before importing anything of the arm), arms
alternating, with the trace hooks (Path.read_bytes, verify_model.read_dimacs, X225.fast_read) recording every read and
parse with its bytes and CPU:
  misses     X253's ordering__160_transformed / 160_renamed (UNSAT) and 155_drop_pred / 160_drop_pred (SAT)
  siblings   X253's ordering__52_transformed / 52_renamed; X242-style orderings n = 130 / 140 / 150, renamed and
             transformed (seed 'ac5:')
  decoy      an n = 100 renamed ordering with one transitivity clause's literal flipped (a broken order axiom)
Every certified artifact is replayed by verify_certificate_v11 / verify_model.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ac5_second_pass run X253WORK WORK
  python3 -m experiments.claude_ac5_second_pass launch ARM CNF OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task AC5.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/ac5-second-pass')
ARMS = ('v7k23', 'v7k23s')


def worker_shared(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x257_cdcl_first as X257
    base = X1.worker

    def wrapped(policy, *a, **kw):
        plan = X1.PLANS.get(policy)
        if plan and any(r == 'probsat' for r, _ in plan):
            import verify_model as VM
            raw = Path(cnf_path).read_bytes()
            cnf = VM.read_dimacs(raw)                     # X238b's memo: the parse already made
            nv = len({abs(l) for c in cnf for l in c})
            if bool(cnf) and all(len(c) == 3 for c in cnf) and len(cnf) >= X257.RATIO * nv:
                X1.PLANS[policy] = [('probsat', 0.3), ('cdcl', None)]
        return base(policy, *a, **kw)
    X1.worker = wrapped
    import experiments.claude_x248_gate_slice as X248
    X248.worker(cnf_path, truth, outdir, name)


def launch(arm, cnf, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import builtins
    import pathlib
    log = []
    orig_rb = pathlib.Path.read_bytes

    def rb(self):
        t = time.process_time()
        b = orig_rb(self)
        if str(self) == str(cnf):
            log.append(dict(op='read_bytes', bytes=len(b), cpu=round(time.process_time() - t, 3), at=round(time.process_time(), 3)))
        return b
    pathlib.Path.read_bytes = rb
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    orig_rd = VM.read_dimacs

    def rd(data, *a, **kw):
        t = time.process_time()
        r = orig_rd(data, *a, **kw)
        if isinstance(data, (bytes, bytearray)):
            log.append(dict(op='read_dimacs', bytes=len(data), cpu=round(time.process_time() - t, 3), at=round(time.process_time(), 3)))
        return r
    VM.read_dimacs = rd
    import experiments.claude_x225_v7k15 as X225
    fr = X225.fast_read

    def fr2(raw, fb):
        t = time.process_time()
        r = fr(raw, fb)
        log.append(dict(op='fast_read', bytes=len(raw), cpu=round(time.process_time() - t, 3), at=round(time.process_time(), 3)))
        return r
    X225.fast_read = fr2
    import atexit
    atexit.register(lambda: print('TRACE ' + json.dumps(log), flush=True))
    import signal
    signal.signal(signal.SIGXCPU, lambda *a: (print('TRACE ' + json.dumps(log), flush=True), sys.exit(152)))
    if arm == 'v7k23':
        import experiments.claude_x257_cdcl_first as M
        M.worker(cnf, 'None', outdir, name)
    else:
        worker_shared(cnf, 'None', outdir, name)


def call(arm, cnf, d, name):
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ac5_second_pass', 'launch', arm, str(cnf), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    tr = next((json.loads(l[6:]) for l in pr.stdout.splitlines() if l.startswith('TRACE ')), [])
    fin = next((e for e in ev if 'final' in e), None)
    att = [(e['attempt'], e.get('result'), e.get('route_cpu'), e.get('cpu')) for e in ev if 'attempt' in e]
    r = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), route=fin.get('route') if fin else None,
             cpu=fin['cpu'] if fin else 10.0, trace=tr, attempts=att[-6:])
    r['reads'] = sum(x['op'] == 'read_bytes' for x in tr)
    r['parses'] = sum(x['op'] in ('read_dimacs', 'fast_read') for x in tr)
    r['parse_cpu'] = round(sum(x['cpu'] for x in tr if x['op'] in ('read_dimacs', 'fast_read')), 3)
    return r


def inputs(x253work, work):
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_x75_class_invariance as X75
    items = []
    ledger = {r['id']: r for r in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl'))}
    for i in ('ordering__160_transformed', 'ordering__160_renamed', 'ordering__155_drop_pred', 'ordering__160_drop_pred',
              'ordering__52_transformed', 'ordering__52_renamed'):
        p = Path(x253work) / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == ledger[i]['sha256'], i
        items.append(dict(id=i, set='miss' if ('160' in i or '155' in i) else 'sibling', truth='SAT' if 'drop' in i else 'UNSAT', path=str(p)))
    d = Path(work) / 'gen'
    d.mkdir(parents=True, exist_ok=True)

    def put(i, cnf, truth, kind):
        nv = max(abs(l) for c in cnf for l in c)
        raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
        p = d / f'{i}.cnf'
        p.write_bytes(raw)
        items.append(dict(id=i, set=kind, truth=truth, path=str(p), sha256=hashlib.sha256(raw).hexdigest()))
    for n in (130, 140, 150):
        raw0 = [tuple(c) for c in V43.ordering(n)]
        put(f'ord_{n}_renamed', V88.rename(raw0, f'ac5:ord:{n}:r'), 'UNSAT', 'sibling')
        put(f'ord_{n}_transformed', X75.transform(raw0, f'ac5:ord:{n}'), 'UNSAT', 'sibling')
    raw0 = [list(c) for c in V43.ordering(100)]
    tri = next(i for i, c in enumerate(raw0) if len(c) == 3)        # a transitivity clause
    raw0[tri][0] = -raw0[tri][0]
    put('decoy_100_broken_transitivity', V88.rename([tuple(c) for c in raw0], 'ac5:decoy'), None, 'decoy')
    return items


def run(x253work, work):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    items = inputs(x253work, work)
    rows = []
    for k, it in enumerate(items):
        row = dict(it)
        for a in (ARMS if k % 2 == 0 else ARMS[::-1]):
            nm = f"{it['id']}__{a}"
            r = call(a, it['path'], certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        rows.append(row)
        print(json.dumps({k_: (v if k_ not in ARMS else {x: v[x] for x in ('result', 'route', 'cpu', 'reads', 'parses', 'parse_cpu')}) for k_, v in row.items()}), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = dict(rows=[{k_: (v if k_ not in ARMS else {x: v.get(x) for x in ('result', 'route', 'cpu', 'reads', 'parses', 'parse_cpu', 'replay')}) for k_, v in r.items() if k_ != 'path'} for r in rows],
             decided={a: sum(r[a]['result'] == 'certified' for r in rows) for a in ARMS},
             replay_failures=[(r['id'], a) for r in rows for a in ARMS if r[a]['result'] == 'certified' and not str(r[a].get('replay', '')).endswith('ok')],
             decoy={a: [r[a]['result'] for r in rows if r['set'] == 'decoy'] for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(dict(decided=s['decided'], replay_failures=s['replay_failures'], decoy=s['decoy']), indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'launch':
        launch(*sys.argv[2:6])
