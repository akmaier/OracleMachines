"""V42: twenty-second freeze -- every verdict with an independently checked certificate.

Route (one 10 CPU-second trial() budget):
  1. V41's cardinality certificate (pigeons / holes), search seeds raised to
     512 (V41 found certificates in only one of two presentations with 64);
  2. V40's GF(2) certificate (XOR equations summing to 0 = 1);
  3. V36's CDCL with RUP logging for the rest of the budget: UNSAT with a
     V18-checked proof, SAT with a model checked by trial().
Inputs: V38's 2,178 (every frozen panel) plus new held-out growing families
generated with seed 20261215 and frozen before inspection:
  * PHP(n+1, n), n = 10 … 20;
  * Tseitin on random 3-regular graphs, 400 / 600 / 800 / 1,000 vertices
    (odd total charge, UNSAT by construction);
  * random 3-CNF, n = 150 / 200 / 250, ratio 4.26, 3 seeds each (truth by
    the route itself is not trusted: Z3 decides truth up to its own limit;
    inputs Z3 cannot decide in 60 s are kept with truth None and scored
    only if a certificate is produced).

Run from the repository root:
  python3 -m experiments.claude_v42_certified --freeze   (once; commit)
  python3 -m experiments.claude_v42_certified
Written by Opus (Claude Opus 5.5) for todo.md task V42.
"""
from collections import Counter
import json
import os
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v38_cdcl_vs_union as V38
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v41_cardinality as V41
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import clause, php
from experiments.claude_v8_growing_families import tseitin
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v42-certified')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_v42_certified.py', 'experiments/claude_v36_cdcl_rup.py',
               'experiments/claude_v40_xor_reasoning.py', 'experiments/claude_v41_cardinality.py',
               'experiments/claude_v18_fast_rup.py']
V41.SEEDS = 512


def route(raw, work):
    a, m = V41.route(raw, work)
    if a is not None:
        return a, m
    a, m = V40.route(raw, work)
    if a is not None:
        return a, m
    return V36.route(raw, work)


def new_families():
    rng = random.Random(20261215)
    out = [('new', 'php', f'php_{n + 1}_{n}', php(n + 1, n), False) for n in range(10, 21)]
    out += [('new', 'tseitin', f'tseitin_{v}', tseitin(rng, v), False) for v in (400, 600, 800, 1000)]
    out += [('new', 'random', f'random_{n}_{s}', [clause(rng, list(range(1, n + 1))) for _ in range(round(4.26 * n))],
             None) for n in (150, 200, 250) for s in range(3)]
    return out


def truth_of(raw):
    import z3
    s = z3.Solver()
    s.set('timeout', 60000)
    x = {}
    for c in raw:
        s.add(z3.Or([(x.setdefault(abs(l), z3.Bool(f'x{abs(l)}')) if l > 0 else
                      z3.Not(x.setdefault(abs(l), z3.Bool(f'x{abs(l)}')))) for l in c]))
    r = s.check()
    return True if r == z3.sat else False if r == z3.unsat else None


def items():
    xs = [(g, p, n, raw, truth) for g, p, n, raw, truth, *_ in V38.items()]
    for g, p, n, raw, truth in new_families():
        if truth is None:
            truth = truth_of(raw)
        xs.append((g, p, n, raw, truth))
    return xs


def unknown_truth_run(raw):
    """Run the route under a 10 s ITIMER_PROF cutoff when truth is unknown; SAT models are checked here,
    UNSAT verdicts are certificate-checked inside the route."""
    import signal

    def expired(signum, frame):
        raise TimeoutError
    w = Counter()
    old = signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, 10.0)
    t0 = time.process_time()
    try:
        a, m = route(raw, w)
        if a:
            assert all(any(m[abs(l)] == (l > 0) for l in c) for c in raw)
        status = 'decided' if a is not None else 'declined'
    except TimeoutError:
        a, status = None, 'budget'
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)
    return dict(answer=a, status=status, cpu_seconds=time.process_time() - t0, work=w)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        dispatch='V41 cardinality (512 seeds) -> V40 GF(2) -> V36 CDCL with RUP',
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(group=g, panel=p, name=n, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for g, p, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    truths = {(r['group'], r['name']): r['truth'] for r in man['inputs']}
    xs = [(g, p, n, raw) for g, p, n, raw, *_ in V38.items()] + [(g, p, n, raw) for g, p, n, raw, _ in
                                                                  new_families()]
    assert [(g, n) for g, _, n, _ in xs] == [(r['group'], r['name']) for r in man['inputs']]
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, p, n, raw in xs:
            truth = truths[(g, n)]
            if truth is not None:
                t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            else:
                t = unknown_truth_run([tuple(c) for c in raw])
            step = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            row = dict(group=g, panel=p, name=n, truth=truth, decided=t['answer'] is not None,
                       answer=t['answer'], step=step, status=t['status'], cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        s[f'{r["group"]}|inputs'] += 1
        s[f'{r["group"]}|decided'] += r['decided']
        s[f'step|{r["step"]}'] += r['decided']
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['decided'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()),
               undecided=[{k: r[k] for k in ('group', 'panel', 'name', 'truth', 'status')} for r in rows
                          if not r['decided']])
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
