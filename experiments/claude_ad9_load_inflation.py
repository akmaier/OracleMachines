"""AD9: how much does this host's load inflate process CPU time on the routes, and does it flip the php_mix n = 35
decisions (AC13 found X251's 8.0-8.9 s certificates timing out at load ~19)?

Benchmark (fixed; run as one session, appending to results/ad9-load-inflation/sessions.jsonl):
  micro       a pure-Python loop (dict / list / int work, fixed 2e7 operations) in a fresh process, 3 repetitions
  cdcl        V89 CDCL on one fixed random 3-CNF (n = 120, ratio 4.26, seed 'ad9'), 3 repetitions
  x251        X251's v7k23t worker (10 s clock) on X253's php_mix__3_35_0 .. 4, one run each, with its per-attempt
              route CPU (family_gate / family_shape) and final result
Each session records os.getloadavg() before and after and the host's other heavy processes (top 5 by %CPU, names
only). Inflation factor = session CPU / CPU of the session with the lowest load (per item). A decision flip = a source
certified in one session and timed out in another.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ad9_load_inflation session X253WORK WORK
  python3 -m experiments.claude_ad9_load_inflation summarize
Written by Opus (Claude Opus 5.5) for todo.md task AD9.
"""
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/ad9-load-inflation')


def micro():
    t0 = time.process_time()
    d, acc = {}, 0
    for i in range(20_000_000 // 4):
        d[i & 4095] = i
        acc += d.get((i * 7) & 4095, 0) ^ i
    return round(time.process_time() - t0, 3)


def cdcl():
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    rng = random.Random('ad9')
    n = 120
    cnf = [tuple(rng.choice((1, -1)) * v for v in rng.sample(range(1, n + 1), 3)) for _ in range(int(4.26 * n))]
    t0 = time.process_time()
    st, _ = V89.cdcl([list(c) for c in cnf], Counter())
    return round(time.process_time() - t0, 3), st


def sub(code):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-c', code], capture_output=True, text=True)
    return json.loads(pr.stdout.strip().splitlines()[-1])


def session(x253work, work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    top = subprocess.run(['ps', '-Ao', 'pcpu,comm'], capture_output=True, text=True).stdout.splitlines()[1:]
    top = sorted(top, key=lambda l: -float(l.split()[0].replace(',', '.')))[:5]
    row = dict(time=time.strftime('%Y-%m-%d %H:%M:%S'), load_before=os.getloadavg(), top=[' '.join(l.split()[1:])[-40:] + ' ' + l.split()[0] for l in top])
    row['micro'] = [sub('import json, experiments.claude_ad9_load_inflation as A; print(json.dumps(A.micro()))') for _ in range(3)]
    row['cdcl'] = [sub('import json, experiments.claude_ad9_load_inflation as A; print(json.dumps(A.cdcl()))') for _ in range(3)]
    row['x251'] = {}
    for i in range(5):
        nm = f'ad9_{i}'
        for q in d.glob(f'{nm}.*'):
            q.unlink()
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x251_php_table', 'one',
                             str(Path(x253work) / 'src' / f'php_mix__3_35_{i}.cnf'), 'None', str(d), nm], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        fin = next((e for e in ev if 'final' in e), None)
        att = {e['attempt']: e.get('route_cpu') for e in ev if 'attempt' in e}
        row['x251'][f'php_mix__3_35_{i}'] = dict(result=fin['final'] if fin else 'timeout', cpu=fin['cpu'] if fin else 10.0,
                                                 family_shape=att.get('family_shape'), family_gate=att.get('family_gate'))
        for q in d.glob(f'{nm}.*'):
            q.unlink()
    row['load_after'] = os.getloadavg()
    with open(OUT / 'sessions.jsonl', 'a') as f:
        f.write(json.dumps(row) + '\n')
    print(json.dumps(row, indent=1))


def summarize():
    S = [json.loads(l) for l in open(OUT / 'sessions.jsonl')]
    med = lambda xs: sorted(xs)[len(xs) // 2]
    base = min(S, key=lambda s: s['load_before'][0])
    out = []
    for s in S:
        r = dict(time=s['time'], load=round((s['load_before'][0] + s['load_after'][0]) / 2, 1),
                 micro=med(s['micro']), cdcl=med([c[0] for c in s['cdcl']]),
                 x251_certified=sum(v['result'] == 'certified' for v in s['x251'].values()),
                 family_shape_median=med([v['family_shape'] or 0 for v in s['x251'].values()]))
        r['inflation_micro'] = round(r['micro'] / med(base['micro']), 3)
        r['inflation_cdcl'] = round(r['cdcl'] / med([c[0] for c in base['cdcl']]), 3)
        out.append(r)
    flips = {}
    for sid in S[0]['x251']:
        res = {s['time']: s['x251'][sid]['result'] for s in S}
        if len(set(res.values())) > 1:
            flips[sid] = res
    s = dict(sessions=out, flips=flips, baseline=base['time'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'session':
        session(sys.argv[2], sys.argv[3])
    else:
        summarize()
