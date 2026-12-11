"""X64: one DIMACS parse for the whole one-clock policy (after X56 / X57).

X57's worker parses the source up to four times on one clock (sat-shape /
pair-first, X56's P0, X47's pre-filter / construct, X1's routes). This
wrapper parses once, then replaces verify_model.read_dimacs in the same
process by a lookup that returns the cached clause list for the same bytes
(any other input is parsed as before), and runs X57's worker unchanged.
The frozen modules are not edited; the change is in-process only.
Panel: the union of X57's 270 and X56's 205 W6 sources; paired with X57's
worker, interleaved (arm order alternates), REPS = 2. Frozen in
x64-one-parse/manifest.json.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x64_one_parse freeze
  python3 -m experiments.claude_x64_one_parse run W6DIR
  python3 -m experiments.claude_x64_one_parse one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X64.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x64-one-parse')
MANIFEST = OUT / 'manifest.json'
REPS = 2
FILES = ['experiments/claude_x64_one_parse.py', 'experiments/claude_x57_pair_first_route.py',
         'experiments/claude_x56_p0_prefilter.py', 'experiments/claude_x47_prefiltered_construct.py',
         'experiments/claude_x1_one_clock.py', 'verifier/verify_model.py']


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    t0 = time.process_time()
    parsed = VM.read_dimacs(raw)
    orig = VM.read_dimacs
    stats = Counter()

    def cached(data, *a, **kw):
        if isinstance(data, (bytes, bytearray)) and len(data) == len(raw) and data == raw:
            stats['hits'] += 1
            return parsed
        stats['misses'] += 1
        return orig(data, *a, **kw)
    VM.read_dimacs = cached
    print(json.dumps(dict(attempt='parse_once', result='ok', route_cpu=round(time.process_time() - t0, 3),
                          cpu=round(time.process_time(), 3))), flush=True)
    import atexit
    atexit.register(lambda: print(json.dumps(dict(attempt='cache', result='stats', **stats)), flush=True))
    import experiments.claude_x57_pair_first_route as X57
    X57.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(reps=REPS, policy='parse once + cached read_dimacs -> X57 worker; paired with X57 worker',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x64(w6dir, row):
    d = Path(w6dir) / 'certs_x64'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x64'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x64_one_parse', 'one',
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    out = dict(attempts=[{k: v for k, v in e.items() if k != 'stage'} for e in ev if 'attempt' in e])
    if fin:
        out.update(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    else:
        to = pr.returncode in (-24, -9, 152, 137)
        out.update(result='timeout' if to else 'error', cpu=10.0 if to else None, stderr=None if to else pr.stderr[-300:])
    return out


def per_source(w6dir, grp, row):
    import experiments.claude_x57_pair_first_route as X57
    out = dict(id=row['id'], group=grp, truth=row['truth'], x57=[], x64=[])
    for i in range(REPS):
        for a in (('x57', 'x64') if i % 2 == 0 else ('x64', 'x57')):
            r = X57.one_x57(w6dir, row) if a == 'x57' else one_x64(w6dir, row)
            cache = next((t for t in r['attempts'] if t.get('attempt') == 'cache'), {})
            out[a].append(dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'), hits=cache.get('hits'), misses=cache.get('misses')))
    return out


def run(w6dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x57_pair_first_route as X57
    man = json.loads(MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    ids = {json.loads(l)['id'] for l in open('experiments/results/x57-pair-first-route/run.jsonl')} | \
        {json.loads(l)['id'] for l in open('experiments/results/x56-p0-prefilter/run.jsonl')}
    items = [(g, r) for g, r in X1.inputs(w6dir, full=True) if r['id'] in ids]
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: per_source(w6dir, *t), items))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    rate = lambda r, a: sum(x['result'] == 'certified' for x in r[a])
    plus = sum(rate(r, 'x64') > rate(r, 'x57') for r in rows)
    minus = sum(rate(r, 'x64') < rate(r, 'x57') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    both = [(a['cpu'], b['cpu']) for r in rows for a, b in zip(r['x57'], r['x64'])
            if a['result'] == b['result'] == 'certified' and a['route'] == b['route']]
    d = sorted(a - b for a, b in both)
    s = dict(n=len(rows), reps=REPS, x64_runs=sum(rate(r, 'x64') for r in rows), x57_runs=sum(rate(r, 'x57') for r in rows),
             x64_better=plus, x57_better=minus, sign_test_p=round(p, 5),
             wrong=sum(x['result'] == 'wrong' for r in rows for a in ('x57', 'x64') for x in r[a]),
             cpu_saved_same_route=dict(n=len(d), median=d[len(d) // 2], p90=d[int(0.9 * len(d))], max=d[-1]) if d else None,
             cache_hits=dict(Counter(x['hits'] for r in rows for x in r['x64'])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
