"""Reproduce the overlap-tree comparison, scalable constructions and obstruction."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from experiments.claude_clause_overlap import baseline
from experiments.claude_overlap_frontier import REPORT, dpll
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_affine_overlap import analyze as overlap
from experiments.cnf_affine_overlap_tree import analyze, clause_weight_model
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.cnf_residual_dag import holds, normalize
from experiments.compare_cnf_polarity_horn import OPTIONS
from experiments.measure_cnf_affine_overlap import scramble, truth
from experiments.verify_partial_plan_models import checked_model, overlap_model, selected_model, transport

PREVIOUS = Path('experiments/results/cnf-overlap-frontier/partial-plan-models.json')


def intervals(m, sat, depth=0):
    """Path of overlapping violation events, plus disjoint cells in the complement."""
    a = list(range(1, m+1))
    b = list(range(m+1, 2*m+1))
    raw = [[-v for v in a[:i]] + b[i:] for i in range(m+1)]
    for j in range(m):
        for k in range(j, m):
            if sat and j == k == m//2:
                continue
            raw.append([-v for v in a[:j]] + [a[j], -b[k]] + b[k+1:])
    last = 2*m
    for v in a+b:
        for _ in range(depth):
            raw.extend(parity((v, last+1, last+2), 0))
            last += 2
            v = last
    return raw


def missed_region(seed, r):
    """The disabled-seed slice forces pair adjacencies on r distinct events."""
    g = 1
    seed = [[l+1 if l > 0 else l-1 for l in c] for c in seed]
    s = max(abs(l) for c in seed for l in c)
    seed.append([s+1, s+2, s+3])
    pairs = [(s+4+2*i, s+5+2*i) for i in range(r)]
    raw = [[g, *c] for c in seed] + [[g, v] for pair in pairs for v in pair]
    raw.extend([[-g, a, b] for a, b in pairs])
    for values in product(((0, 1), (1, 0), (1, 1)), repeat=r):
        raw.append([-g] + [-v if bit else v for pair, bits in zip(pairs, values)
                           for v, bit in zip(pair, bits)])
    return raw, seed, g, pairs


def check_guarded_equivalence(raw, seed, g, pairs):
    import z3
    variables = {abs(l): z3.Bool(f'v{abs(l)}') for row in raw for l in row}

    def formula(rows):
        return z3.And([z3.Or([variables[l] if l > 0 else z3.Not(variables[-l]) for l in c]) for c in rows])

    expected = z3.And(formula(seed), z3.Not(variables[g]), *[variables[v] for pair in pairs for v in pair])
    solver = z3.Solver()
    solver.add(formula(raw) != expected)
    assert solver.check() == z3.unsat


def family_trials():
    rows = []
    for m, depth in ((3, 0), (5, 0), (12, 0), (20, 0), (5, 1), (5, 5)):
        for sat in (False, True):
            source = intervals(m, sat, depth)
            assert not baseline(source)[0]
            expected = (1 << (m-1 + 2*m*depth)) if sat else 0
            for rename in (None, 42):
                raw = source if rename is None else scramble(source, rename)
                counts = Counter()
                result = analyze(raw, counts)
                assert result['exact'] and result['lower'] == expected and result['sat'] == sat
                assert overlap(raw, witness=False)['models'] is None
                if m <= 5 and not depth:
                    assert truth(raw) == expected
                rows.append(dict(m=m, depth=depth, sat=sat, rename=rename, models=expected,
                                 edges=len(result['tree']), work=counts, witness_work=result.get('tree_route_work')))
    return rows


def obstructions():
    records = []
    for seed in ([[1, 2, 3]], parity((1, 2, 3), 0) + parity((1, 2, 3), 1)):
        raw, padded, g, pairs = missed_region(seed, 5)
        check_guarded_equivalence(raw, padded, g, pairs)
        for rename in (None, 917):
            source = raw if rename is None else scramble(raw, rename)
            result = analyze(source, compare_routes=True)
            assert not result['exact'] and result['lower'] < 0 and result['sat'] is None
            assert overlap(source, witness=False)['models'] is None
            if rename is None:
                assert not baseline(source)[0]
                assert result['model'] is None and result['singleton_model'] is None
                assert clause_weight_model(source, Counter()) is None
            records.append(dict(raw_models=truth(padded), rename=rename, clauses=len(raw),
                                tree_lower=result['tree_lower'], corrected_lower=result['lower'],
                                tree_witness=result['model'] is not None,
                                singleton_witness=result['singleton_model'] is not None,
                                obstruction=result['obstruction']))
    return records


def positives(model):
    return None if model is None else sorted(v for v, value in model.items() if value)


def increment(totals, counts):
    for k, value in counts.items():
        if k == 'max_basis_rank':
            totals[k] = max(totals[k], value)
        else:
            totals[k] += value


def archive():
    data = REPORT.read_bytes()
    report = json.loads(data)
    previous = json.loads(PREVIOUS.read_bytes())
    digest = sha256(data).hexdigest()
    assert previous['report_sha256'] == digest
    open_cases = {int(k): sat for k, sat in previous['cap_three_unknown_archived_answers'].items()}
    sources = [(r['case'], report['cases'][r['case']]['source']) for r in report['records']
               if r['mode'] == 'polarity' and not r['discovery']['summary']['closed']]
    leaves = [(r['key_sha256'], r['cnf']) for r in report['frontiers']['polarity']]
    assert (len(sources), len(leaves), len(open_cases)) == (87, 106, 30)
    output = dict(report_sha256=digest, previous_sha256=sha256(PREVIOUS.read_bytes()).hexdigest())
    leaf_models = {arm: {} for arm in ('tree', 'singleton', 'indexed')}
    direct = {arm: {} for arm in leaf_models}
    for name, cases in [('sources', sources), ('leaves', leaves)]:
        stats = {arm: Counter() for arm in ('ordinary_tree', 'affine_tree', 'tree_route', 'singleton_route', 'indexed_route')}
        records = []
        for key, raw in cases:
            work = Counter()
            ordinary = analyze(raw, work, use_affine=False, witness=False)
            increment(stats['ordinary_tree'], work)
            work = Counter()
            result = analyze(raw, work, compare_routes=True)
            increment(stats['affine_tree'], work)
            indexed = clause_weight_model(raw, stats['indexed_route'])
            if not work['affine_extracted_equations']:
                assert indexed == result['singleton_model']
            result['indexed_model'] = indexed
            record = dict(key=key)
            for mode, value in [('ordinary', ordinary), ('affine', result)]:
                record[mode] = {k: value[k] for k in ('exact', 'tree_lower', 'lower', 'sat')}
                if value['sat'] is not None:
                    assert value['sat'] == dpll(raw)
                    if len({abs(l) for c in raw for l in c}) <= 14:
                        ground_truth = truth(raw)
                        assert value['lower'] <= ground_truth
                        assert not value['exact'] or value['lower'] == ground_truth
                if 'obstruction' in value:
                    record[mode].update(value['obstruction'])
                    record[mode]['tree_sha256'] = sha256(json.dumps(value['tree']).encode()).hexdigest()
            for arm, field in [('tree', 'model'), ('singleton', 'singleton_model'), ('indexed', 'indexed_model')]:
                model = result.get(field)
                increment(stats[arm + '_route'], result.get(arm + '_route_work', {}))
                record[arm + '_model'] = positives(model)
                if name == 'leaves':
                    leaf_models[arm][tuple(map(tuple, raw))] = model
                elif model is not None:
                    direct[arm][key] = model
            records.append(record)
        output[name] = dict(work=stats, records=records)
    # Use the same previously checked order-three portfolio on both arms, then
    # add each candidate terminal, lifting leaf models through the original plan.
    h = PolarityHornInventory(':memory:', **OPTIONS)
    memos = {arm: {} for arm in direct}
    routed = {arm: {} for arm in direct}
    discovery = Counter()
    evaluation = {arm: Counter() for arm in routed}
    lifting = {arm: Counter() for arm in routed}
    expected_roots = {r['case']: r['discovery']['root_hash'] for r in report['records'] if r['mode']=='polarity'}
    try:
        for case, raw in sources:
            if case not in open_cases:
                continue
            inspection = h.inspect(raw)
            increment(discovery, inspection['metrics'])
            edge = inspection['root']
            assert sha256(edge['key'].encode()).hexdigest() == expected_roots[case]
            for arm in routed:
                model = direct[arm].get(case)
                if model is None:
                    before = h.counts.copy()
                    def terminal(cnf, counts):
                        saved = leaf_models[arm][tuple(map(tuple, cnf))]
                        return saved if saved is not None else overlap_model(cnf, 3, counts)
                    candidate = selected_model(h, edge['key'], terminal, memos[arm], evaluation[arm])
                    increment(lifting[arm], h.counts - before)
                    if candidate is not None:
                        model = checked_model(raw, transport(edge, candidate), evaluation[arm])
                if model is not None:
                    assert open_cases[case] and holds(raw, model)
                    routed[arm][case] = positives(model)
    finally:
        h.close()
    output.update(direct_gains={arm: sorted(open_cases.keys() & rows.keys()) for arm, rows in direct.items()},
                  gains_including_selected_leaves=routed, plan_discovery=discovery,
                  evaluation_work=evaluation, plan_access_and_lifting=lifting)
    return output


def renamed_sources():
    cases = json.loads(REPORT.read_bytes())['cases']
    rows = []
    for case in (1154, 1481):
        for seed in (None, 42, 917, 2103):
            source = cases[case]['source'] if seed is None else scramble(cases[case]['source'], seed)
            h = PolarityHornInventory(':memory:', **OPTIONS)
            try:
                root = h.inspect(source)['root']
                row = dict(case=case, seed=seed)
                for use_weights in (False, True):
                    work = Counter()
                    def terminal(cnf, counts):
                        if use_weights:
                            model = clause_weight_model(cnf, counts)
                            if model is not None:
                                return model
                        return overlap_model(cnf, 3, counts)
                    direct = clause_weight_model(source, work) if use_weights else None
                    model = direct
                    if model is None:
                        candidate = selected_model(h, root['key'], terminal, {}, work)
                        if candidate is not None:
                            model = checked_model(source, transport(root, candidate), work)
                    row['indexed' if use_weights else 'baseline'] = positives(model)
                    if model is not None:
                        assert holds(source, model)
                rows.append(row)
            finally:
                h.close()
    return rows


if __name__ == '__main__':
    print(json.dumps(dict(families=family_trials(), guarded_controls=obstructions(),
                          archive=archive(), renamed_sources=renamed_sources()), sort_keys=True, indent=1))
