"""F102: a denser third family (all four ends, 2g..3g cross tables) through F93's route.

As F101 except: cross-table ends from {a0, a1, N, P}, 2g to 3g tables, seed 20261223.

F101's description:

Family 3: group 0 is an R4 coupled group with k = 2 (r = 6); groups 1..g-1
are graph_family parts with r chosen in {4, 5} and one edge (0, 1) or two
edges (0, 1), (2, 3), each at random per group; ports a0, a1, N, P (F7's
endpoints with the group's r). Cross tables: g - 1 .. 2g of them, two- or
three-group with probability 1/2, using only the N and P ends; seed
20261222, 40 inputs per g.
Route: F93's frozen route (cap 1,024 after reduction, assembled kernels,
10 s). Truth: the oracle; trial() checks every verdict and model.

Run from the repository root: python3 -m experiments.claude_f102_dense_third_family
Written by Opus (Claude Opus 5.5) for todo.md task F102.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f93_union as F75          # route of the fourteenth union (F93)
import experiments.cnf_two_center_router as R
from experiments.claude_a3_optimal_repair import graph_family
from experiments.claude_f7_two_groups import endpoints, shift
from experiments.claude_r4_coupled_guards import add_table, coupled
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f102-dense-third-family')
SEED, N = 20261223, 40
NAMES = ['a0', 'a1', 'N', 'P']


def base3(g, rng):
    raw, ports, off, shape = [], [], 0, []
    for i in range(g):
        if i == 0:
            part, r = coupled([], 2), 6
        else:
            r = rng.choice((4, 5))
            edges = rng.choice(([(0, 1)], [(0, 1), (2, 3)]))
            part = graph_family([], r, edges)
        shape.append(r)
        ep = endpoints(part, r)
        raw += shift(part, off)
        ports.append({k: (v + off if v > 0 else v - off) for k, v in ep.items()})
        off += max(abs(l) for c in part for l in c)
    return raw, ports, shape


def tables3(rng, g):
    out = []
    for _ in range(rng.randint(2 * g, 3 * g)):
        if rng.random() < 0.5:
            i, j = sorted(rng.sample(range(g), 2))
            out.append(((i, rng.choice(NAMES)), (j, rng.choice(NAMES))))
        else:
            i, j, k = sorted(rng.sample(range(g), 3))
            out.append(((i, rng.choice(NAMES)), (j, rng.choice(NAMES)), (k, rng.choice(NAMES))))
    return out


def inputs():
    rng = random.Random(SEED)
    xs = []
    for g in (6, 8):
        for n in range(N):
            raw0, ports, _ = base3(g, rng)
            raw = list(raw0)
            for t in tables3(rng, g):
                lits = [ports[i][x] for i, x in t]
                if len(lits) == 2:
                    lits.append(lits[1])
                raw = add_table(raw, lits)
            raw = [tuple(c) for c in raw]
            xs.append(dict(g=g, name=f'f3d_g{g}_{n}', raw=raw, sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def covers_per_group(cnf):
    from experiments.claude_a4_cover_choice import minimal_covers
    from experiments.claude_f7_two_groups import capture_all, group_structure
    with F42.both_sides():
        groups, _ = capture_all(cnf)
    out = []
    for c, a, _ in groups:
        st = group_structure(c, a)
        out.append(None if st is None else len(minimal_covers(st['adj'])))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for x in inputs():
        cnf = R.physical_normalize(x['raw'], Counter())
        truth = oracle(cnf)
        t = trial(x['raw'], truth, F75.route, cutoff=True)
        w = t['work']
        step = next((k[5:] for k in w if k.startswith('step_') and not k.startswith('step_detail')), None)
        rows.append(dict(g=x['g'], name=x['name'], sha256=x['sha256'], truth=truth, status=t['status'],
                         step=step if t['answer'] is not None else None, cpu=round(t['cpu_seconds'], 3),
                         covers=covers_per_group(cnf), over_cap=w['split_over_cap'], pruned=w['split_pruned'],
                         collapsed=w['f73_collapsed_covers'], kernels=w['split_kernels_solved'],
                         no_clash=w['split_no_clash']))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in (6, 8):
        for v in (True, False):
            rs = [r for r in rows if r['g'] == g and r['truth'] is v]
            if not rs:
                continue
            summary[f'g{g}_{"SAT" if v else "UNSAT"}'] = dict(
                inputs=len(rs), decided=sum(r['status'] == 'decided' for r in rs),
                status=dict(Counter(r['status'] for r in rs)), steps=dict(Counter(r['step'] for r in rs)),
                max_cpu_decided=max((r['cpu'] for r in rs if r['status'] == 'decided'), default=None),
                covers=dict(Counter(str(sorted(set(c for c in r['covers'] if c is not None))) for r in rs)),
                over_cap=sum(r['over_cap'] > 0 for r in rs), with_pruning=sum(r['pruned'] > 0 for r in rs),
                with_collapse=sum(r['collapsed'] > 0 for r in rs))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
