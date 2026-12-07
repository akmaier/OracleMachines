"""R1: respect clauses that lie entirely on the separator (revised B2 route).

The frozen B2/B4 rule (claude_b2_separator_decide.separator_route, file hash
frozen by B4 and left untouched here) assigns every clause to the components
it touches. A clause whose variables all lie in the separator S touches no
component and was silently dropped:
  [(1,), (1,2), (1,3)]  articulation point 1; both components accept x1 = 0,
                        so the lifted model violates (1,) -> assertion;
  + (-1,)               UNSAT source; the same row looks satisfiable.

Revised route (same recognition and reuse as B2):
  0. an empty clause after normalization is an immediate, replayable UNSAT;
  1. separator-only clauses are kept in their own table: for each boundary
     assignment they are evaluated first, and a falsified one is the row's
     refutation (charged as separator_clause_literals);
  2. otherwise the component messages are computed exactly as in B2;
  3. SAT: union model checked on every original clause (now returns a decline
     rather than asserting if the check fails);
  4. UNSAT: a refutation table, one row per boundary assignment, naming either
     a falsified separator clause (checked by evaluation) or a component whose
     clauses plus the boundary units Z3 refutes. The table is saved and
     replayed by replay_refutation() from the original clauses alone.

Panels:
  * the two Codex witnesses, canonical and signed (presentations 612383, 1201);
  * a binary separator clause on a two-variable cut (no articulation point),
    SAT without it, UNSAT with (-1 v -2), canonical and signed;
  * two K4 cliques sharing one vertex (min degree 3, articulation point);
  * the 96 B2 development controls and 88 B4 holdout inputs (184): verdicts,
    seconds and table rows of the frozen route vs the revised route.

Run from the repository root: python3 -m experiments.claude_r1_separator_clauses
Written by Opus (Claude Opus 5.5) for todo.md task R1.
"""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import time

import networkx as nx

import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal, two_separators
from experiments.claude_b2_separator_decide import control, dpll_model, separator_route as frozen_route
from experiments.claude_b4_fresh_holdout import FROZEN, perturb, random_cnf
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash

SIGNED = (612383, 1201)


def find_separator(g):
    arts = sorted(nx.articulation_points(g))
    if arts:
        return arts[:1]
    bal = [s for s, sizes in two_separators(g) if min(sizes) >= 2]
    return list(bal[0]) if bal else None


def separator_route(raw, counts):
    t0 = time.process_time()
    cnf = R.physical_normalize(raw, Counter())
    if any(len(c) == 0 for c in cnf):
        return False, 'empty_clause', dict(refutation=[dict(kind='empty_clause')])
    g = primal(cnf)
    sep = find_separator(g)
    counts['recognition_seconds'] = round(time.process_time() - t0, 3)
    if sep is None:
        return None, 'no_separator', None
    S = set(sep)
    comps = [sorted(c) for c in nx.connected_components(g.subgraph(v for v in g.nodes if v not in S))]
    comp_clauses = [[c for c in cnf if {abs(l) for l in c} & set(comp)] for comp in comps]
    sep_clauses = [c for c in cnf if {abs(l) for l in c} <= S]
    counts['separator_clauses'] = len(sep_clauses)
    rep, maps = [], []
    for i, comp in enumerate(comps):
        found = None
        for j in rep:
            if len(comps[j]) != len(comp):
                continue
            bij = dict(zip(comp, comps[j]))
            mapped = {tuple(sorted((bij.get(abs(l), abs(l)) * (1 if l > 0 else -1) for l in c), key=abs))
                      for c in comp_clauses[i]}
            counts['bijection_checks'] += 1
            if mapped == {tuple(sorted(c, key=abs)) for c in comp_clauses[j]}:
                found = (j, bij)
                break
        if found is None:
            rep.append(i)
            maps.append((i, None))
        else:
            maps.append(found)
            counts['reuse_hits'] += 1
    messages, table = {}, []
    for bits in product((False, True), repeat=len(sep)):
        value = dict(zip(sep, bits))
        dead = None
        for k, c in enumerate(sep_clauses):
            counts['separator_clause_literals'] += len(c)
            if not any(value[abs(l)] == (l > 0) for l in c):
                dead = k
                break
        if dead is not None:
            table.append((bits, ('separator_clause', dead)))
            counts['table_rows'] += 1
            continue
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        refuted = None
        for i in range(len(comps)):
            j, _ = maps[i]
            key = (j, bits)
            if key not in messages:
                messages[key] = dpll_model(comp_clauses[j] + units)
                counts['messages_computed'] += 1
            counts['table_rows'] += 1
            if messages[key] is None and refuted is None:
                refuted = i
        counts['peak_stored'] = max(counts['peak_stored'], len(messages))
        table.append((bits, ('component', refuted) if refuted is not None else None))
    for bits, why in table:
        if why is None:
            model = dict(zip(sep, bits))
            for i in range(len(comps)):
                j, bij = maps[i]
                inverse = {v: k for k, v in bij.items()} if bij else None
                for l in messages[(j, bits)]:
                    if abs(l) not in S:
                        model[inverse[abs(l)] if inverse else abs(l)] = l > 0
            for c in raw:
                for l in c:
                    model.setdefault(abs(l), False)
            if not all(any(model[abs(l)] == (l > 0) for l in c) for c in raw):
                return None, 'lift_check_failed', None
            return True, 'separator_sat', dict(separator=sep, components=[len(c) for c in comps], model=model)
    refutation = []
    for bits, (kind, idx) in table:
        row = dict(boundary={str(v): b for v, b in zip(sep, bits)}, kind=kind)
        if kind == 'separator_clause':
            row['clause'] = list(sep_clauses[idx])
        else:
            row['component_variables'] = comps[idx]
        refutation.append(row)
    return False, 'separator_unsat', dict(separator=sep, components=[len(c) for c in comps], refutation=refutation)


def replay_refutation(raw, info):
    """Independent replay from the original clauses: every boundary row must be refuted."""
    cnf = R.physical_normalize(raw, Counter())
    rows = info['refutation']
    if rows and rows[0]['kind'] == 'empty_clause':
        return any(len(c) == 0 for c in cnf)
    sep = [int(v) for v in rows[0]['boundary']]
    seen = set()
    for row in rows:
        value = {int(v): b for v, b in row['boundary'].items()}
        seen.add(tuple(value[v] for v in sep))
        if row['kind'] == 'separator_clause':
            c = tuple(row['clause'])
            if c not in cnf or any(abs(l) not in value for l in c) or any(value[abs(l)] == (l > 0) for l in c):
                return False
        else:
            vs = set(row['component_variables'])
            part = [c for c in cnf if {abs(l) for l in c} & vs]
            # The component must be closed: its clauses touch only itself and the separator.
            if any(not {abs(l) for l in c} <= vs | set(sep) for c in part):
                return False
            if oracle(part + [(v if b else -v,) for v, b in value.items()]):
                return False
    return len(seen) == 2 ** len(sep)


def witnesses():
    k4a = [(1, 2, 3), (-1, 2, 4), (1, -3, 4), (-2, -3, -4)]
    k4b = [(1, 5, 6), (-1, 5, 7), (1, -6, 7), (-5, -6, -7)]
    # Each side forces its own cut variable true and touches the other one: no articulation point.
    cut_sat = [(1, 3), (1, -3, 4), (1, -4), (2, 3, 4), (2, 5), (2, -5, 6), (2, -6), (1, 5, 6)]
    return {
        'codex_unit_sat': [(1,), (1, 2), (1, 3)],
        'codex_unit_unsat': [(1,), (1, 2), (1, 3), (-1,)],
        'binary_cut_sat': cut_sat,
        'binary_cut_unsat': cut_sat + [(-1, -2)],
        'two_k4_one_vertex': k4a + k4b,
        'two_k4_one_vertex_unsat': k4a + k4b + [(-1,), (2, 3, 4), (2, 3, -4), (2, -3, 4), (-2, 3, 4), (2, -3, -4),
                                                (-2, 3, -4), (-2, -3, 4)],
        'empty_clause': [(1, 2), ()],
    }


def run_witnesses():
    out = []
    for name, raw in witnesses().items():
        for shuffle in (None,) + SIGNED:
            source = raw if name == 'empty_clause' or shuffle is None else presentation(raw, shuffle)[0]
            cnf = R.physical_normalize(source, Counter())
            truth = False if any(len(c) == 0 for c in cnf) else oracle(cnf)
            counts = Counter()
            answer, reason, info = separator_route(source, counts)
            assert answer is None or answer == truth, (name, shuffle)
            replayed = None
            if answer is False:
                replayed = replay_refutation(source, info)
                assert replayed
            if answer is True:
                assert all(any(info['model'][abs(l)] == (l > 0) for l in c) for c in source)
            try:
                old = frozen_route(source, Counter())[:2]
            except AssertionError as e:
                old = ('assertion', str(e))
            except Exception as e:
                old = ('exception', type(e).__name__)
            out.append(dict(witness=name, shuffle=shuffle, truth=truth, answer=answer, reason=reason,
                            separator=(info or {}).get('separator'), replayed=replayed,
                            refutation=(info or {}).get('refutation'),
                            model={k: v for k, v in sorted((info or {}).get('model', {}).items())} if answer else None,
                            separator_clauses=counts['separator_clauses'], table_rows=counts['table_rows'],
                            frozen=list(old)))
            if name == 'empty_clause':
                break
    return out


def panel_inputs():
    inputs = []
    for n in (32, 64, 100):
        for sep in (1, 2):
            for repeat in (False, True):
                for seed in range(4):
                    base = control(seed, n, sep, repeat)
                    for shuffle in (None, 612383):
                        inputs.append(('b2_development', presentation(base, shuffle)[0]))
    k = 0
    for seed in range(200, 204):
        for n in (48, 80):
            for sep in (1, 2):
                for repeat in (False, True):
                    base = control(seed, n, sep, repeat)
                    inputs.append(('b4_positive', presentation(base, 5_000_000 + k)[0]))
                    inputs.append(('b4_perturbed', presentation(perturb(base, n, sep, seed), 5_000_000 + k)[0]))
                    k += 1
    for seed in range(300, 306):
        for n in (48, 80):
            for ratio in (4.0, 4.6):
                inputs.append(('b4_random', random_cnf(n, ratio, seed)))
    return inputs


def run_panel():
    stats = Counter()
    for cls, source in panel_inputs():
        cnf = R.physical_normalize(source, Counter())
        truth = oracle(cnf)
        t0 = time.process_time()
        old = frozen_route(source, Counter())
        t_old = time.process_time() - t0
        counts = Counter()
        t0 = time.process_time()
        new = separator_route(source, counts)
        t_new = time.process_time() - t0
        assert new[0] is None or new[0] == truth
        if new[0] is False:
            assert replay_refutation(source, new[2])
        stats[f'{cls}|inputs'] += 1
        stats[f'{cls}|decided'] += new[0] is not None
        stats[f'{cls}|same_verdict_as_frozen'] += old[0] == new[0]
        stats[f'{cls}|separator_clauses'] += counts['separator_clauses']
        stats['old_seconds'] += t_old
        stats['new_seconds'] += t_new
        stats['max_new_seconds'] = max(stats['max_new_seconds'], t_new)
        stats['table_rows'] += counts['table_rows']
        stats['separator_clause_literals'] += counts['separator_clause_literals']
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in sorted(stats.items())}


def main():
    for path, h in FROZEN.items():
        assert sha256(Path(path).read_bytes()).hexdigest() == h, f'{path} changed; frozen B4 rule not preserved'
    wit = run_witnesses()
    for w in wit:
        print(json.dumps({k: w[k] for k in ('witness', 'shuffle', 'truth', 'answer', 'reason', 'separator',
                                            'replayed', 'separator_clauses', 'frozen')}), flush=True)
    panel = run_panel()
    print(json.dumps(dict(panel=panel)), flush=True)
    print(json.dumps(dict(witnesses=wit, panel=panel), indent=1, default=str))


if __name__ == '__main__':
    main()
