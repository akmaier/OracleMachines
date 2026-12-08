"""V11: a presentation-invariant separator choice for R1.

R1's find_separator takes the smallest-labelled articulation point, else the
first balanced 2-separator in label order. canonical_separator() orders the
same candidates by an invariant key instead:
  articulation point v: (size of the largest component of G - v, -number of
      components, degree, Weisfeiler-Lehman hash of v);
  2-separator {a, b} (min side >= 2, as before): (largest side, -sides,
      sorted degrees, sorted WL hashes);
and only a residual tie on the whole key falls back to labels (counted).
WL hashes: networkx weisfeiler_lehman_subgraph_hashes, 3 iterations, computed
only when the structural part of the key ties.
Patched at run time (no frozen file changes) into R1 (separator_route), F23
(largest_component gating) and V7 (decide).

Measured:
  1. V3 mate pairs whose separators correspond under the shuffle map, old
     against new; residual label ties;
  2. F114's route with the new choice on V3's 232 presentations: unique
     sources decided in one presentation only, old (V3 run) against new;
  3. F114's route with the new choice on all 1,489 F114 inputs: gains,
     losses and step changes against F114's run, with 0 wrong (trial());
  4. V7's warm cache with the new choice (panel order): hits / lookups;
  5. recognition cost: CPU of old and new choice per input (V3 + F114 sets).

Run from the repository root: python3 -m experiments.claude_v11_canonical_separator
Written by Opus (Claude Opus 5.5) for todo.md task V11.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
from pathlib import Path
import time

import networkx as nx

import experiments.claude_f23_union as F23
import experiments.claude_r1_separator_clauses as R1
import experiments.claude_v3_transfer_panel as V3
import experiments.claude_v7_component_cache as V7
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal, two_separators
from experiments.measure_cnf_one_bit_bounds import presentation
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v11-canonical-separator')
OLD = R1.find_separator
STATS = Counter()


def _wl(g):
    h = nx.weisfeiler_lehman_subgraph_hashes(g, iterations=3)
    return {v: hs[-1] for v, hs in h.items()}


def canonical_separator(g):
    arts = list(nx.articulation_points(g))
    if arts:
        keys = {}
        for v in arts:
            sizes = [len(c) for c in nx.connected_components(g.subgraph(u for u in g if u != v))]
            keys[v] = (max(sizes), -len(sizes), g.degree(v))
        best = min(keys.values())
        cand = [v for v in arts if keys[v] == best]
        if len(cand) > 1:
            wl = _wl(g)
            k2 = {v: wl[v] for v in cand}
            b2 = min(k2.values())
            cand = [v for v in cand if k2[v] == b2]
            if len(cand) > 1:
                STATS['residual_label_ties'] += 1
        return [min(cand)]
    bal = [(s, sizes) for s, sizes in two_separators(g) if min(sizes) >= 2]
    if not bal:
        return None
    keys = {tuple(s): (max(sizes), -len(sizes), tuple(sorted(g.degree(v) for v in s))) for s, sizes in bal}
    best = min(keys.values())
    cand = [s for s in keys if keys[s] == best]
    if len(cand) > 1:
        wl = _wl(g)
        k2 = {s: tuple(sorted(wl[v] for v in s)) for s in cand}
        b2 = min(k2.values())
        cand = [s for s in cand if k2[s] == b2]
        if len(cand) > 1:
            STATS['residual_label_ties'] += 1
    return list(min(cand))


@contextmanager
def canonical():
    saved = (R1.find_separator, F23.find_separator, V7.find_separator)
    R1.find_separator = F23.find_separator = V7.find_separator = canonical_separator
    try:
        yield
    finally:
        R1.find_separator, F23.find_separator, V7.find_separator = saved


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def mate_correspondence(xs, choose):
    by = defaultdict(dict)
    for x in xs:
        by[x['base']][x['shuffle']] = x
    same = diff = none = 0
    cost = []
    for d in by.values():
        base = d[None]
        mate = next(v for k, v in d.items() if k is not None)
        t0 = time.process_time()
        s0 = choose(primal(R.physical_normalize(base['raw'], Counter())))
        s1 = choose(primal(R.physical_normalize(mate['raw'], Counter())))
        cost.append((time.process_time() - t0) / 2)
        if s0 is None or s1 is None:
            none += 1
            continue
        mp = presentation([list(c) for c in base['raw']], mate['shuffle'])[1]
        if sorted(abs(mp[v]) for v in s0) == sorted(s1):
            same += 1
        else:
            diff += 1
    return dict(corresponding=same, different=diff, no_separator=none,
                mean_choice_cpu=round(sum(cost) / len(cost), 4), max_choice_cpu=round(max(cost), 4))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    xs, _ = V3.inputs()
    out = {}
    out['mates_old'] = mate_correspondence(xs, OLD)
    STATS.clear()
    out['mates_new'] = mate_correspondence(xs, canonical_separator)
    out['mates_new_residual_label_ties'] = STATS['residual_label_ties']
    print(json.dumps(out), flush=True)
    # 2. V3 panel with the new choice.
    import experiments.claude_f114_union as F114
    v3old = {r['name']: r for r in json.loads((V3.OUT / 'run.json').read_text())['rows']}
    rows = []
    with canonical():
        for x in xs:
            t = trial(x['raw'], v3old[x['name']]['truth'], F114.route, cutoff=True)
            rows.append(dict(name=x['name'], base=x['base'], family=x['family'], new=t['answer'] is not None,
                             step=step_of(t), cpu=round(t['cpu_seconds'], 3), old=v3old[x['name']]['f114'],
                             old_step=v3old[x['name']]['f114_step']))
    by = defaultdict(list)
    for r in rows:
        by[r['base']].append(r)
    out['v3'] = dict(presentations=len(rows), gained=sum(r['new'] and not r['old'] for r in rows),
                     lost=sum(r['old'] and not r['new'] for r in rows),
                     step_changed=sum(r['new'] and r['old'] and r['step'] != r['old_step'] for r in rows),
                     one_presentation_old=sum(len({r['old'] for r in rs}) > 1 for rs in by.values()),
                     one_presentation_new=sum(len({r['new'] for r in rs}) > 1 for rs in by.values()))
    print(json.dumps(dict(v3=out['v3'])), flush=True)
    (OUT / 'v3_rows.json').write_text(json.dumps(rows))
    # 4. V7 warm cache, panel order.
    truth = {r['name']: r['truth'] for r in v3old.values()}
    sep_inputs = [dict(x, truth=truth[x['name']]) for x in xs
                  if OLD(primal(R.physical_normalize(x['raw'], Counter()))) is not None]
    with canonical():
        warm, _ = V7.run(sep_inputs, 'warm')
    out['v7_warm_new'] = {k: warm[k] for k in ('hits', 'misses', 'cpu_total', 'decisions')}
    print(json.dumps(dict(v7=out['v7_warm_new'])), flush=True)
    # 3. All F114 inputs with the new choice.
    f114 = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f114[(r['panel'], r['name'])] = r
    s = Counter()
    changed = []
    with open(OUT / 'f114_rows.jsonl', 'w') as log, canonical():
        for x in F114.inputs():
            old = f114[(x['panel'], x['name'])]
            t = trial(x['raw'], old['truth'], F114.route, cutoff=True)
            new, step = t['answer'] is not None, step_of(t)
            s['inputs'] += 1
            s['gained'] += new and not old['new']
            s['lost'] += old['new'] and not new
            s['step_changed'] += new and old['new'] and step != old['new_step']
            s[f'step|{step}'] += new
            s['old_r1'] += old['new'] and old['new_step'] == 'r1_separator'
            s['new_r1'] += new and step == 'r1_separator'
            s['budget'] += t['status'] == 'budget'
            if new != old['new'] or (new and step != old['new_step']):
                changed.append(dict(panel=x['panel'], name=x['name'], old=old['new'], new=new,
                                    old_step=old['new_step'], new_step=step, cpu=round(t['cpu_seconds'], 3)))
            log.write(json.dumps(dict(panel=x['panel'], name=x['name'], new=new, step=step,
                                      cpu=round(t['cpu_seconds'], 3), status=t['status'])) + '\n')
    out['f114'] = dict(sorted(s.items()))
    out['f114_changed'] = changed
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
