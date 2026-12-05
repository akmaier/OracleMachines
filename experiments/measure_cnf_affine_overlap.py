"""Reproduce the affine-overlap family, archive comparison and rejection controls."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from math import comb
import random

from experiments.claude_clause_overlap import baseline
from experiments.claude_overlap_frontier import REPORT, dpll
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_affine_overlap import analyze, pin
from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_overlap_elimination_remainder import protected_cnf
from experiments.cnf_residual_dag import holds, normalize


def guarded_paths(t, veto):
    """Three guarded first-zero partitions. Each occurrence gets a complemented alias."""
    raw = parity((1, 2, 3), 1)
    if veto:
        raw.append([-1, -2, -3])
    v = 3
    for guard in (1, 2, 3):
        data = list(range(v + 1, v + t + 1))
        v += t
        # The last event is all ones.
        for i in range(t + 1):
            v += 1
            raw.extend(parity((guard, v), 1))
            clause = [-v] + [-z for z in data[:i]]
            if i < t:
                clause.append(data[i])
            raw.append(clause)
    return raw


def triple_blocks(m, omit=False):
    """Give each three events one private parity row forbidding their intersection."""
    events = [[] for _ in range(m)]
    raw = []
    for j, triple in enumerate(combinations(range(m), 3)):
        variables = [3*j + i + 1 for i in range(3)]
        if j or not omit:
            raw.extend(parity(variables, 1))
        for event, v in zip(triple, variables):
            events[event].append(v)
    # One physical sign flip makes both constant assignments fail on full instances.
    return [[-lit if abs(lit) == 1 else lit for lit in c] for c in raw + events]


def clique_trials():
    records = []
    for m in (4, 6, 10):
        d, h = 2 * comb(m, 3), comb(m - 1, 2)
        expected = (1 << d) - m * (1 << (d - h)) + comb(m, 2) * (1 << (d - 2*h))
        raw = triple_blocks(m)
        assert not baseline(raw)[0]
        for seed in (None, 418):
            source = raw if seed is None else scramble(raw, seed)
            work = Counter()
            result = analyze(source, work)
            assert (result['models'], result['leftovers'], result['free']) == (expected, m, d)
            # Every pair extends, so the root traversal actually probes all triples.
            assert work['triple_queries'] == comb(m, 3)
            if m == 4:
                assert truth(source) == expected
            opened = triple_blocks(m, omit=True)
            if seed is not None:
                opened = scramble(opened, seed)
            assert analyze(opened)['models'] is None
            records.append(dict(events=m, rename_seed=seed, free=d, models=expected, work=work))
    return records


def signed_presentation(raw, seed):
    """Return a shuffled CNF and its signed map from the original variable labels."""
    rng = random.Random(seed)
    names = sorted({abs(lit) for c in raw for lit in c})
    labels = rng.sample(range(11, 19 * len(names) + 11), len(names))
    mapping = {v: label * rng.choice((-1, 1)) for v, label in zip(names, labels)}
    result = []
    for c in raw:
        row = [mapping[abs(lit)] * (1 if lit > 0 else -1) for lit in c]
        rng.shuffle(row)
        result.append(row)
    rng.shuffle(result)
    return result, mapping


def scramble(raw, seed):
    return signed_presentation(raw, seed)[0]


def truth(raw):
    """Independent literal evaluator on raw labels; used only on small inputs."""
    names = sorted({abs(lit) for c in raw for lit in c})
    return sum(holds(raw, dict(zip(names, bits))) for bits in product((False, True), repeat=len(names)))


def exhaustive():
    # All CNFs over the nine possible clauses on two variables (including empty).
    clauses = [tuple(v * sign for v, sign in enumerate(signs, 1) if sign)
               for signs in product((-1, 0, 1), repeat=2)]
    # Every subset of the eight ternaries plus three binary leftovers: exercise
    # inconsistent extracted rows, either rhs, and the feasible-triple boundary.
    pool = parity((1, 2, 3), 0) + parity((1, 2, 3), 1) + [[1, 4], [2, 4], [3, 4]]
    totals = Counter()
    for family in (clauses, pool):
        for mask in range(1 << len(family)):
            raw = [c for i, c in enumerate(family) if mask & (1 << i)] + [(73, -73)]
            cnf, names = normalize(raw)
            affine = extract_affine(cnf, Counter())
            good = check_affine(cnf, affine, Counter())
            result = analyze(raw)
            worst = 0
            for bits in product((False, True), repeat=len(names)):
                a = dict(enumerate(bits, 1))
                if all(sum(a[v] for v in eq['variables']) % 2 == eq['rhs'] for eq in affine['equations']):
                    worst = max(worst, sum(not holds([cnf[i]], a) for i in affine['leftovers']))
            assert (result['models'] is not None) == (good['inconsistent'] or worst <= 2)
            if result['models'] is not None:
                assert result['models'] == truth(raw)
                totals['accepted'] += 1
            else:
                totals['declined'] += 1
    return totals


def archive():
    data = REPORT.read_bytes()
    report = json.loads(data)
    sources = [(r['case'], report['cases'][r['case']]['source'], r['answer']) for r in report['records']
               if r['mode'] == 'polarity' and not r['discovery']['summary']['closed']]
    leaves = [(r['key_sha256'], r['cnf'], None) for r in report['frontiers']['polarity']]
    result = {'report_sha256': sha256(data).hexdigest()}
    for label, inputs in [('sources', sources), ('leaves', leaves)]:
        arms = {}
        for mode in (False, True):
            work, accepted = Counter(), []
            for key, raw, expected in inputs:
                counts = Counter()
                row = analyze(raw, counts, use_affine=mode)
                # All work counters are additive except the rank high-water mark.
                peak = counts.pop('max_basis_rank')
                work.update(counts)
                work['max_basis_rank'] = max(work['max_basis_rank'], peak)
                if row['models'] is not None:
                    assert bool(row['models']) == dpll(raw)
                    assert expected is None or bool(row['models']) == expected
                    assert row['models'] == truth(raw)
                    accepted.append(dict(key=key, models=row['models'], free=row['free']))
                if key == 1086 and mode:
                    cnf, names = normalize(raw)
                    result['case_1086'] = dict(equations=row['equations'], leftovers=row['leftovers'],
                                               free=row['free'], triple=[cnf[i] for i in row['triple']],
                                               normalized_true=[i for i,v in enumerate(names, 1)
                                                                if row['counterexample'][v]])
            arms['conditioned' if mode else 'ordinary'] = dict(accepted=accepted, work=work)
        assert len(arms['ordinary']['accepted']) == len(arms['conditioned']['accepted']) == 1
        expected_key = 742 if label == 'sources' else 'c577ac8b53b3f6235727d367da3600af64b57693f4aae3cd45d4ed5ed4e29292'
        assert all(arm['accepted'][0]['key'] == expected_key for arm in arms.values())
        result[label] = dict(tested=len(inputs), **arms)
    assert len(sources) == 87 and len(leaves) == 106
    return result


def family_trials():
    trials = []
    for t in (1, 3, 7, 16):
        for veto in (False, True):
            raw = guarded_paths(t, veto)
            assert not baseline(raw)[0]
            expected = 0 if veto else 1 << (3 * t)
            for seed in (None, 418, 3031):
                source = raw if seed is None else scramble(raw, seed)
                counts, direct_counts = Counter(), Counter()
                direct = analyze(source, direct_counts, use_affine=False)
                result = analyze(source, counts)
                assert direct['models'] is None and result['models'] == expected
                assert result['free'] == 3 * t + 2
                if t == 1:
                    assert truth(source) == expected
                trials.append(dict(t=t, veto=veto, rename_seed=seed, variables=6*t+6,
                                   clauses=len(source), models=expected, free=result['free'],
                                   leftovers=result['leftovers'], work=counts, direct_work=direct_counts))
    return trials


def reduction_controls():
    cases = []
    seeds = [([[1, 2, 3], [4, 5, 6], [7, 8, 9]], True),
             (parity((1, 2, 3), 0) + parity((1, 2, 3), 1), False)]
    for seed, answer in seeds:
        raw, _ = protected_cnf(seed, 2, 0)
        result = analyze(raw)
        assert result['models'] is None
        cnf, names = normalize(raw)
        affine = extract_affine(cnf, Counter())
        # In this construction the first physical variables are the occurrence copies.
        # The SAT decision above saw no occurrence-copy map.
        copies = 3 * len(seed)
        original = [i for i in affine['leftovers'] if all(names[abs(l)-1] <= copies for l in cnf[i])
                    and len({(names[abs(l)-1] - 1) // 3 for l in cnf[i]}) == 1]
        assert len(original) == len(seed)
        basis = {r['mask'] & -r['mask']: (r['mask'], r['rhs']) for r in affine['reductions'] if r['mask']}
        assert pin(basis, [l for i in original for l in cnf[i]], Counter()) is not None
        assert dpll(seed) == answer
        cases.append(dict(seed_answer=answer, compatible_leftovers=len(original), clauses=len(raw)))
    return cases


if __name__ == '__main__':
    print(json.dumps(dict(exhaustive=exhaustive(), archive=archive(), families=family_trials(), cliques=clique_trials(),
                          reduction_controls=reduction_controls()), indent=2, sort_keys=True))
