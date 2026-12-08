"""F70: pairwise filter + backtracking instead of the full joint-state product.

F69: on UNSAT inputs the group step walks all of product(*states) (4^(g-1)
combinations) before the split, about 1 s at g = 9. kept_ok is False for a
group none of whose ports lie in the table, so a cross table t is kept by a
combination iff some group touching t keeps it. search() below returns the
FIRST combination in product order that keeps every cross table, or None:
  * pairwise filter (arc consistency) over cross tables touching exactly
    two groups: a state is dropped only if it belongs to no consistent pair,
    hence to no solution -- the first solution is unchanged;
  * depth-first search over groups in index order, states in list order,
    rejecting a partial assignment as soon as some cross table whose groups
    are all assigned is kept by none of them -- lexicographic DFS returns
    the product's first solution.
state_groups_step is F66's pruned group step with only the product loop
replaced (built from F66's source; F66's file unchanged).
Checks:
  * identical chosen joint state (or None) against product(*states) on every
    input of F59 with >= 2 captured groups and all of F62's 40 g = 9 inputs;
  * enumeration CPU (product vs search) on F69's 33 UNSAT inputs;
  * F62's 40 g = 9 inputs through the production route at cap 512 with F66
    alone and with F66 + F70 (verdicts checked by trial()).

Run from the repository root: python3 -m experiments.claude_f70_state_search
Written by Opus (Claude Opus 5.5) for todo.md task F70.
"""
from collections import Counter
import inspect
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_f16_union as F16
import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f66_partial_pruning as F66
import experiments.cnf_two_center_router as R
from experiments.claude_f7_two_groups import kept_ok

OUT = Path('experiments/results/claude-f70-state-search')


def search(states, sts, port_type, cross, work=None):
    g = len(states)
    touch = [sorted({port_type[p][0] for p in t if p in port_type}) for t in cross]
    keeps = [{gi: [kept_ok(sts[gi], port_type, gi, o, X_, t) for (o, X_) in states[gi]] for gi in gs}
             for t, gs in zip(cross, touch)]
    alive = [list(range(len(s))) for s in states]
    pair = [(k, gs[0], gs[1]) for k, gs in enumerate(touch) if len(gs) == 2]
    changed = True
    while changed:
        changed = False
        for k, i, j in pair:
            for a, b in ((i, j), (j, i)):
                keep = [v for v in alive[a] if keeps[k][a][v] or any(keeps[k][b][u] for u in alive[b])]
                if len(keep) != len(alive[a]):
                    alive[a], changed = keep, True
        if any(not a for a in alive):
            if work is not None:
                work['f70_filter_empty'] += 1
            return None
    closing = [[] for _ in range(g)]          # tables whose last group (in index order) is gi
    for k, gs in enumerate(touch):
        if gs:
            closing[gs[-1]].append(k)
    choice = [None] * g

    def dfs(gi):
        if gi == g:
            return True
        for v in alive[gi]:
            choice[gi] = v
            if all(any(keeps[k][h][choice[h]] for h in touch[k]) for k in closing[gi]):
                if dfs(gi + 1):
                    return True
        return False

    if work is not None:
        work['f70_searches'] += 1
    return tuple(states[gi][choice[gi]] for gi in range(g)) if dfs(0) else None


def first_by_product(states, sts, port_type, cross):
    for combo in product(*states):
        if all(any(kept_ok(sts[gi], port_type, gi, o, X_, t) for gi, (o, X_) in enumerate(combo)) for t in cross):
            return combo
    return None


OLD = '''    for combo in product(*states):
        if all(any(kept_ok(sts[gi], port_type, gi, o, X_, t) for gi, (o, X_) in enumerate(combo)) for t in cross):
'''
NEW = '''    combo = _f70_search(states, sts, port_type, cross, work)
    if combo is not None:
        if True:
'''


def build():
    src = inspect.getsource(F66.pruned_groups_step)
    assert src.count(OLD) == 1
    src = src.replace(OLD, NEW).replace('def pruned_groups_step(raw, work):',
                                        'def state_groups_step(raw, work, *, _f70_search=None):', 1)
    ns = {}
    exec(compile(src, '<f70 state_groups_step>', 'exec'), F66.__dict__, ns)
    fn = ns['state_groups_step']
    fn.__kwdefaults__['_f70_search'] = search
    return fn


STATE_GROUPS_STEP = build()


def state_step(raw, work):
    with F42.both_sides():
        return STATE_GROUPS_STEP(raw, work)


def route_with(step, cap):
    def run(raw, work):
        saved = F22.ORIGINAL_GROUPS_STEP, F16.SPLIT_CAP
        F22.ORIGINAL_GROUPS_STEP, F16.SPLIT_CAP = step, cap
        try:
            with F58.hoisted():
                return F23.new_route(raw, work)
        finally:
            F22.ORIGINAL_GROUPS_STEP, F16.SPLIT_CAP = saved
    return run


def structures(raw):
    """The group step's states and cross tables, as F16 computes them (F42's rule)."""
    from experiments.claude_a4_cover_choice import minimal_covers
    from experiments.claude_f7_two_groups import capture_all, group_structure
    cnf = R.physical_normalize(raw, Counter())
    with F42.both_sides():
        groups, cert = capture_all(cnf)
    if cert is None or not groups:
        return None
    sts = [group_structure(c, a) for c, a, _ in groups]
    if any(s is None for s in sts):
        return None
    port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    tables = [set(en) for act, en in cert['blocks'] if act]
    intra, cross = {gi: [] for gi in range(len(sts))}, []
    for t in tables:
        gs = {port_type[p][0] for p in t if p in port_type}
        if any(p not in port_type for p in t):
            continue
        (intra[next(iter(gs))] if len(gs) == 1 else cross).append(t)
    covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    states = [[(o, X_) for o in '+-' for X_ in covers[gi]
               if all(kept_ok(st, port_type, gi, o, X_, t) for t in intra[gi])] for gi, st in enumerate(sts)]
    return states, sts, port_type, cross


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f59_union as F59
    import experiments.claude_f69_state_enumeration as F69
    from experiments.measure_cnf_one_type_repair import trial
    # 1. identical chosen joint state
    same = Counter()
    nine = F69.nine_group_unsat()
    import experiments.claude_f62_nine_groups as F62
    import random
    from experiments.claude_f18_many_groups import base
    from experiments.claude_f30_cover_counts import tables as cross_tables
    from experiments.claude_r4_coupled_guards import add_table
    rng = random.Random(F62.SEED)
    raw0, ports = base(F62.G)
    g9 = []
    truth9 = {r['name']: r['truth'] for r in json.loads((F62.OUT / 'run.json').read_text())['rows']}
    for n in range(F62.N):
        tset = cross_tables(rng, F62.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        g9.append(dict(panel='nine_groups', name=f'g9_{n}', raw=[tuple(c) for c in raw], truth=truth9[f'g9_{n}']))
    for x in F59.inputs() + g9:
        s = structures(x['raw'])
        if s is None or len(s[0]) < 2:
            same['skipped'] += 1
            continue
        states, sts, port_type, cross = s
        a, b = first_by_product(states, sts, port_type, cross), search(states, sts, port_type, cross)
        same['identical' if a == b else 'different'] += 1
        same['found' if a is not None else 'none'] += 1
    print(json.dumps(dict(same)), flush=True)
    # 2. enumeration CPU on F69's UNSAT inputs
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    cases = [('g7', x) for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [('g8', x) for x in F55.eight_group_inputs() if x['name'] in n8] + [('g9', x) for x in nine]
    enum = []
    for g, x in cases:
        states, sts, port_type, cross = structures(x['raw'])
        t0 = process_time()
        first_by_product(states, sts, port_type, cross)
        t1 = process_time()
        search(states, sts, port_type, cross)
        t2 = process_time()
        enum.append(dict(set=g, name=x['name'], product_cpu=round(t1 - t0, 4), search_cpu=round(t2 - t1, 4)))
        print(json.dumps(enum[-1]), flush=True)
    # 3. g = 9 production: F66 alone vs F66 + F70
    prod_rows = []
    for x in g9:
        a = trial(x['raw'], x['truth'], route_with(F66.pruned_step, 512), cutoff=True)
        b = trial(x['raw'], x['truth'], route_with(state_step, 512), cutoff=True)
        prod_rows.append(dict(name=x['name'], truth=x['truth'], f66=a['status'], f66_cpu=round(a['cpu_seconds'], 3),
                              f70=b['status'], f70_cpu=round(b['cpu_seconds'], 3)))
        print(json.dumps(prod_rows[-1]), flush=True)
    summary = dict(chosen_state=dict(same))
    for g in ('g7', 'g8', 'g9'):
        rs = [r for r in enum if r['set'] == g]
        summary[f'enum_{g}'] = dict(inputs=len(rs), product_cpu=round(sum(r['product_cpu'] for r in rs), 3),
                                    search_cpu=round(sum(r['search_cpu'] for r in rs), 3),
                                    product_max=max(r['product_cpu'] for r in rs),
                                    search_max=max(r['search_cpu'] for r in rs))
    for arm in ('f66', 'f70'):
        for v in (True, False):
            rs = [r for r in prod_rows if r['truth'] is v]
            summary[f'g9_{arm}_{"SAT" if v else "UNSAT"}'] = dict(
                decided=sum(r[arm] == 'decided' for r in rs), inputs=len(rs),
                max_cpu=max(r[f'{arm}_cpu'] for r in rs))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, enum=enum, production=prod_rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
