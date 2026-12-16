"""AG3: where does the time go between V89 returning a learned-clause proof and the packaged portfolio accepting it?

Inputs: the four AC1 / noon-review random3 UNSAT sources whose bare V89 discovery + RUP check is below 10 s here
(random3__164_15, __200_6, __200_12, __200_2; the noon audit's proof-audit.jsonl), regenerated from X253's seed and
sha256-checked, plus one unmodified hard negative (random3__200_1: bare discovery + check 50 s) -- every file copied
under a neutral name (in0 .. in4.cnf); truth withheld from the workers.
Arms, each in its own process with the outer 10 s CPU clock set before reading / parsing:
  v89      standalone: read_dimacs, V89.cdcl, verify_certificate.check_rup on the normalized clauses
  v7k22    X248's worker (the immediate parent)
  v7k23    X257's worker (the frozen portfolio)
  -> source verdicts, CPU, replay by verifier v11 for the workers.
Profile (same arms, clock lifted: resource.setrlimit made a no-op, so the full path is visible even past 10 s):
  cProfile cumulative CPU of the stages: process start + imports, read / parse (read_dimacs, threshold_3cnf), the
  routes tried before CDCL (probsat slice, others), V89.cdcl, certificate building (W31.unsat_cert), serialization
  (proof text, json), verification (verify_certificate.verify: reading / normalizing the CNF, reading the proof,
  check_rup), and anything repeated (call counts of read_dimacs / check_rup / cdcl).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag3_proof_path WORK
Written by Opus (Claude Opus 5.5) for todo.md task AG3.
"""
import cProfile
import hashlib
import json
import os
from pathlib import Path
import pstats
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ag3-proof-path')
SOURCES = ('random3__164_15', 'random3__200_6', 'random3__200_12', 'random3__200_2', 'random3__200_1')
ARMS = {'v7k22': 'experiments.claude_x248_gate_slice', 'v7k23': 'experiments.claude_x257_cdcl_first'}
STAGES = {
    'read_dimacs': ('verify_model.py', 'read_dimacs'),
    'threshold_3cnf': ('claude_x257_cdcl_first.py', 'threshold_3cnf'),
    'probsat': ('claude_x160', None),
    'v89_cdcl': ('claude_v89_fast_cdcl.py', 'cdcl'),
    'unsat_cert': ('claude_w31_v85_cold_union.py', 'unsat_cert'),
    'verify': ('verify_certificate.py', 'verify'),
    'check_rup': ('verify_certificate.py', 'check_rup'),
    'normalize': ('verify_certificate.py', 'normalize'),
    'json_dumps': ('__init__.py', 'dumps'),
    'write_text': ('pathlib', 'write_text'),
}


def source(sid):
    from experiments.claude_x253_heldout13 import dimacs
    n, i = map(int, sid.split('__')[1].split('_'))
    rng = random.Random(f'x253:rand:{n}:{i}')
    cl = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(round({164: 4.0, 200: 4.26}[n] * n))]
    return dimacs(cl)


def v89_standalone(path):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    import verify_model as VM
    t = {}
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t['parse'] = time.process_time() - t0
    st, lines = V89.cdcl([list(c) for c in cnf], Counter())
    t['cdcl'] = time.process_time() - t0 - t['parse']
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), lines) if st == 'UNSAT' else (None, None)
    t['check'] = time.process_time() - t0 - t['parse'] - t['cdcl']
    print(json.dumps(dict(final='certified' if ok else 'open', answer=False if ok else None, lines=len(lines) if st == 'UNSAT' else None,
                          cpu=round(time.process_time(), 3), **{k: round(v, 3) for k, v in t.items()})), flush=True)


def profiled(mod, path, outdir, name, prof_out):
    resource.setrlimit = lambda *a, **k: None               # lift the clock: the full path is profiled
    import importlib
    m = importlib.import_module(mod)
    pr = cProfile.Profile()
    pr.enable()
    try:
        m.worker(path, 'None', outdir, name)
    finally:
        pr.disable()
        pr.dump_stats(prof_out)


def stage_times(prof):
    st = pstats.Stats(prof)
    out, calls = {}, {}
    for (fn, line, func), (cc, nc, tt, ct, callers) in st.stats.items():
        for k, (f, nmf) in STAGES.items():
            if f in fn and (nmf is None or func == nmf):
                if k == 'probsat' and func not in ('probsat', 'run', 'solve', 'route'):
                    continue
                if ct > out.get(k, 0):
                    out[k], calls[k] = ct, nc
    total = max(ct for (fn, line, func), (cc, nc, tt, ct, callers) in st.stats.items())
    return dict(total=round(total, 3), **{k: round(v, 3) for k, v in out.items()}), calls


def child(args):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag3_proof_path'] + args, capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(fin or dict(final='timeout' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}'),
                child_cpu=round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3),
                stages=[e for e in ev if 'stage' in e or 'attempt' in e])


def main(work):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x253-heldout13/j3/run.jsonl')}
    srcs = []
    for k, sid in enumerate(SOURCES):
        raw = source(sid)
        assert hashlib.sha256(raw).hexdigest() == ledger[sid]['sha256'], sid
        p = d / f'in{k}.cnf'
        p.write_bytes(raw)
        srcs.append((sid, p))
    load0 = os.getloadavg()
    rows = []
    for k, (sid, p) in enumerate(srcs):
        row = dict(id=sid, neutral=p.name, role='hard_negative' if sid == 'random3__200_1' else 'fast_four', clocked={}, profile={})
        row['clocked']['v89'] = child(['v89', str(p)])
        for a, mod in ARMS.items():
            nm = f'{p.stem}__{a}'
            for q in d.glob(f'{nm}.*'):
                q.unlink()
            r = child(['one', mod, str(p), str(d), nm])
            if r.get('final') == 'certified':
                r['replay'] = R.replay(d, nm, verifier='verifier/verify_certificate_v11.py')
            row['clocked'][a] = r
        if row['role'] == 'fast_four':
            for a, mod in ARMS.items():
                nm = f'{p.stem}__{a}_prof'
                prof = d / f'{nm}.prof'
                t0 = resource.getrusage(resource.RUSAGE_CHILDREN)
                subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag3_proof_path', 'profile', mod, str(p), str(d), nm, str(prof)],
                               capture_output=True, text=True)
                t1 = resource.getrusage(resource.RUSAGE_CHILDREN)
                times, calls = stage_times(str(prof))
                row['profile'][a] = dict(process_cpu=round(t1.ru_utime - t0.ru_utime + t1.ru_stime - t0.ru_stime, 3), stages=times, calls=calls)
        rows.append(row)
        print(json.dumps(dict(id=sid, clocked={a: (v.get('final'), v.get('cpu'), v.get('replay')) for a, v in row['clocked'].items()},
                              profile={a: v['stages'] for a, v in row['profile'].items()})), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], sources={sid: hashlib.sha256(p.read_bytes()).hexdigest() for sid, p in srcs}), indent=1))


def stages(path, d):
    """Unprofiled CPU of the v7k23 CDCL path's stages, in the worker's order (V89.route, then the emitted certificate
    verified by verify_certificate.verify), plus V89.cdcl on the clauses as parsed (the standalone order)."""
    import hashlib
    from collections import Counter
    sys.path.insert(0, 'verifier')
    import experiments.claude_v18_fast_rup as V18
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    import verify_model as VM
    T = time.process_time
    d = Path(d)
    raw = Path(path).read_bytes()
    out = {}
    t = T(); cnf0 = [tuple(c) for c in VM.read_dimacs(raw)]; out['read'] = T() - t
    t = T(); cnf = [tuple(c) for c in V89.R.physical_normalize(cnf0, Counter())]; out['physical_normalize'] = T() - t
    t = T(); st, lines = V89.cdcl(cnf, Counter()); out['cdcl'] = T() - t
    t = T(); ok1 = V18.check(cnf, lines)[0]; out['route_self_check'] = T() - t
    t = T()
    (d / 's.rup').write_text(''.join(' '.join(map(str, l)) + ' 0\n' for l in lines))
    (d / 's.cnf').write_bytes(raw)
    (d / 's.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='rup', proof='s.rup')))
    out['serialize'] = T() - t
    t = T(); ok2 = VC.verify(d / 's.cert.json')[0]; out['verifier_check'] = T() - t
    t = T(); st2, lines2 = V89.cdcl([list(x) for x in cnf0], Counter()); out['cdcl_as_parsed'] = T() - t
    print(json.dumps(dict({k: round(v, 3) for k, v in out.items()}, lines=len(lines), lines_as_parsed=len(lines2), self_ok=ok1, verify_ok=ok2)), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'v89':
        v89_standalone(sys.argv[2])
    elif sys.argv[1] == 'one':
        import importlib
        importlib.import_module(sys.argv[2]).worker(sys.argv[3], 'None', sys.argv[4], sys.argv[5])
    elif sys.argv[1] == 'stages':
        stages(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'profile':
        profiled(*sys.argv[2:7])
    else:
        main(sys.argv[1])
