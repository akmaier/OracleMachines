"""X171: v7k10 (X168: the current baseline, v7k6 + eager disk class cache with early seeding and v6 RUP) against v7j
on all 3,500 W6 sources (regression; every source gets its own empty cache directory, so the class cache is cold and
the run deterministic under 3 parallel jobs).

AA1's protocol and harness (experiments/claude_aa1_w6_transfer.py, copied with the arms renamed): paired cold run, both
frozen manifests checked first, one cold process per arm per source, RLIMIT_CPU = 10 s (the workers' own), arms
alternating, 3 jobs; truth withheld from the workers (None) and scored afterwards against W6's sources.json; counts per
truth, over distinct source bytes, and a replay: every source whose verdict differs is run twice more in both arms.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x171_v7k10_w6 W6DIR WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X171.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x171-v7k10-w6')
ARMS = {'v7k10': 'experiments.claude_x168_v7k10_seed', 'v7j': 'experiments.claude_x125_policy_v7i'}


def call(mod, cnf, d, name):
    import os
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    env = dict(os.environ, X158_CACHE=str(Path(d).parent / 'cache' / name))      # a fresh cache per source and arm
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True, env=env)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'))
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None, stderr=None if to else pr.stderr[-200:])


def main(w6, work):
    import experiments.claude_u1_union as U
    import experiments.claude_x125_policy_v7i as X125
    for f, hh in json.loads(X125.MANIFEST.read_text())['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    proto = json.loads(Path('experiments/results/x168-v7k10-seed/protocol.json').read_text())
    for f, hh in proto['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after X168 froze it'
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()
    todo = [s for s in srcs if s['id'] not in done]

    def pair(t):
        i, s = t
        p = Path(w6) / 'src' / f"{s['id']}.cnf"
        res = {a: call(ARMS[a], p, work / 'certs', f"{s['id']}__{a}") for a in (('v7k10', 'v7j') if i % 2 == 0 else ('v7j', 'v7k10'))}
        return dict(id=s['id'], name=(s.get('aliases') or [{}])[0].get('name'), truth=s.get('truth'),
                    bytes_sha256=hashlib.sha256(p.read_bytes()).hexdigest(), **res)
    with ThreadPoolExecutor(3) as ex, log.open('a') as f:
        for r in ex.map(pair, enumerate(todo)):
            f.write(json.dumps(r) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r[a].get('answer') is not None and r['truth'] is not None and bool(r[a]['answer']) != r['truth']
    # replay every changed verdict twice in both arms
    changed = [r for r in rows if ok(r, 'v7k10') != ok(r, 'v7j')]
    rep = []
    with (OUT / 'replay.jsonl').open('w') as f:
        for r in changed:
            p = Path(w6) / 'src' / f"{r['id']}.cnf"
            for k in range(2):
                x = dict(id=r['id'], rep=k, **{a: call(ARMS[a], p, work / 'certs', f"{r['id']}_r{k}__{a}") for a in (('v7k10', 'v7j') if k % 2 == 0 else ('v7j', 'v7k10'))})
                rep.append(x)
                f.write(json.dumps(x) + '\n')

    def counts(g):
        plus = [r['id'] for r in g if ok(r, 'v7k10') and not ok(r, 'v7j')]
        minus = [r['id'] for r in g if ok(r, 'v7j') and not ok(r, 'v7k10')]
        n = len(plus) + len(minus)
        return dict(n=len(g), v7k10=sum(ok(r, 'v7k10') for r in g), v7j=sum(ok(r, 'v7j') for r in g), v7k10_only=len(plus), v7j_only=len(minus),
                    sign_test_p=round(min(1.0, 2 * sum(comb(n, i) for i in range(min(len(plus), len(minus)) + 1)) / 2 ** n), 6) if n else None,
                    by_truth={str(t): dict(n=sum(r['truth'] is t for r in g), v7k10=sum(ok(r, 'v7k10') for r in g if r['truth'] is t),
                                           v7j=sum(ok(r, 'v7j') for r in g if r['truth'] is t)) for t in (True, False)},
                    wrong={a: sum(wrong(r, a) for r in g) for a in ARMS}, rejected={a: sum(r[a]['result'] == 'rejected' for r in g) for a in ARMS},
                    errors={a: sum(r[a]['result'] == 'error' for r in g) for a in ARMS}, timeouts={a: sum(r[a]['result'] == 'timeout' for r in g) for a in ARMS})
    first = {}
    for r in rows:
        first.setdefault(r['bytes_sha256'], r)
    stable = {}
    for r in changed:
        reps = [x for x in rep if x['id'] == r['id']]
        winner = 'v7k10' if ok(r, 'v7k10') else 'v7j'
        loser = 'v7j' if winner == 'v7k10' else 'v7k10'
        stable[r['id']] = dict(name=r['name'], truth=r['truth'], first_winner=winner,
                               winner_replays=sum(ok(x, winner) for x in reps), loser_replays=sum(ok(x, loser) for x in reps),
                               stable=all(ok(x, winner) and not ok(x, loser) for x in reps))
    s = dict(all_sources=counts(rows), distinct_bytes=counts(list(first.values())),
             changed=dict(n=len(changed), stable=sum(v['stable'] for v in stable.values()),
                          stable_v7k10=sum(v['stable'] and v['first_winner'] == 'v7k10' for v in stable.values()),
                          stable_v7j=sum(v['stable'] and v['first_winner'] == 'v7j' for v in stable.values())),
             per_changed=stable)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_changed'}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
