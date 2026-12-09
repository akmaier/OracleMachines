"""V57: adversarial noise for the shaped Hall search (negative control for V54).

V54 drops the candidate overlapping the most others, ties to the later
clause; this works when noise overlaps more candidates than row clauses do
and comes after them. Here the noise is built to break that premise, and is
PREPENDED (so ties favour the noise):
  mutant    copies of row clauses of the deficient set S with one literal
            replaced by a random edge variable;
  targeted  clauses over the variables of S's rows only: positive pairs of
            one row's variables, then 3-clauses of two S-row variables and
            one random edge variable;
  shuffled  V54's random 3-clauses with the whole clause list shuffled.
Base: V52's planted construction (S known), UNSAT; adding clauses keeps it
UNSAT, so every instance is UNSAT by construction. SAT controls: V54's sat
instances (frozen there) are not repeated.
a = 50, 100, 200; r = 0.25, 1, 4 noise clauses per left vertex; 2 seeds.
Routes: V54's shaping + V55's fast find (output identical to V54, V55), and
V48's frozen dispatch; 10 CPU s each via trial().

Run from the repository root:
  python3 -m experiments.claude_v57_adversarial_noise --freeze   (once; commit)
  python3 -m experiments.claude_v57_adversarial_noise
Written by Opus (Claude Opus 5.5) for todo.md task V57.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v52_hall_panel as V52
import experiments.claude_v55_fast_hall as V55
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v57-adversarial-noise')
MANIFEST = OUT / 'manifest.json'
SEED = 20261257
SIZES = (50, 100, 200)
RATES = (0.25, 1, 4)
MODES = ('mutant', 'targeted', 'shuffled')


def planted(rng, a):
    """V52.planted with deficit 1, also returning the deficient set S."""
    left, right = list(range(a)), list(range(a, 2 * a))
    s = max(3, a // 10)
    S = rng.sample(left, s)
    N = rng.sample(right, s - 1)
    edges = set()
    for u in left:
        pool = N if u in S else right
        for w in rng.sample(pool, min(3, len(pool))):
            edges.add((u, w))
    return left, right, sorted(edges), S


def instance(rng, a, r, mode):
    L, Rr, E, S = planted(rng, a)
    raw, var = V52.matching_cnf(L, Rr, E)
    nv = len(var)
    rows = {u: [var[e] for e in E if e[0] == u] for u in S}
    k = round(r * a)
    noise = []
    if mode == 'mutant':
        while len(noise) < k:
            row = list(rows[rng.choice(S)])
            row[rng.randrange(len(row))] = rng.randint(1, nv)
            if len(set(row)) == len(row):
                noise.append(tuple(row))
    elif mode == 'targeted':
        pairs = [(x, y) for u in S for i, x in enumerate(rows[u]) for y in rows[u][i + 1:]]
        rng.shuffle(pairs)
        noise = pairs[:k]
        while len(noise) < k:
            u = rng.choice(S)
            x, y = rng.sample(rows[u], 2)
            z = rng.randint(1, nv)
            if z not in (x, y):
                noise.append((x, y, z))
    if mode == 'shuffled':
        noise = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, nv + 1), 3)) for _ in range(k)]
        out = raw + noise
        rng.shuffle(out)
        return out
    return noise + raw


def instances():
    rng = random.Random(SEED)
    return [(m, a, r, s, instance(rng, a, r, m)) for m in MODES for a in SIZES for r in RATES for s in range(2)]


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(mode=m, a=a, rate=r, seed=s, truth=False, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for m, a, r, s, raw in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v48_ordered_certified as V48
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(m, a, r, s) for m, a, r, s, _ in insts] == [(x['mode'], x['a'], x['rate'], x['seed']) for x in man]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (m, a, r, s, raw), x in zip(insts, man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == x['sha256']
            row = dict(mode=m, a=a, rate=r, seed=s, truth=False)
            for tag, rt in (('v54', V55.shaped_route), ('v48', V48.route)):
                t = trial([tuple(c) for c in raw], False, rt, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {f'{m}|a{a}|r{r}': dict(v54=sum(x['v54'] for x in g), v48=sum(x['v48'] for x in g), n=len(g))
         for m in MODES for a in SIZES for r in RATES
         for g in [[x for x in rows if (x['mode'], x['a'], x['rate']) == (m, a, r)]]}
    s['totals'] = {m: dict(v54=sum(x['v54'] for x in rows if x['mode'] == m),
                           v48=sum(x['v48'] for x in rows if x['mode'] == m),
                           either=sum(x['v54'] or x['v48'] for x in rows if x['mode'] == m),
                           n=sum(x['mode'] == m for x in rows)) for m in MODES}
    s['v48_steps'] = dict(Counter(x['v48_step'] for x in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
