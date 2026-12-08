"""F69: worst-case joint-state enumeration before the split.

For UNSAT inputs the group step tries every combination in
product(*states) (each group: orientation x minimal cover, filtered by its
intra-group tables) against the cross tables before it falls through to the
split. Recomputed here exactly as in F16's group step (under F42's rule):
states per group, the size of the product, the number of combinations
checked, and the CPU of the enumeration, on F55's 12 g = 8 and F62's 10 g = 9
UNSAT inputs (and F46's 11 g = 7 for the trend). Also counted: how many
states survive a pairwise (arc-consistency) filter over the cross tables --
a state of group i is dropped when, for some cross table touching only
groups i and j, no state of j together with it keeps the table.

Run from the repository root: python3 -m experiments.claude_f69_state_enumeration
Written by Opus (Claude Opus 5.5) for todo.md task F69.
"""
from collections import Counter
from itertools import product
import json
from math import prod
from pathlib import Path
import random
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f46_seven_groups as F46
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_f55_eight_in_dispatcher as F55
import experiments.claude_f62_nine_groups as F62
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables as cross_tables
from experiments.claude_f7_two_groups import capture_all, group_structure, kept_ok
from experiments.claude_r4_coupled_guards import add_table

OUT = Path('experiments/results/claude-f69-state-enumeration')


def enumerate_states(raw):
    cnf = R.physical_normalize(raw, Counter())
    with F42.both_sides():
        groups, cert = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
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
    t0 = process_time()
    checked, found = 0, False
    for combo in product(*states):
        checked += 1
        if all(any(kept_ok(sts[gi], port_type, gi, o, X_, t) for gi, (o, X_) in enumerate(combo)) for t in cross):
            found = True
            break
    cpu = process_time() - t0
    # Pairwise filter over cross tables touching exactly two groups.
    alive = [list(s) for s in states]
    pairs = []
    for t in cross:
        gs = sorted({port_type[p][0] for p in t})
        if len(gs) == 2:
            pairs.append((t, gs[0], gs[1]))
    changed = True
    while changed:
        changed = False
        for t, i, j in pairs:
            for a, b in ((i, j), (j, i)):
                keep = [s for s in alive[a] if any(kept_ok(sts[a], port_type, a, *s, t) or
                                                   kept_ok(sts[b], port_type, b, *u, t) for u in alive[b])]
                if len(keep) != len(alive[a]):
                    alive[a], changed = keep, True
    return dict(groups=len(sts), states=[len(s) for s in states], product=prod(len(s) for s in states),
                checked=checked, found=found, enum_cpu=round(cpu, 3),
                cross_tables=len(cross), pairwise_cross=len(pairs),
                states_after_filter=[len(s) for s in alive], product_after_filter=prod(len(s) for s in alive))


def nine_group_unsat():
    rng = random.Random(F62.SEED)
    raw0, ports = base(F62.G)
    names = {r['name'] for r in json.loads((F62.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    xs = []
    for n in range(F62.N):
        tset = cross_tables(rng, F62.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        if f'g9_{n}' in names:
            xs.append(dict(name=f'g9_{n}', raw=[tuple(c) for c in raw]))
    return xs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    cases = [('g7', x) for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [('g8', x) for x in F55.eight_group_inputs() if x['name'] in n8]
    cases += [('g9', x) for x in nine_group_unsat()]
    rows = []
    for g, x in cases:
        rows.append(dict(set=g, name=x['name'], **enumerate_states(x['raw'])))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in ('g7', 'g8', 'g9'):
        rs = [r for r in rows if r['set'] == g]
        summary[g] = dict(inputs=len(rs), found=sum(r['found'] for r in rs),
                          checked=[min(r['checked'] for r in rs), max(r['checked'] for r in rs)],
                          enum_cpu=[min(r['enum_cpu'] for r in rs), max(r['enum_cpu'] for r in rs)],
                          product_after_filter=[min(r['product_after_filter'] for r in rs),
                                                max(r['product_after_filter'] for r in rs)])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
