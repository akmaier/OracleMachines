"""V3: a fresh transfer panel, frozen before any answer is inspected.

Comparator: F106's frozen route against F114's frozen route (route-file
hashes asserted against both manifests), each with the common 10 CPU-second
budget through trial(), which checks every verdict and SAT model. Truth comes
from Z3 on the original clauses (measure_cnf_one_bit_bounds.oracle), which
shares no code with either route.

Generators, written for this task (none of F18/F80/F101's code is used):
  * sepchain_k{4,8} -- k blocks in a path. Block i has 10 private variables
    and shares 2 variables with block i+1 (a 2-variable separator). Each
    block gets round(r * v) random 3-clauses over its own private and shared
    variables (v of them), with r in {3.8, 4.4}.
  * portstar_g{4,6} -- g groups. Group i has 6 private variables and owns two
    hub ports; it gets round(r * 8) random 3-clauses over its private
    variables and its ports. The hub gets 2g random 3-clauses over ports only.
    Groups meet only through the ports (separator = port set).
  * *_perturbed -- the same source plus k (or g) random 3-clauses whose three
    variables come from three different blocks/groups (private variables
    only), destroying the separator / port-locality the routes rely on.
  * controls -- uniform random 3-CNF, n = 60, ratio 3.5 and 5.0; planted
    3-CNF, n = 60, ratio 4.26 (SAT); pigeonhole PHP(5,4), PHP(6,5) (UNSAT).
Every base is also given in one signed shuffle (presentation seed
7,000,000 + base index); each pair is logged as isomorphic and the summary
counts unique sources (base ids) separately from presentations.
Bases whose normalized hash equals one of F114's 1,489 training hashes, or
another base's, are excluded and listed.

Run from the repository root:
  python3 -m experiments.claude_v3_transfer_panel --freeze   (once; commit)
  python3 -m experiments.claude_v3_transfer_panel
Written by Opus (Claude Opus 5.5) for todo.md task V3.
"""
from collections import Counter
import json
import os
from pathlib import Path
import random
import sys
import time

import experiments.claude_f106_union as F106
import experiments.claude_f114_union as F114
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v3-transfer-panel')
MANIFEST = OUT / 'manifest.json'
SEED = 20261208
SHUFFLE0 = 7_000_000
BUDGET = 10


def clause(rng, vs):
    return tuple(v if rng.random() < 0.5 else -v for v in rng.sample(vs, 3))


def sepchain(rng, k, r):
    nxt = iter(range(1, 10 ** 6))
    shared = [[next(nxt), next(nxt)] for _ in range(k - 1)]
    blocks = []
    for i in range(k):
        vs = [next(nxt) for _ in range(10)] + (shared[i - 1] if i else []) + (shared[i] if i < k - 1 else [])
        blocks.append(vs[:10])
        yield from (clause(rng, vs) for _ in range(round(r * len(vs))))
    sepchain.private = blocks


def portstar(rng, g, r):
    nxt = iter(range(1, 10 ** 6))
    ports = [[next(nxt), next(nxt)] for _ in range(g)]
    blocks = []
    for i in range(g):
        vs = [next(nxt) for _ in range(6)]
        blocks.append(vs)
        yield from (clause(rng, vs + ports[i]) for _ in range(round(r * 8)))
    flat = [p for ps in ports for p in ps]
    yield from (clause(rng, flat) for _ in range(2 * g))
    portstar.private = blocks


def perturb(rng, raw, blocks, q):
    out = list(raw)
    for _ in range(q):
        bs = rng.sample(range(len(blocks)), 3)
        out.append(tuple(v if rng.random() < 0.5 else -v for v in (rng.choice(blocks[b]) for b in bs)))
    return out


def php(p, h):
    x = lambda i, j: i * h + j + 1
    raw = [tuple(x(i, j) for j in range(h)) for i in range(p)]
    raw += [(-x(i, j), -x(k, j)) for j in range(h) for i in range(p) for k in range(i + 1, p)]
    return raw


def bases():
    rng = random.Random(SEED)
    out = []
    for fam, gen, sizes in (('sepchain', sepchain, (4, 8)), ('portstar', portstar, (4, 6))):
        for size in sizes:
            for r in (3.8, 4.4):
                for s in range(6):
                    raw = list(gen(rng, size, r))
                    blocks = gen.private
                    tag = f'{fam}_{"k" if fam == "sepchain" else "g"}{size}'
                    out.append(dict(family=tag, name=f'{tag}_r{r}_{s}', raw=raw))
                    out.append(dict(family=f'{tag}_perturbed', name=f'{tag}_r{r}_{s}_perturbed',
                                    raw=perturb(rng, raw, blocks, size)))
    for ratio in (3.5, 5.0):
        for s in range(6):
            out.append(dict(family=f'control_random_{ratio}', name=f'control_random_{ratio}_{s}',
                            raw=[clause(rng, list(range(1, 61))) for _ in range(round(ratio * 60))]))
    for s in range(6):
        plant = {v: rng.random() < 0.5 for v in range(1, 61)}
        raw = []
        while len(raw) < round(4.26 * 60):
            c = clause(rng, list(range(1, 61)))
            if any(plant[abs(l)] == (l > 0) for l in c):
                raw.append(c)
        out.append(dict(family='control_planted', name=f'control_planted_{s}', raw=raw))
    for p, h in ((5, 4), (6, 5)):
        out.append(dict(family='control_php', name=f'control_php_{p}_{h}', raw=php(p, h)))
    return out


def inputs():
    training = {r['sha256'] for r in json.loads(F114.MANIFEST.read_text())['inputs']}
    xs, excluded, seen = [], [], set()
    for i, b in enumerate(bases()):
        raw = [tuple(c) for c in b['raw']]
        h = source_hash(R.physical_normalize(raw, Counter()))
        if h in training or h in seen:
            excluded.append(dict(name=b['name'], sha256=h, reason='training' if h in training else 'duplicate'))
            continue
        seen.add(h)
        for shuffle in (None, SHUFFLE0 + i):
            src = raw if shuffle is None else [tuple(c) for c in presentation(raw, shuffle)[0]]
            hs = source_hash(R.physical_normalize(src, Counter()))
            if shuffle is not None and (hs in training or hs in seen):
                excluded.append(dict(name=b['name'], sha256=hs, reason='shuffle collides'))
                continue
            seen.add(hs)
            xs.append(dict(family=b['family'], base=b['name'], shuffle=shuffle, raw=src, sha256=hs,
                           name=b['name'] + ('' if shuffle is None else f'_s{shuffle}')))
    return xs, excluded


def route_files():
    out = {}
    for mod in (F106, F114):
        for p, h in json.loads(mod.MANIFEST.read_text())['route_files'].items():
            assert U.file_hash(p) == h, f'{p} changed since {mod.__name__} froze'
            out[p] = h
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs, excluded = inputs()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, shuffle_seed0=SHUFFLE0, budget_cpu_seconds=BUDGET,
        routes=dict(F106='experiments.claude_f106_union.route', F114='experiments.claude_f114_union.route'),
        truth='Z3 on the original clauses (measure_cnf_one_bit_bounds.oracle)',
        route_files=route_files(), excluded=excluded,
        inputs=[dict(family=x['family'], base=x['base'], shuffle=x['shuffle'], name=x['name'], sha256=x['sha256'],
                     clauses=len(x['raw']), variables=len({abs(l) for c in x['raw'] for l in c})) for x in xs]),
        indent=1))
    print(f'froze {len(xs)} presentations of {len({x["base"] for x in xs})} bases; excluded {len(excluded)}')


def run():
    man = json.loads(MANIFEST.read_text())
    assert route_files() == man['route_files']
    xs, _ = inputs()
    assert [(x['name'], x['sha256']) for x in xs] == [(r['name'], r['sha256']) for r in man['inputs']]
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            truth = oracle(R.physical_normalize(x['raw'], Counter()))
            row = dict(family=x['family'], base=x['base'], name=x['name'], shuffle=x['shuffle'],
                       sha256=x['sha256'], truth=truth)
            for tag, route in (('f106', F106.route), ('f114', F114.route)):
                t = trial(x['raw'], truth, route, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_status'] = t['status']
                row[f'{tag}_step'] = next((k[5:] for k in t['work'] if k.startswith('step_')
                                           and not k.startswith('step_detail')), None)
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    summary = {}
    for fam in sorted({r['family'] for r in rows}) + ['ALL']:
        g = [r for r in rows if fam in ('ALL', r['family'])]
        s = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            s[f'{v}|presentations'] += 1
            for tag in ('f106', 'f114'):
                s[f'{v}|{tag}_decided'] += r[tag]
            s[f'{v}|f114_only'] += r['f114'] and not r['f106']
            s[f'{v}|f106_only'] += r['f106'] and not r['f114']
            s[f'{v}|both'] += r['f106'] and r['f114']
            s[f'{v}|unknown'] += not (r['f106'] or r['f114'])
            s['budget_stops_f114'] += r['f114_status'] == 'budget'
        bases_ = {}
        for r in g:
            bases_.setdefault(r['base'], []).append(r)
        s['unique_sources'] = len(bases_)
        s['unique_f114_decided_all_presentations'] = sum(all(r['f114'] for r in rs) for rs in bases_.values())
        s['unique_presentation_disagreements_f114'] = sum(len({r['f114'] for r in rs}) > 1 for rs in bases_.values())
        s['f114_cpu_max_decided'] = max((r['f114_cpu'] for r in g if r['f114']), default=None)
        summary[fam] = dict(sorted(s.items()))
    out = dict(summary=summary, load_average=dict(start=load_start, end=os.getloadavg()))
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
