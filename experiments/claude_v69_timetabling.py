"""V69: a held-out timetabling family for the capacity certificates.

Courses x slots: each course takes >= 1 of its 2-3 allowed slots (x_{c,t});
each slot has k rooms (at-most-k, encoded per slot by subset / Sinz /
totalizer, chosen at random); conflicting courses may not share a slot
(-x_{c1,t} v -x_{c2,t}); plus `noise` random 3-clauses per course over the x
variables.
  UNSAT: a planted set of k*q + 1 courses whose allowed slots all lie in q
         slots (over-subscribed whatever else holds).
  SAT:   a planted slot per course with at most k courses per slot; conflicts
         only between courses with different planted slots; noise clauses
         resampled until the planted assignment satisfies them.
a = 60, 120, 240 courses, ceil(a / k) + max(2, a / 10) slots, k = 2, 3, noise = 0, 1, 2 per course,
2 seeds; truth by construction. Frozen before inspection (seed 20261269).
Routes: V66 (capacity, reuse), V63 (union Hall, capacity 1), V48's frozen
dispatch; 10 CPU s each.

Run from the repository root:
  python3 -m experiments.claude_v69_timetabling --freeze   (once; commit)
  python3 -m experiments.claude_v69_timetabling
Written by Opus (Claude Opus 5.5) for todo.md task V69.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v69-timetabling')
MANIFEST = OUT / 'manifest.json'
SEED = 20261269


def instance(rng, a, k, noise, sat):
    T = -(-a // k) + max(2, a // 10)                   # total capacity k*T >= a, with slack
    slots = list(range(T))
    q = max(2, T // 6)
    Q = rng.sample(slots, q)
    S = set() if sat else set(rng.sample(range(a), k * q + 1))
    plan = {}
    if sat:
        order = [t for t in slots for _ in range(k)]
        rng.shuffle(order)
        plan = {c: order[c] for c in range(a)}           # len(order) = k*T >= a: at most k per slot
    allowed = {}
    for c in range(a):
        pool = Q if c in S else slots
        al = set(rng.sample(pool, min(rng.choice((2, 3)), len(pool))))
        if sat:
            al.add(plan[c])
        allowed[c] = sorted(al)
    var = {}
    for c in range(a):
        for t in allowed[c]:
            var[(c, t)] = len(var) + 1
    raw = [tuple(var[(c, t)] for t in allowed[c]) for c in range(a)]
    for _ in range(a):                                  # conflicts
        c1, c2 = rng.sample(range(a), 2)
        if sat and plan[c1] == plan[c2]:
            continue
        raw += [(-var[(c1, t)], -var[(c2, t)]) for t in set(allowed[c1]) & set(allowed[c2])]
    fresh = V62.Fresh(len(var))
    for t in slots:
        vs = [var[(c, t)] for c in range(a) if (c, t) in var]
        raw += V62.ENC[rng.choice(('subset', 'sinz', 'totalizer'))](vs, k, fresh)
    model = {var[(c, plan[c])] for c in range(a)} if sat else None
    xs = list(range(1, len(var) + 1))
    for _ in range(noise * a):
        while True:
            cl = tuple(v if rng.random() < 0.5 else -v for v in rng.sample(xs, 3))
            if model is None or any((l > 0) == (abs(l) in model) for l in cl):
                raw.append(cl)
                break
    return raw


def instances():
    rng = random.Random(SEED)
    return [(a, k, nz, s, sat, instance(rng, a, k, nz, sat))
            for a in (60, 120, 240) for k in (2, 3) for nz in (0, 1, 2) for s in range(2) for sat in (False, True)]


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(a=a, k=k, noise=nz, seed=s, truth=sat, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for a, k, nz, s, sat, raw in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v48_ordered_certified as V48
    import experiments.claude_v63_union_hall as V63
    import experiments.claude_v66_hole_reuse as V66
    man = json.loads(MANIFEST.read_text())['inputs']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (a, k, nz, s, sat, raw), m in zip(instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(a=a, k=k, noise=nz, seed=s, truth=sat, clauses=len(raw))
            for tag, r in (('v66', V66.route), ('v63', V63.route), ('v48', V48.route)):
                t = trial([tuple(c) for c in raw], sat, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((w[5:] for w in t['work'] if w.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for a in (60, 120, 240):
        for nz in (0, 1, 2):
            g = [r for r in rows if r['a'] == a and r['noise'] == nz and not r['truth']]
            s[f'unsat|a{a}|noise{nz}'] = {t: sum(r[t] for r in g) for t in ('v66', 'v63', 'v48')} | dict(n=len(g))
    s['unsat_total'] = {t: sum(r[t] for r in rows if not r['truth']) for t in ('v66', 'v63', 'v48')}
    s['either_v66_or_v48'] = sum(r['v66'] or r['v48'] for r in rows if not r['truth'])
    s['sat'] = dict(n=sum(r['truth'] for r in rows), v48=sum(r['v48'] for r in rows if r['truth']),
                    certified_by_v66_or_v63=sum(r['v66'] or r['v63'] for r in rows if r['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
