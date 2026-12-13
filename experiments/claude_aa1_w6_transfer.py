"""AA1: does the X127 winner (v7j = X125's v7i) keep the old gains on all 3,500 W6 sources?

Paired cold run of v7j (experiments/claude_x125_policy_v7i.py) against v7 (experiments/claude_x105_policy_v7.py) on every
W6 source; both frozen manifests are checked first. One cold process per arm per source, RLIMIT_CPU = 10 s (the
workers' own), arms alternating; truth is withheld from the workers (passed as None) and scored afterwards from each
certified answer against W6's sources.json truth.
Reported: per-truth certified counts, v7j-only / v7-only source IDs, wrong / rejected / error counts; the same counts
over distinct source bytes (sha256 of the file bytes, Y3's byte-identity join: duplicate bytes counted once, a byte
group certified if its first source is) and over first presentations (W6's first alias per byte group); and a replay:
every source whose verdict differs between the arms is run again in both arms, twice, cold, to separate stable
changes from clock-edge flips.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa1_w6_transfer W6DIR WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task AA1.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/aa1-w6-transfer')
ARMS = {'v7j': 'experiments.claude_x125_policy_v7i', 'v7': 'experiments.claude_x105_policy_v7'}


def call(mod, cnf, d, name):
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'))
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None, stderr=None if to else pr.stderr[-200:])


def main(w6, work):
    import experiments.claude_u1_union as U
    import experiments.claude_x105_policy_v7 as X105
    import experiments.claude_x125_policy_v7i as X125
    for m in (X105.MANIFEST, X125.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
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
        res = {a: call(ARMS[a], p, work / 'certs', f"{s['id']}__{a}") for a in (('v7j', 'v7') if i % 2 == 0 else ('v7', 'v7j'))}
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
    changed = [r for r in rows if ok(r, 'v7j') != ok(r, 'v7')]
    rep = []
    with (OUT / 'replay.jsonl').open('w') as f:
        for r in changed:
            p = Path(w6) / 'src' / f"{r['id']}.cnf"
            for k in range(2):
                x = dict(id=r['id'], rep=k, **{a: call(ARMS[a], p, work / 'certs', f"{r['id']}_r{k}__{a}") for a in (('v7j', 'v7') if k % 2 == 0 else ('v7', 'v7j'))})
                rep.append(x)
                f.write(json.dumps(x) + '\n')

    def counts(g):
        plus = [r['id'] for r in g if ok(r, 'v7j') and not ok(r, 'v7')]
        minus = [r['id'] for r in g if ok(r, 'v7') and not ok(r, 'v7j')]
        n = len(plus) + len(minus)
        return dict(n=len(g), v7j=sum(ok(r, 'v7j') for r in g), v7=sum(ok(r, 'v7') for r in g), v7j_only=len(plus), v7_only=len(minus),
                    sign_test_p=round(min(1.0, 2 * sum(comb(n, i) for i in range(min(len(plus), len(minus)) + 1)) / 2 ** n), 6) if n else None,
                    by_truth={str(t): dict(n=sum(r['truth'] is t for r in g), v7j=sum(ok(r, 'v7j') for r in g if r['truth'] is t),
                                           v7=sum(ok(r, 'v7') for r in g if r['truth'] is t)) for t in (True, False)},
                    wrong={a: sum(wrong(r, a) for r in g) for a in ARMS}, rejected={a: sum(r[a]['result'] == 'rejected' for r in g) for a in ARMS},
                    errors={a: sum(r[a]['result'] == 'error' for r in g) for a in ARMS}, timeouts={a: sum(r[a]['result'] == 'timeout' for r in g) for a in ARMS})
    first = {}
    for r in rows:
        first.setdefault(r['bytes_sha256'], r)
    stable = {}
    for r in changed:
        reps = [x for x in rep if x['id'] == r['id']]
        winner = 'v7j' if ok(r, 'v7j') else 'v7'
        loser = 'v7' if winner == 'v7j' else 'v7j'
        stable[r['id']] = dict(name=r['name'], truth=r['truth'], first_winner=winner,
                               winner_replays=sum(ok(x, winner) for x in reps), loser_replays=sum(ok(x, loser) for x in reps),
                               stable=all(ok(x, winner) and not ok(x, loser) for x in reps))
    s = dict(all_sources=counts(rows), distinct_bytes=counts(list(first.values())),
             changed=dict(n=len(changed), stable=sum(v['stable'] for v in stable.values()),
                          stable_v7j=sum(v['stable'] and v['first_winner'] == 'v7j' for v in stable.values()),
                          stable_v7=sum(v['stable'] and v['first_winner'] == 'v7' for v in stable.values())),
             per_changed=stable)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_changed'}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
