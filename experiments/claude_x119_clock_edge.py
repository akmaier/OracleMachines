"""X119: clock-edge stability of v7d's gains (measured alternative, after X113 / X114).

Most of X113's and X114's v7d-only certifications, and X114's one v7b-only one, finished at 8-9 s at load ~20.
Here those 24 flips (X113: 13 v7d-only; X114: 10 v7d-only + 1 v7b-only) and 24 shared certifications (seeded sample
from the same runs) are re-run cold in both arms (v7d = X113, v7b = Y2; both manifests checked) five times each,
arms interleaved and the order alternating per repetition; RLIMIT_CPU = 10 s; uptime's 1-minute load recorded per
repetition. A flip persists if the arm that won it certifies >= 4 / 5 and the other <= 1 / 5.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x119_clock_edge X113WORK X107PANEL X102PANEL WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X119.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random

OUT = Path('experiments/results/x119-clock-edge')
REPS = 5


def main(x113work, x107, x102, work):
    import experiments.claude_u1_union as U
    import experiments.claude_x113_policy_v7d as X113
    import experiments.claude_y2_policy_v7b as Y2
    for m in (X113.MANIFEST, Y2.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    items, shared = [], []
    for l in open('experiments/results/x113-policy-v7d/run.jsonl'):
        r = json.loads(l)
        p = (Path(x113work) / 'src' / f"{r['id']}.cnf") if r['set'] == 'fresh' else (Path(x107) / 'src' / f"{r['id']}.cnf")
        it = dict(id=r['id'], source='x113', path=str(p), first=dict(v7d=r['v7d']['cpu'], v7b=r['v7b']['cpu']))
        if ok(r, 'v7d') != ok(r, 'v7b'):
            items.append(dict(it, kind='flip', winner='v7d' if ok(r, 'v7d') else 'v7b'))
        elif ok(r, 'v7d'):
            shared.append(dict(it, kind='shared', winner=None))
    for l in open('experiments/results/x114-v7d-training/run.jsonl'):
        r = json.loads(l)
        if r['panel'] != 'x102':
            continue
        it = dict(id=r['id'], source='x114', path=str(Path(x102) / 'src' / f"{r['id']}.cnf"), first=dict(v7d=r['v7d']['cpu'], v7b=r['v7b']['cpu']))
        if ok(r, 'v7d') != ok(r, 'v7b'):
            items.append(dict(it, kind='flip', winner='v7d' if ok(r, 'v7d') else 'v7b'))
        elif ok(r, 'v7d'):
            shared.append(dict(it, kind='shared', winner=None))
    items += random.Random(119119).sample(sorted(shared, key=lambda x: (x['source'], x['id'])), 24)
    jobs = [(it, rep) for rep in range(REPS) for it in items]

    def one(t):
        j, (it, rep) = t
        load = os.getloadavg()[0]
        res = {}
        for a in (('v7d', 'v7b') if (j + rep) % 2 == 0 else ('v7b', 'v7d')):
            mod = 'experiments.claude_x113_policy_v7d' if a == 'v7d' else 'experiments.claude_y2_policy_v7b'
            res[a] = X113.call(mod, it['path'], 'False', work / 'certs', f"{it['source']}_{it['id']}_{rep}__{a}")
        return dict(id=it['id'], source=it['source'], kind=it['kind'], winner=it['winner'], rep=rep, load=round(load, 1), **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, enumerate(jobs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    per = {}
    for r in rows:
        k = (r['source'], r['id'])
        d = per.setdefault(k, dict(source=r['source'], id=r['id'], kind=r['kind'], winner=r['winner'], v7d=0, v7b=0, v7d_cpu=[], v7b_cpu=[], wrong=0))
        for a in ('v7d', 'v7b'):
            d[a] += r[a]['result'] == 'certified'
            d[f'{a}_cpu'].append(r[a]['cpu'])
            d['wrong'] += r[a]['result'] == 'wrong'
    flips = [d for d in per.values() if d['kind'] == 'flip']
    persist = lambda d: d[d['winner']] >= 4 and d['v7b' if d['winner'] == 'v7d' else 'v7d'] <= 1
    s = dict(flips=len(flips), persistent=sum(persist(d) for d in flips),
             persistent_v7d=sum(persist(d) for d in flips if d['winner'] == 'v7d'), flips_v7d=sum(d['winner'] == 'v7d' for d in flips),
             persistent_v7b=sum(persist(d) for d in flips if d['winner'] == 'v7b'), flips_v7b=sum(d['winner'] == 'v7b' for d in flips),
             shared=sum(d['kind'] == 'shared' for d in per.values()),
             shared_both_5of5=sum(d['kind'] == 'shared' and d['v7d'] == 5 and d['v7b'] == 5 for d in per.values()),
             wrong=sum(d['wrong'] for d in per.values()), load_range=[min(r['load'] for r in rows), max(r['load'] for r in rows)],
             per_input=sorted(per.values(), key=lambda d: (d['kind'], d['source'], d['id'])))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_input'}, indent=1))
    for d in s['per_input']:
        print(d['kind'], d['source'], d['id'], d['winner'], 'v7d', d['v7d'], 'v7b', d['v7b'])


if __name__ == '__main__':
    import sys
    main(*sys.argv[1:5])
