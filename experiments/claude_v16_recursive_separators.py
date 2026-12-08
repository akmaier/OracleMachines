"""V16: recursive separator decomposition in front of F114's route.

R1 splits once and runs DPLL on the remaining components; V8 / V13 show it
times out on near-threshold separator chains of 16+ blocks. rsolve() below
recurses instead:
  1. unit propagation (conflict -> UNSAT);
  2. split into connected components, solved independently;
  3. a component of <= 128 variables, or without a separator, goes to DPLL
     (claude_b2_separator_decide.dpll_model);
  4. otherwise a balanced small cut S (balanced_cut: minimum vertex cut of
     at most 4 vertices across the middle band of a double-sweep BFS axis --
     R1's own 2-separator search is gated at 128 variables and cubic); for each
     boundary value beta, the conditioned formula is solved recursively
     (memoized by clause set); the first beta under which every part is SAT
     gives the model; if none, a refutation table with one row per beta
     (the failing part's variables) is recorded.
Route: recursive_route() runs rsolve when the normalized source has a
separator and more than 128 variables, else declines; F114's route then
runs on what remains of the same 10 CPU-second trial() budget.
Certification: every SAT model is checked on the original clauses by
trial(); every UNSAT verdict's TOP-LEVEL table is checked by V1's strict
checker (rows of kind 'component' refuted by Z3, 'separator_clause' rows
evaluated).
Inputs: V8's chain_len family extended to 128 and 256 blocks (ratio 4.4,
as V8) and the same at ratio 3.2 (near-threshold, as V13); V13's frozen
separator families (sepchain / portstar, unperturbed and perturbed).
Comparator: F114's route alone (V8 / V13 rows, fresh runs for new sizes).

Run from the repository root: python3 -m experiments.claude_v16_recursive_separators
(--summarize rebuilds run.json from run.jsonl)
Written by Opus (Claude Opus 5.5) for todo.md task V16.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
import time

import networkx as nx

import experiments.claude_f114_union as F114
import experiments.claude_v1_separator_checker as V1
import experiments.claude_v13_tuned_panel as V13
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.claude_b2_separator_decide import dpll_model
from experiments.claude_v8_growing_families import chain
from experiments.measure_cnf_one_bit_bounds import oracle
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v16-recursive-separators')
SMALL = 128
MAX_CUT = 4


def balanced_cut(g):
    """A small separator in the middle of the graph's longest BFS axis, or None.

    Double-sweep BFS (start: the node of least degree, ties by label) gives two
    far-apart nodes s, t at distance d; A = nodes within d/2 - 2 of s, B = nodes
    at least d/2 + 2 from s; the minimum vertex cut between A and B (via two
    super-nodes) is returned if it has at most MAX_CUT vertices.
    """
    if g.number_of_nodes() < 4:
        return None
    start = min(g.nodes, key=lambda v: (g.degree(v), v))
    d0 = nx.single_source_shortest_path_length(g, start)
    s = max(d0, key=lambda v: (d0[v], -v))
    ds = nx.single_source_shortest_path_length(g, s)
    d = max(ds.values())
    if d < 6:
        return None
    A = [v for v, x in ds.items() if x <= d // 2 - 2]
    B = [v for v, x in ds.items() if x >= d // 2 + 2]
    h = g.copy()
    h.add_edges_from(('_S', v) for v in A)
    h.add_edges_from(('_T', v) for v in B)
    cut = nx.minimum_node_cut(h, '_S', '_T')
    return sorted(cut) if 0 < len(cut) <= MAX_CUT else None


def propagate(clauses, assign):
    """Unit propagation on clause tuples; returns (simplified clauses, assignment) or None on conflict."""
    assign = dict(assign)
    cls = [tuple(c) for c in clauses]
    while True:
        out, unit = [], None
        for c in cls:
            if any(assign.get(abs(l)) == (l > 0) for l in c):
                continue
            rest = tuple(l for l in c if abs(l) not in assign)
            if not rest:
                return None
            if len(rest) == 1 and unit is None:
                unit = rest[0]
            out.append(rest)
        if unit is None:
            return out, assign
        assign[abs(unit)] = unit > 0
        cls = out


def rsolve(clauses, memo, meter, top=None):
    """Model dict over the clauses' variables, or None if UNSAT."""
    key = frozenset(frozenset(c) for c in clauses)
    if key in memo:
        meter['memo_hits'] += 1
        return memo[key]
    meter['calls'] += 1
    r = propagate(clauses, {})
    if r is None:
        memo[key] = None
        return None
    cls, assign = r
    if not cls:
        memo[key] = assign
        return assign
    g = primal(cls)
    comps = list(nx.connected_components(g))
    if len(comps) > 1:
        model = dict(assign)
        for comp in comps:
            sub = [c for c in cls if abs(c[0]) in comp]
            m = rsolve(sub, memo, meter)
            if m is None:
                memo[key] = None
                return None
            model.update(m)
        memo[key] = model
        return model
    sep = balanced_cut(g) if g.number_of_nodes() > SMALL else None
    if sep is None:
        meter['dpll_leaves'] += 1
        m = dpll_model(cls)
        if m is None:
            memo[key] = None
            return None
        model = dict(assign)
        model.update({abs(l): l > 0 for l in m})
        memo[key] = model
        return model
    meter['splits'] += 1
    meter['max_separator'] = max(meter['max_separator'], len(sep))
    rows = []
    for bits in product((False, True), repeat=len(sep)):
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        m = rsolve(cls + units, memo, meter)
        if m is not None:
            model = dict(assign)
            model.update(m)
            memo[key] = model
            return model
        rows.append(bits)
    if top is not None:
        top.update(separator=list(sep), clauses=cls, assign=assign)
    memo[key] = None
    return None


def top_table(raw, sep):
    """R1-format refutation table for the source under its top separator (for V1's checker)."""
    cnf = R.physical_normalize(raw, Counter())
    g = primal(cnf)
    S = set(sep)
    comps = [sorted(c) for c in nx.connected_components(g.subgraph(v for v in g if v not in S))]
    sep_cl = [c for c in cnf if {abs(l) for l in c} <= S]
    rows = []
    for bits in product((False, True), repeat=len(sep)):
        val = dict(zip(sep, bits))
        dead = next((c for c in sep_cl if not any(val[abs(l)] == (l > 0) for l in c)), None)
        if dead is not None:
            rows.append(dict(kind='separator_clause', boundary={str(v): b for v, b in val.items()},
                             clause=list(dead)))
            continue
        units = [(v if b else -v,) for v, b in val.items()]
        bad = next((comp for comp in comps
                    if not oracle([c for c in cnf if {abs(l) for l in c} & set(comp)] + units)), None)
        if bad is None:
            return None
        rows.append(dict(kind='component', boundary={str(v): b for v, b in val.items()}, component_variables=bad))
    return dict(separator=list(sep), refutation=rows)


def recursive_route(raw, work):
    cnf = R.physical_normalize(raw, Counter())
    g = primal(cnf)
    if g.number_of_nodes() <= SMALL or balanced_cut(g) is None:
        return None, None
    meter = Counter()
    try:
        m = rsolve([tuple(c) for c in cnf], {}, meter)
    finally:
        work.update({f'v16_{k}': v for k, v in meter.items()})
    work['step_v16_recursive'] += 1
    if m is None:
        return False, None
    return True, {abs(l): m.get(abs(l), False) for c in raw for l in c}


def composite(raw, work):
    a, m = recursive_route(raw, work)
    if a is not None:
        return a, m
    work.pop('step_v16_recursive', None)
    return F114.route(raw, work)


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def inputs():
    rng = random.Random(20261212)
    xs = []
    for r in (4.4, 3.2):
        for k in (8, 16, 32, 64, 128, 256):
            for s in range(3):
                xs.append(dict(family=f'chain_r{r}', name=f'chain_r{r}_k{k}_{s}', size=k, raw=chain(rng, k, 2, r=r)))
    v13, _ = V13.inputs()
    xs += [dict(family=x['family'], name=x['name'], size=None, raw=x['raw']) for x in v13
           if x['family'].startswith(('sepchain', 'portstar'))]
    return xs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v13rows = {r['name']: r for r in json.loads((V13.OUT / 'run.json').read_text())['rows']}
    rows, s = [], Counter()
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in inputs():
            raw = [tuple(c) for c in x['raw']]
            cnf = R.physical_normalize(raw, Counter())
            old = v13rows.get(x['name'])
            truth = old['truth'] if old else oracle(cnf)
            if old:
                base = dict(decided=old['decided'], status=old['status'], step=old['step'], cpu=old['cpu'])
            else:
                t0 = trial(raw, truth, F114.route, cutoff=True)
                base = dict(decided=t0['answer'] is not None, status=t0['status'], step=step_of(t0),
                            cpu=round(t0['cpu_seconds'], 3))
            t = trial(raw, truth, composite, cutoff=True)
            row = dict(family=x['family'], name=x['name'], size=x['size'], variables=len({abs(l) for c in raw
                                                                                          for l in c}),
                       truth=truth, f114=base, new=t['answer'] is not None, status=t['status'], step=step_of(t),
                       cpu=round(t['cpu_seconds'], 3),
                       meter={k[4:]: v for k, v in t['work'].items() if k.startswith('v16_')})
            if t['answer'] is False and row['step'] == 'v16_recursive':
                sep = balanced_cut(primal(cnf))
                info = top_table(raw, sep)
                row['v1_check'] = 'no table' if info is None else V1.check(raw, info)[1]
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    summarize(rows)


def summarize(rows):
    s = Counter()
    for row in rows:
        base = row['f114']
        s[f'{row["family"]}|inputs'] += 1
        s[f'{row["family"]}|f114_decided'] += base['decided']
        s[f'{row["family"]}|new_decided'] += row['new']
        s[f'{row["family"]}|gained'] += row['new'] and not base['decided']
        s[f'{row["family"]}|lost'] += base['decided'] and not row['new']
        if 'v1_check' in row:
            s['v1_tables'] += 1
            s['v1_accepted'] += row['v1_check'] == 'accepted'
    firsts = {}
    for fam in ('chain_r4.4', 'chain_r3.2'):
        for tag, key in (('f114', lambda r: r['f114']['decided']), ('new', lambda r: r['new'])):
            bad = sorted(r['size'] for r in rows if r['family'] == fam and not key(r))
            firsts[f'{fam}|{tag}_first_not_decided'] = bad[0] if bad else None
    out = dict(summary=dict(sorted(s.items())), first_not_decided=firsts)
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    import sys
    if '--summarize' in sys.argv:
        summarize([json.loads(l) for l in (OUT / 'run.jsonl').read_text().splitlines()])
    else:
        main()
