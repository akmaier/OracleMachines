"""X56: a constant-cost P0 in front of X47's pre-filter (after X47).

X47 lost 3 SAT siblings (X1 at 9.75-9.9 s) because its pre-filter (W84's
pigeon family plus union-find) cost 0.27-0.68 s on large CNFs before
declining. P0 is one pass over clause lengths, no sets:
  candidates = lengths L >= 2 occurring at least L + 1 times; take the
  longest candidate L (the pigeon clauses are the longest frequent class in
  every weak PHP of W6). If L <= 5 (ambiguous with encoding clauses),
  pass to X47's pre-filter; else require (count - 1) % L == 0 and
  1 <= (count - 1) / L <= KMAX (= 8), otherwise decline straight to X1.
Offline check before freezing: P0 passes all 128 sources that X47's
pre-filter passed and declines 37 of the 77 where X47's pre-filter took
> 0.1 s, including all 3 X47 losses.
Policy (one cold process, RLIMIT_CPU = 10 s): P0 -> (pass) X47's worker
unchanged (pre-filter, construct 5 s, X1 w6order) | (decline) X1 w6order.
Panel: the 205 W6 sources where X47's pre-filter passed or took > 0.1 s;
paired with X47, interleaved (arm order alternates), REPS = 3 repeats each.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x56_p0_prefilter freeze
  python3 -m experiments.claude_x56_p0_prefilter run W6DIR
  python3 -m experiments.claude_x56_p0_prefilter one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X56.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from math import comb
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x56-p0-prefilter')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
KMAX = 8
REPS = 3
FILES = ['experiments/claude_x56_p0_prefilter.py', 'experiments/claude_x47_prefiltered_construct.py',
         'experiments/claude_x46_shuffle_recovery.py', 'experiments/claude_x41_renamed_heldout.py',
         'experiments/claude_x43_signed_sharing.py', 'experiments/claude_x1_one_clock.py',
         'verifier/verify_certificate.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_model.py']


def p0(cnf):
    cnt = Counter(len(c) for c in cnf)
    cand = [L for L, c in cnt.items() if L >= 2 and c >= L + 1]
    if not cand:
        return False, 'no class'
    L = max(cand)
    if L <= 5:
        return True, 'ambiguous'
    c = cnt[L]
    return ((c - 1) % L == 0 and 1 <= (c - 1) // L <= KMAX), f'L={L}'


def worker(cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    t0 = time.process_time()
    ok, why = p0(VM.read_dimacs(Path(cnf_path).read_bytes()))
    print(json.dumps(dict(attempt='p0', result='passed' if ok else 'declined', reason=why,
                          route_cpu=round(time.process_time() - t0, 3), cpu=round(time.process_time(), 3))), flush=True)
    if ok:
        import experiments.claude_x47_prefiltered_construct as X47
        X47.worker(cnf_path, truth, outdir, name)
    else:
        import experiments.claude_x1_one_clock as X1
        X1.worker('w6order', cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, kmax=KMAX, reps=REPS, policy='P0 -> X47 worker | X1 w6order; paired with X47',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x56(w6dir, row):
    d = Path(w6dir) / 'certs_x56'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x56'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x56_p0_prefilter', 'one',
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
    import experiments.claude_x47_prefiltered_construct as X47
    out = dict(id=row['id'], group=grp, truth=row['truth'], x47=[], x56=[])
    for i in range(REPS):
        for a in (('x47', 'x56') if i % 2 == 0 else ('x56', 'x47')):
            r = X47.one_x47(w6dir, grp, row) if a == 'x47' else one_x56(w6dir, row)
            out[a].append(dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'),
                               p0=next((t['result'] for t in r['attempts'] if t.get('attempt') == 'p0'), None),
                               pre_cpu=next((t['route_cpu'] for t in r['attempts'] if t.get('attempt') in ('p0', 'prefilter')), None)))
    return out


def run(w6dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    man = json.loads(MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    x47 = {r['id']: r for r in map(json.loads, open('experiments/results/x47-prefiltered-construct/run.jsonl'))}
    pf = lambda r: next((a for a in r['x47']['attempts'] if a['attempt'] == 'prefilter'), None)
    ids = {i for i, r in x47.items() if pf(r) and (pf(r)['result'] == 'passed' or pf(r)['route_cpu'] > 0.1)}
    items = [(g, r) for g, r in X1.inputs(w6dir, full=True) if r['id'] in ids]
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: per_source(w6dir, *t), items))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    rate = lambda r, a: sum(x['result'] == 'certified' for x in r[a]) / REPS
    plus = sum(rate(r, 'x56') > rate(r, 'x47') for r in rows)
    minus = sum(rate(r, 'x56') < rate(r, 'x47') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    cost = lambda a: sorted(x['pre_cpu'] for r in rows for x in r[a] if x['pre_cpu'] is not None)
    q = lambda v: dict(median=v[len(v) // 2], p90=v[int(0.9 * len(v))], max=v[-1]) if v else None
    s = dict(n=len(rows), reps=REPS, x56_certified_runs=sum(x['result'] == 'certified' for r in rows for x in r['x56']),
             x47_certified_runs=sum(x['result'] == 'certified' for r in rows for x in r['x47']),
             x56_better=plus, x47_better=minus, sign_test_p=round(p, 4),
             wrong=sum(x['result'] == 'wrong' for r in rows for a in ('x47', 'x56') for x in r[a]),
             p0_declined=sum(r['x56'][0]['p0'] == 'declined' for r in rows),
             first_stage_cpu=dict(x47_prefilter=q(cost('x47')), x56_p0=q(cost('x56'))),
             construct_runs=dict(x47=sum(x['route'] == 'construct' for r in rows for x in r['x47']),
                                 x56=sum(x['route'] == 'construct' for r in rows for x in r['x56'])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
