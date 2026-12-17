"""AO5: complement audit of a knight's-tour route (AN3's Warnsdorff search, made a route that works from blinded clauses).
The magic-square route the row also names was not built: AN11's sum gadgets would have to be decoded into numeric
cell values, which this round did not attempt (reported).
Tour route (literal space only):
  1. groups: the clauses of the most frequent large width N (2N of them) whose literals pairwise have at-most-one clauses
     are exactly-one groups; every literal must lie in exactly two groups.
  2. successor clauses: clauses with one literal h whose negation is a group literal ("head" -h) and all other literals
     group literals lying in one common group -- that group is a step group (t + 1), h's other group is h's cell group,
     and h's step group is t. The step groups must form one chain t -> t + 1 covering all N; the cell groups are the
     other family.
  3. knight graph: head cell -> tail cells; Warnsdorff (seeded ties, restarts) for a Hamiltonian path; model: the literal
     of (cell path[t], step t) true, every other group literal false; checked on every clause.
Sources: AM9's 196 + AM4 (5) + AM10 (5) + AN4 (14) + AN11 (4) = 224. Prediction: fires on AM4's n = 5, 6, 7 only (the
SAT members), declines everywhere else in under 0.1 s, 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao5_tour_route
Written by Opus (Claude Opus 5.5) for todo.md task AO5.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/ao5-tour-route')


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    w = Counter(len(c) for c in cnf)
    cand = [k for k, v in w.items() if k >= 4 and v == 2 * k]
    if not cand:
        return 'declined', 'no exactly-one group family'
    N = max(cand)
    groups = [c for c in cnf if len(c) == N]
    owner = defaultdict(list)
    for gi, g in enumerate(groups):
        for l in g:
            owner[l].append(gi)
    if any(len(v) != 2 for v in owner.values()) or len(owner) != N * N:
        return 'declined', 'literals not in exactly two groups'
    step_of, nxt = {}, {}
    heads = 0
    tail_group_of = {}
    for c in cnf:
        hs = [l for l in c if -l in owner]
        if len(hs) != 1 or len(c) < 2:
            continue
        h = -hs[0]
        tails = [l for l in c if l != -h]
        if not all(l in owner for l in tails):
            continue
        common = set(owner[tails[0]])
        for l in tails[1:]:
            common &= set(owner[l])
        if len(common) != 1:
            continue
        tg = common.pop()
        heads += 1
        tail_group_of.setdefault(h, set()).add(tg)
    if not heads:
        return 'declined', 'no successor clauses'
    tails = defaultdict(set)                       # group -> tail groups of its literals as heads
    for h, tgs in tail_group_of.items():
        if len(tgs) != 1:
            return 'declined', 'ambiguous successor'
        for g in owner[h]:
            tails[g] |= tgs
    all_groups = owner_groups(owner)
    stepset = {g for g in all_groups if len(tails[g]) <= 1}  # steps map to one tail group, the last step to none
    if len(stepset) != N:
        return 'declined', f'step groups: {len(stepset)}'
    nxt = {g: next(iter(tails[g])) for g in stepset if tails[g]}
    starts = [g for g in stepset if g not in set(nxt.values())]
    if len(starts) != 1:
        return 'declined', 'no unique first step'
    order = [starts[0]]
    while order[-1] in nxt and len(order) <= N:
        order.append(nxt[order[-1]])
    if len(order) != N or len(set(order)) != N:
        return 'declined', 'step chain'
    stepset = set(order)
    cells = sorted({g for gs in owner.values() for g in gs} - stepset)
    if len(cells) != N:
        return 'declined', 'cell groups'
    lit_at = {}
    for l, gs in owner.items():
        s = next(g for g in gs if g in stepset)
        cg = next(g for g in gs if g not in stepset)
        lit_at[(cg, s)] = l
    adj = defaultdict(set)
    for c in cnf:
        hs = [l for l in c if -l in owner]
        if len(hs) == 1 and all(l in owner for l in c if l != hs[0]):
            hc = next(g for g in owner[-hs[0]] if g not in stepset)
            for l in c:
                if l != hs[0]:
                    adj[hc].add(next(g for g in owner[l] if g not in stepset))
    path = warnsdorff(cells, adj)
    if path is None:
        return 'declined', 'no tour found'
    val = {abs(l): (l < 0) for l in owner}
    for t, cg in enumerate(path):
        l = lit_at[(cg, order[t])]
        val[abs(l)] = l > 0
    ok = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    return ('SAT' if ok else 'SAT_unchecked'), None


def owner_groups(owner):
    return sorted({g for gs in owner.values() for g in gs})


def warnsdorff(cells, adj, attempts=200):
    N = len(cells)
    for a in range(attempts):
        rng = random.Random(f'ao5:{a}')
        start = cells[a % N]
        path, seen = [start], {start}
        while len(path) < N:
            cand = [w for w in adj[path[-1]] if w not in seen]
            if not cand:
                break
            rng.shuffle(cand)
            w = min(cand, key=lambda w: sum(1 for u in adj[w] if u not in seen))
            path.append(w)
            seen.add(w)
        if len(path) == N:
            return path
    return None


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    cnf, name, truth = AM9.load(item)
    res, cpu = AN8.slice_(lambda c: route(c), cnf)
    fired = res in ('SAT', 'UNSAT')
    return dict(family=item['family'], name=name, truth=truth, result=res, cpu=cpu, fired=fired, wrong=fired and res == 'SAT' and truth is not True)


def main():
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    M = importlib.import_module('experiments.claude_an11_magic')
    for meta, _ in M.instances():
        items.append(dict(family='AN11', meta=meta, truth=meta['truth'], mod='experiments.claude_an11_magic', tag='an11', res='an11-magic'))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=2)
    s = dict(load=os.getloadavg(), sources=len(rows), fired=dict(Counter(r['family'] for r in rows if r['fired'])),
             wrong=sum(r['wrong'] for r in rows), unchecked=sum(r['result'] == 'SAT_unchecked' for r in rows),
             decline_max=max(r['cpu'] for r in rows if not r['fired']), decline_over_0_1s=sum(r['cpu'] > 0.1 for r in rows if not r['fired']),
             am4=[(r['name'], r['truth'], r['result'], r['cpu']) for r in rows if r['family'] == 'AM4'], magic_route='not built')
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
