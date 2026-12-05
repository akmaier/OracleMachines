"""Witness families for bounded hints, certified binary folding, and their remainder."""
from collections import Counter
from itertools import combinations
import json

from experiments.claude_clause_overlap import baseline as root_family
from experiments.cnf_affine_overlap_tree import analyze, clause_weight_model
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_hinted_weights import component_model, first_model, quotient_model
from experiments.cnf_residual_dag import components, restrict
from experiments.measure_cnf_affine_overlap import scramble
from experiments.measure_cnf_affine_overlap_tree import missed_region


def agreement(n):
    variables = range(1, n+1)
    triples = [(-a, -b, k) for k in variables for a, b in combinations(variables, 2)
               if k not in (a, b)]
    return triples + [tuple(v for v in variables if v != k) for k in variables]


def formula(raw, x):
    import z3
    return z3.And([z3.Or([x[abs(l)] if l > 0 else z3.Not(x[-l]) for l in c]) for c in raw])


def unique_model(raw):
    import z3
    x = {abs(l): z3.Bool(f'x{abs(l)}') for c in raw for l in c}
    solver = z3.Solver()
    solver.add(formula(raw, x))
    assert solver.check() == z3.sat
    witness = solver.model()
    values = {v: z3.is_true(witness.eval(t, model_completion=True)) for v, t in x.items()}
    solver.add(z3.Or([t != values[v] for v, t in x.items()]))
    assert solver.check() == z3.unsat
    return values


def agreement_trials():
    rows = []
    for n in (6, 7, 12, 24):
        for seed in (None, 42, 917):
            raw = agreement(n)
            if seed is not None:
                raw = scramble(raw, seed)
            solution = unique_model(raw)
            work = Counter()
            assert clause_weight_model(raw, Counter()) is None
            assert quotient_model(raw, Counter()) is None
            assert first_model(raw, 'quotient', work) == solution
            trials = 0
            for h in range(n-3):
                choices = combinations(sorted(solution), h) if n <= 7 else [sorted(solution)[:h]]
                for subset in choices:
                    pinned = {v: solution[v] for v in subset}
                    answer = clause_weight_model(restrict(raw, pinned), Counter())
                    assert (answer is not None) == (h == n-4)
                    if answer is not None:
                        assert (answer | pinned) == solution
                    trials += 1
            rows.append(dict(size=n, seed=seed, checked_subsets=trials, threshold=n-4,
                             witness_paths=work['alternative_paths'], merges=work['multi_variables_merged'],
                             checked_edges=work['multi_checked_edges']))
    return rows


def append_block(source, n, offset):
    # Three complemented coordinates exclude both constant assignments in a six-bit block.
    for clause in agreement(n):
        source.append(tuple((offset+abs(l)) * (-1 if (l < 0) != (abs(l) <= 3) else 1)
                            for l in clause))


def component_trials():
    rows = []
    for blocks in (1, 2, 4, 8):
        source = []
        for i in range(blocks):
            append_block(source, 6, 6*i)
        for seed in (None, 42):
            raw = source if seed is None else scramble(source, seed)
            work = Counter()
            assert (first_model(raw, 'quotient', Counter()) is not None) == (blocks == 1)
            assert component_model(raw, work) == unique_model(raw)
            rows.append(dict(blocks=blocks, seed=seed, work=work))
    return rows


def joined(seed, depth, cap):
    raw, padded, guard, _ = missed_region(seed, depth + max(3, cap+1))
    last = max(abs(l) for c in raw for l in c)
    bridge = [guard]
    for _ in range(depth+3):
        append_block(raw, 6, last)
        bridge.append(-(last+1))
        last += 6
    for _ in range(depth + max(6, cap+1)):
        raw.append((last+1, last+2))
        bridge.append(last+1)
        last += 2
    raw.append(bridge)
    return raw, padded


def remainder_trials():
    import z3
    rows = []
    for seed in ([[1, 2, 3]], parity((1, 2, 3), 0) + parity((1, 2, 3), 1)):
        raw, padded = joined(seed, 1, 2)
        assert len(components(raw, Counter())) == 1
        assert component_model(raw, Counter()) is None
        names = sorted({abs(l) for c in raw for l in c})
        x = {v: z3.Bool(f'x{v}') for v in names}
        gate = z3.Solver()
        gate.add(formula(raw, x))
        seed_check = z3.Solver()
        seed_check.add(formula(padded, x))
        sat = seed_check.check() == z3.sat
        assert (gate.check() == z3.sat) == sat
        work = Counter()
        pivot_exact = Counter()
        for v in names:
            for bit in (False, True):
                child = restrict(raw, {v: bit})
                assert not root_family(child)[0]
                assert quotient_model(child, Counter()) is None
                assert clause_weight_model(child, Counter()) is None
                tree = analyze(child, work, witness=False)
                gate.push()
                gate.add(x[v] == bit)
                feasible = gate.check() == z3.sat
                gate.pop()
                if feasible:
                    assert tree['lower'] < 0 and not tree['exact']
                assert tree['sat'] is not True
                pivot_exact[v] += int(tree['exact'])
        assert all(total < 2 for total in pivot_exact.values())
        rows.append(dict(sat=sat, variables=len(names), clauses=len(raw), branches=2*len(names),
                         exact_branches=sum(pivot_exact.values()), tree_pairs=work['pair_weights']))
    return rows


if __name__ == '__main__':
    print(json.dumps(dict(agreement=agreement_trials(), components=component_trials(),
                          remainder=remainder_trials()), sort_keys=True, indent=1))
