"""V58: a unique-violator attack on V54's overlap heuristic.

V57's adversarial noise did not test V54's premise because the instances had
other Hall violators. Here:
  base   a left vertices, a right vertices; S (s = max(3, a // 10) rows) has
         3 edges into N (s - 1 right vertices); every other row has a private
         planted partner outside N plus 2 random edges. The instance is kept
         only if removing any single S row leaves a left-perfect matching
         (networkx), so every Hall violator -- every unsatisfiable core of the
         matching part -- uses all of S.
  noise  per S row, k clauses (x, f, g): x a random variable of that row, f, g
         fresh variables, each in its own fresh exclusion clique {f, d1, d2}
         (d1, d2 occur only there). Noise clauses are satisfiable on their own
         and are not a pigeon set; each overlaps one row (and noise sharing x),
         while that row overlaps all k of its noise clauses. Prepended.
Truth: UNSAT by construction (UNSAT base plus clauses).
Routes: V53 (structural), V54 (drop most-overlapping; V55 find), V58
two-order (V54, then on failure keep the most-overlapping candidates first and
drop their neighbours), V48's frozen dispatch.

Run from the repository root:
  python3 -m experiments.claude_v58_unique_violator --freeze   (once; commit)
  python3 -m experiments.claude_v58_unique_violator
Written by Opus (Claude Opus 5.5) for todo.md task V58.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v52_hall_panel as V52
import experiments.claude_v53_robust_hall as V53
import experiments.claude_v55_fast_hall as V55
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v58-unique-violator')
MANIFEST = OUT / 'manifest.json'
SEED = 20261258
SIZES = (50, 100, 200)
KS = (1, 2, 4, 8)


def base(rng, a):
    while True:
        left, right = list(range(a)), list(range(a, 2 * a))
        s = max(3, a // 10)
        S = rng.sample(left, s)
        N = rng.sample(right, s - 1)
        outside = [w for w in right if w not in N]
        partner = dict(zip([u for u in left if u not in S], rng.sample(outside, a - s)))
        edges = set()
        for u in left:
            if u in S:
                edges |= {(u, w) for w in rng.sample(N, min(3, len(N)))}
            else:
                edges.add((u, partner[u]))
                edges |= {(u, w) for w in rng.sample(right, 2)}
        edges = sorted(edges)
        if all(V52.has_left_perfect([v for v in left if v != u], right, [e for e in edges if e[0] != u])
               for u in S):
            return left, right, edges, S


def instance(rng, a, k):
    L, Rr, E, S = base(rng, a)
    raw, var = V52.matching_cnf(L, Rr, E)
    nxt = [len(var) + 1]

    def fresh():
        f, d1, d2 = nxt[0], nxt[0] + 1, nxt[0] + 2
        nxt[0] += 3
        return f, [(-f, -d1), (-f, -d2), (-d1, -d2)]
    noise, cliques = [], []
    for u in S:
        row = [var[e] for e in E if e[0] == u]
        for _ in range(k):
            f, cf = fresh()
            g, cg = fresh()
            noise.append((rng.choice(row), f, g))
            cliques += cf + cg
    return noise + raw + cliques


def instances():
    rng = random.Random(SEED)
    return [(a, k, s, instance(rng, a, k)) for a in SIZES for k in KS for s in range(2)]


def keep_hubs(cands):
    """Greedy independent set keeping the most-overlapping candidate first."""
    by_var = defaultdict(set)
    for i, c in enumerate(cands):
        for l in c:
            by_var[abs(l)].add(i)
    nb = {i: set() for i in range(len(cands))}
    for s in by_var.values():
        for i in s:
            nb[i] |= s - {i}
    alive, kept = set(nb), []
    while alive:
        best = max(alive, key=lambda i: (len(nb[i] & alive), -i))
        kept.append(best)
        alive -= nb[best] | {best}
    return [cands[i] for i in sorted(kept)]


def two_order(raw, work):
    a, m = V55.shaped_route(raw, work)
    if a is not None:
        return a, m
    cnf = [tuple(c) for c in raw]
    sub = V53.structural(cnf)
    exc = [c for c in sub if len(c) == 2 and c[0] < 0 and c[1] < 0]
    cands = list(dict.fromkeys(c for c in sub if not (len(c) == 2 and c[0] < 0 and c[1] < 0)))
    cert = V55.find(exc + keep_hubs(cands))
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v58_hubs'] += 1
    return False, None


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(a=a, k=k, seed=s, truth=False, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for a, k, s, raw in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v48_ordered_certified as V48
    import experiments.claude_v54_shaped_hall as V54
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(a, k, s) for a, k, s, _ in insts] == [(x['a'], x['k'], x['seed']) for x in man]
    routes = (('v53', V53.route), ('v54', V55.shaped_route), ('v58', two_order), ('v48', V48.route))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (a, k, s, raw), x in zip(insts, man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == x['sha256']
            row = dict(set='attack', a=a, k=k, seed=s, truth=False)
            for tag, rt in routes:
                t = trial([tuple(c) for c in raw], False, rt, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((w[5:] for w in t['work'] if w.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        # regression: two-order on V54's frozen panel (UNSAT noisy and SAT controls)
        for f, a, r, s, raw, truth in V54.instances():
            t = trial([tuple(c) for c in raw], truth, two_order, cutoff=True)
            row = dict(set='v54_panel', family=f, a=a, rate=r, seed=s, truth=truth,
                       v58=t['answer'] is not None, v58_cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    at = [x for x in rows if x['set'] == 'attack']
    vp = [x for x in rows if x['set'] == 'v54_panel']
    s = {f'a{a}|k{k}': {t: sum(x[t] for x in at if (x['a'], x['k']) == (a, k)) for t in ('v53', 'v54', 'v58', 'v48')}
         for a in SIZES for k in KS}
    s['totals'] = {t: sum(x[t] for x in at) for t in ('v53', 'v54', 'v58', 'v48')} | dict(n=len(at))
    s['v48_steps'] = dict(Counter(x['v48_step'] for x in at))
    s['max_cpu'] = {t: max(x[f'{t}_cpu'] for x in at) for t in ('v53', 'v54', 'v58', 'v48')}
    s['v54_panel'] = dict(noisy=sum(x['v58'] for x in vp if not x['truth']), noisy_n=sum(not x['truth'] for x in vp),
                          sat_certified=sum(x['v58'] for x in vp if x['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
