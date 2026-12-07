"""F37: where the split's per-kernel CPU goes, and whether per-group caching is possible.

Panel: F29's 12 g = 6 split refutations (F25 inputs with 64 joint covers).
(1) Phase breakdown: F22's group step with R.discover, R.replay and
    selector_route wrapped by process-time timers (charged per call, nested
    discover inside replay is not double counted because replay does not call
    discover). Recorded: CPU per phase, calls, kernels.
(2) Factorization: per-group caching of the repair is only sound if the part of
    the strong kernel that lies inside group g depends on g's own cover alone.
    For every input, all 64 strong kernels are rebuilt (F17's strong_kernel,
    F21 tie-break) and, per group g and own cover c, the number of distinct
    group-g parts across the other groups' covers is counted. 1 everywhere
    would permit caching; > 1 anywhere refutes it.

Run from the repository root: python3 -m experiments.claude_f37_kernel_cost
Written by Opus (Claude Opus 5.5) for todo.md task F37.
"""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C
import experiments.claude_f22_union as F22
import experiments.claude_cycle_repair as CR
import experiments.claude_f29_union as F29
import experiments.cnf_two_center_router as R
from experiments.claude_a3_optimal_repair import graph_family
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f21_template_ties import tie_break
from experiments.claude_r4_coupled_guards import coupled

OUT = Path('experiments/results/claude-f37-kernel-cost')


def group_ranges(g):
    out, off = [], 0
    for i in range(g):
        part = coupled([], 1) if i == 0 else graph_family([], 4, [(0, 1)])
        m = max(abs(l) for c in part for l in c)
        out.append((off, off + m))
        off += m
    return out


def timed(name, fn, acc):
    def wrapper(*a, **k):
        t0 = process_time()
        try:
            return fn(*a, **k)
        finally:
            acc[name + '_cpu'] += process_time() - t0
            acc[name + '_calls'] += 1
    return wrapper


def phases(raw):
    # The repair patch (claude_repair_compose.patched) calls the router through
    # claude_cycle_repair.ORIGINAL and restores R from it on exit, so the timers
    # wrap those entries; R's attributes are restored explicitly afterwards.
    acc = Counter()
    saved_r = R.discover, R.replay, R.selector_route
    saved_c = dict(CR.ORIGINAL)
    CR.ORIGINAL['discover'] = timed('discover', saved_c['discover'], acc)
    CR.ORIGINAL['replay'] = timed('replay', saved_c['replay'], acc)
    R.discover, R.replay = CR.ORIGINAL['discover'], CR.ORIGINAL['replay']
    R.selector_route = timed('selector_route', saved_r[2], acc)
    try:
        t0 = process_time()
        w = Counter()
        answer, _ = F22.groups_step(raw, w)
        acc['total_cpu'] = process_time() - t0
        acc['kernels'] = w['split_kernels_solved']
    finally:
        CR.ORIGINAL.clear()
        CR.ORIGINAL.update(saved_c)
        R.discover, R.replay, R.selector_route = saved_r
    assert answer is False
    return {k: round(v, 3) for k, v in acc.items()}


def factorization(raw, ranges):
    grp = lambda v: next((i for i, (a, b) in enumerate(ranges) if a < v <= b), -1)
    cnf = R.physical_normalize(raw, Counter())
    with tie_break():
        _, sts = C.recover(cnf)
        covs = [[sorted(p for t in X for p in st['classes'][t]) for X in [set(c) for c in minimal_covers(st['adj'])]]
                for st in sts]
        kern = {combo: C.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
                for combo in product(*[range(len(c)) for c in covs])}
    distinct = []
    for g in range(len(covs)):
        by = defaultdict(set)
        for combo, k in kern.items():
            by[combo[g]].add(frozenset(tuple(c) for c in k if {grp(abs(l)) for l in c} == {g}))
        distinct.append([len(by[c]) for c in sorted(by)])
    return dict(rebuilt_kernels=len(kern), kernel_sizes=sorted({len(k) for k in kern.values()}), distinct_parts=distinct,
                factorizes=all(n == 1 for d in distinct for n in d))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f29 = {}
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['panel'] == 'six_groups' and r['new'] and r['new_step'] == 'f16_split':
                f29[r['name']] = r
    assert len(f29) == 12
    ranges = group_ranges(6)
    rows = []
    for x in F29.inputs():
        if x['panel'] != 'six_groups' or x['name'] not in f29:
            continue
        row = dict(name=x['name'], **phases(x['raw']), **factorization(x['raw'], ranges))
        rows.append(row)
        print(json.dumps(row), flush=True)
    tot = Counter()
    for r in rows:
        for k in ('total_cpu', 'discover_cpu', 'replay_cpu', 'selector_route_cpu', 'kernels'):
            tot[k] += r.get(k, 0)
    summary = dict(inputs=len(rows), totals={k: round(v, 2) for k, v in tot.items()},
                   share={k: round(tot[k] / tot['total_cpu'], 3) for k in ('discover_cpu', 'replay_cpu',
                                                                           'selector_route_cpu')},
                   cpu_per_kernel=round(tot['total_cpu'] / tot['kernels'], 4),
                   factorizes=sum(r['factorizes'] for r in rows),
                   max_distinct_parts=max(n for r in rows for d in r['distinct_parts'] for n in d))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
