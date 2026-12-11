"""X57: pair-first as a SAT route under one clock (after X47 / X49 / X53 / X56).

Policy (one cold process, RLIMIT_CPU = 10 s):
  1 sat-shape  one pass over clause lengths: the longest length L >= 2 that
               occurs at least L + 1 times has count c with c % L == 0 and
               1 <= c / L <= 8 (a tight PHP sibling: m = k * n pigeons)
  2 pair-first if sat-shaped: X53's oracle matching, seed mode 'pair'
               (5.5 s slice), then seed mode 'any' (1.0 s slice); a model is
               written and checked by verifier/verify_model.py on the bytes
  3 otherwise  X56's worker unchanged (P0 -> X47 pre-filter / construct ->
               X1 w6order) on the same clock
Panel (W6): the 82 sources X47 did not certify plus every SAT source that
is sat-shaped (270 in all; 234 SAT-shaped SAT sources). Paired with X56,
interleaved, REPS = 2. Frozen in x57-pair-first-route/manifest.json. Slices set before freezing from
unsliced pair-first times on five W6 SAT siblings (1.4-5.6 s; 2.0 s was too short).

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x57_pair_first_route freeze
  python3 -m experiments.claude_x57_pair_first_route run W6DIR
  python3 -m experiments.claude_x57_pair_first_route one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X57.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
from math import comb
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x57-pair-first-route')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
REPS = 2
FILES = ['experiments/claude_x57_pair_first_route.py', 'experiments/claude_x53_pair_first_revise.py',
         'experiments/claude_x56_p0_prefilter.py', 'experiments/claude_x47_prefiltered_construct.py',
         'experiments/claude_x1_one_clock.py', 'verifier/verify_model.py', 'verifier/verify_certificate_v4.py']


def sat_shape(cnf):
    cnt = Counter(len(c) for c in cnf)
    cand = [L for L, c in cnt.items() if L >= 2 and c >= L + 1]
    if not cand:
        return False
    L = max(cand)
    return cnt[L] % L == 0 and 1 <= cnt[L] // L <= 8


def say(**kw):
    print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)


def worker(cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x53_pair_first_revise as X53
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    ok = sat_shape(cnf)
    say(attempt='sat_shape', result='passed' if ok else 'declined', route_cpu=round(time.process_time() - t0, 3))
    if ok:
        for mode, sl in (('pair', 5.5), ('any', 1.0)):
            X53.SEED_MODE = mode
            t0 = time.process_time()
            try:
                model = V93.run_slice(lambda: X53.solve(cnf, Counter(), random.Random(57)), sl)
            except (V93.Slice, TimeoutError):
                model = None
            except Exception as e:
                model = None
                say(attempt=f'pair_first_{mode}', result='error', error=repr(e)[:200])
            if model is None:
                say(attempt=f'pair_first_{mode}', result='none', route_cpu=round(time.process_time() - t0, 3))
                continue
            p = Path(outdir) / f'{name}.model.json'
            (Path(outdir) / f'{name}.cnf').write_bytes(raw)
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                         true=sorted(v for v, b in model.items() if b))))
            okm, why = VM.verify(p)
            wrong = truth == 'False'
            r = 'certified' if okm and not wrong else 'wrong' if wrong and okm else 'rejected'
            say(attempt=f'pair_first_{mode}', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route=f'pair_first_{mode}', answer=True, sha256=hashlib.sha256(raw).hexdigest())
                return
    import experiments.claude_x56_p0_prefilter as X56
    X56.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, reps=REPS, policy='sat-shape -> pair-first (pair 5.5 s, any 1 s) -> X56 worker; paired with X56',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x57(w6dir, row):
    d = Path(w6dir) / 'certs_x57'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x57'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x57_pair_first_route', 'one',
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    out = dict(attempts=[{k: v for k, v in e.items() if k != 'stage'} for e in ev if 'attempt' in e])
    if fin:
        out.update(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    else:
        to = pr.returncode in (-24, -9, 152, 137)
        out.update(result='timeout' if to else 'error', cpu=float(LIMIT) if to else None, stderr=None if to else pr.stderr[-300:])
    return out


def per_source(w6dir, grp, row):
    import experiments.claude_x56_p0_prefilter as X56
    out = dict(id=row['id'], group=grp, truth=row['truth'], x56=[], x57=[])
    for i in range(REPS):
        for a in (('x56', 'x57') if i % 2 == 0 else ('x57', 'x56')):
            r = X56.one_x56(w6dir, row) if a == 'x56' else one_x57(w6dir, row)
            out[a].append(dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu')))
    return out


def panel(w6dir):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_x1_one_clock as X1
    x47 = {r['id']: r for r in map(json.loads, open('experiments/results/x47-prefiltered-construct/run.jsonl'))}
    out = []
    for g, r in X1.inputs(w6dir, full=True):
        if x47[r['id']]['x47']['result'] != 'certified':
            out.append((g, r))
        elif str(r['truth']) == 'True' and sat_shape(VM.read_dimacs((Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes())):
            out.append((g, r))
    return out


def run(w6dir):
    import experiments.claude_u1_union as U
    man = json.loads(MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    items = panel(w6dir)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: per_source(w6dir, *t), items))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    rate = lambda r, a: sum(x['result'] == 'certified' for x in r[a])
    plus = sum(rate(r, 'x57') > rate(r, 'x56') for r in rows)
    minus = sum(rate(r, 'x57') < rate(r, 'x56') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    s = dict(n=len(rows), reps=REPS, x57_runs=sum(rate(r, 'x57') for r in rows), x56_runs=sum(rate(r, 'x56') for r in rows),
             x57_sources_any=sum(rate(r, 'x57') > 0 for r in rows), x56_sources_any=sum(rate(r, 'x56') > 0 for r in rows),
             x57_better=plus, x56_better=minus, sign_test_p=round(p, 6),
             wrong=sum(x['result'] == 'wrong' for r in rows for a in ('x56', 'x57') for x in r[a]),
             x57_routes=dict(Counter(x['route'] for r in rows for x in r['x57'] if x['result'] == 'certified')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
