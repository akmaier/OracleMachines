"""Reproduce the fixed-cap remainder construction and the archived routing audit."""
import argparse
from collections import Counter
import hashlib
from itertools import combinations, product
import json
import random

from experiments.claude_clause_overlap import baseline, overlap_rule
from experiments.claude_overlap_frontier import REPORT
from experiments.cnf_affine_clause import check_space, make_space
from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_clause_bound_elimination import check_clause_elimination, discover_clause_elimination
from experiments.cnf_fresh_seed_panel import parity_prism
from experiments.cnf_overlap_elimination_remainder import (
    all_first_pivot_growth, decide_by_recovery, protected_cnf, recover_core, signed,
)
from experiments.cnf_residual_dag import holds, normalize


def canonical(clauses):
    return {frozenset(c) for c in clauses}


def source_sat(source):
    names = sorted({abs(lit) for c in source for lit in c})
    return any(holds(source, dict(zip(names, bits))) for bits in product((False, True), repeat=len(names)))


def z3_check(raw, expected, *, seed=None, representatives=None, exact_total=None):
    import z3
    solver = z3.Solver()
    variables = {abs(lit): z3.Bool(f'x{abs(lit)}') for c in raw for lit in c}
    for c in raw:
        solver.add(z3.Or([variables[abs(lit)] if lit > 0 else z3.Not(variables[-lit]) for lit in c]))
    assert solver.check() == (z3.sat if expected else z3.unsat)
    if expected:
        model = solver.model()
        assert holds(raw, {v: z3.is_true(model.eval(x, model_completion=True)) for v, x in variables.items()})
    if seed is not None:
        seed_names = sorted(representatives)
        for bits in product((False, True), repeat=len(seed_names)):
            assignment = dict(zip(seed_names, bits))
            pins = []
            for v, value in assignment.items():
                literal = representatives[v]
                pins.append(variables[abs(literal)] == (value if literal > 0 else not value))
            assert solver.check(*pins) == (z3.sat if holds(seed, assignment) else z3.unsat)
    if exact_total is not None:
        found = 0
        while (result := solver.check()) == z3.sat:
            found += 1
            assert found <= exact_total
            model = solver.model()
            solver.add(z3.Or([x != model.eval(x, model_completion=True) for x in variables.values()]))
        assert result == z3.unsat and found == exact_total


def projection_controls():
    # Test the indexed pivot accounting against a literal all-pairs subsumption pass.
    rng = random.Random(57031)
    for _ in range(60):
        clauses = [tuple(sign * v for sign, v in zip(signs, support))
                   for support in combinations(range(1, 6), 3) for signs in product((-1, 1), repeat=3)]
        cnf, _ = normalize(rng.sample(clauses, rng.randrange(3, 35)))
        original = canonical(cnf)
        for v, growth in enumerate(all_first_pivot_growth(cnf), 1):
            target = {c for c in original if v not in c and -v not in c}
            for a in original:
                if v not in a:
                    continue
                for b in original:
                    if -v in b:
                        r = (a - {v}) | (b - {-v})
                        if all(-lit not in r for lit in r):
                            target.add(r)
            assert growth == sum(not any(c < other for c in target) for other in target) - len(original)
    # Include constants, contradictions, tautology-only variables, and a nontrivial projected row.
    clauses = [tuple(i * sign for i, sign in enumerate(signs, 1) if sign)
               for signs in product((-1, 0, 1), repeat=2)]
    for mask in range(1 << len(clauses)):
        source = [c for i, c in enumerate(clauses) if mask & (1 << i)] + [(53, -53)]
        recovery = recover_core(source, Counter())
        if recovery is not None:
            core, lift = recovery
            assert source_sat(source) == source_sat(core)
            survivors = sorted({abs(lit) for c in core for lit in c})
            for bits in product((False, True), repeat=len(survivors)):
                model = dict(zip(survivors, bits))
                if holds(core, model):
                    assert holds(source, lift(model))
    assert recover_core([(-1, 2), (1, -2), (1, 3, 4), (-2, 3, 5)], Counter()) is None

    # Check existential projection on every assignment of the surviving *raw* labels.
    pool = [tuple(v * sign for v, sign in zip((7, 23, 41, 58), signs) if sign)
            for signs in product((-1, 0, 1), repeat=4) if any(signs)]
    for _ in range(256):
        source = rng.sample(pool, rng.randrange(1, 16))
        recovered = recover_core(source, Counter())
        if recovered is None:
            continue
        core, lift = recovered
        keep = sorted({abs(lit) for c in core for lit in c})
        projected = set()
        for bits in product((False, True), repeat=4):
            assignment = dict(zip((7, 23, 41, 58), bits))
            if holds(source, assignment):
                projected.add(tuple(assignment[v] for v in keep))
        for bits in product((False, True), repeat=len(keep)):
            model = dict(zip(keep, bits))
            assert holds(core, model) == (bits in projected)
            if bits in projected:
                lifted = lift(model)
                assert tuple(lifted[v] for v in keep) == bits and holds(source, lifted)


def family_trial(label, source, k, budget, seed, flip, use_z3):
    raw, origin = protected_cnf(source, k, budget)
    rng = random.Random(seed)
    old = sorted({abs(lit) for c in raw for lit in c})
    fresh = [701 + 17*v for v in old]
    rng.shuffle(fresh)
    rename = {v: x * (rng.choice((-1, 1)) if flip else 1) for v, x in zip(old, fresh)}
    shuffled = [[signed(lit, rename) for lit in c] for c in raw]
    for clause in shuffled:
        rng.shuffle(clause)
    rng.shuffle(shuffled)

    # Transport the all-false assignment through the signed permutation.
    witness = {abs(x): x < 0 for x in rename.values()}
    violated = sum(not holds([clause], witness) for clause in shuffled)
    assert violated > k
    if not flip:
        assert not baseline(shuffled)[0]
    deltas = all_first_pivot_growth(shuffled)
    assert min(deltas) > budget
    work = Counter()
    core, lift = recover_core(shuffled, work)
    back = {abs(rename[v]): x if rename[v] > 0 else -x for v, x in origin.items()}
    survivors = {abs(lit) for c in core for lit in c}
    assert len({abs(back[v]) for v in survivors}) == len(survivors)
    assert canonical([[signed(lit, back) for lit in c] for c in core]) == canonical(source)
    expected = source_sat(source)
    reduced, labels = normalize(core, work)
    equations = extract_affine(reduced, work)
    status = check_affine(reduced, equations, work)
    if status['pure']:
        assert expected == (not status['inconsistent'])
        if expected:
            space = make_space(len(labels), equations, work)
            check_space(len(labels), equations, space, work)
            model = {v: bool(space['particular'] & (1 << i)) for i, v in enumerate(labels)}
            assert holds(shuffled, lift(model))
    elif expected:  # Independent small-core witness check, outside the affine solver.
        for bits in product((False, True), repeat=len(labels)):
            model = dict(zip(labels, bits))
            if holds(core, model):
                assert holds(shuffled, lift(model))
                break
        else:
            raise AssertionError('missing recovered-core witness')
    if use_z3:
        if label in ('single', 'mixed'):
            representatives = {v: rename[copy] for copy, v in origin.items()}
            z3_check(shuffled, expected, seed=source, representatives=representatives,
                     exact_total=56 if label == 'single' else None)
        else:
            z3_check(shuffled, expected)
    return dict(seed=label, k=k, allowed_growth=budget, signed_shuffle=flip, sat=expected,
                variables=len(old), clauses=len(raw), falsified=violated,
                min_growth=min(deltas), max_growth=max(deltas), recovered_clauses=len(core),
                pure_affine_core=status['pure'], raw_model_check_literals=work['raw_model_check_literals'],
                affine_equations=work['affine_extracted_equations'],
                checked_row_xors=work['affine_verification_xors'] + work['projection_verification_xors'],
                merged_variables=work['equiv_variables_merged'])


def terminal(cnf, counts):
    if not cnf or () in cnf:
        return not cnf
    # A single assignment exhibiting three violations certifies decline.
    for sign in (-1, 1):
        falsified = 0
        for c in cnf:
            counts['prefilter_clause_checks'] += 1
            if all(lit * sign > 0 for lit in c):
                falsified += 1
                if falsified == 3:
                    counts['prefilter_declines'] += 1
                    return None
    covered, count, _ = overlap_rule(cnf, len({abs(lit) for c in cnf for lit in c}), counts)
    return bool(count) if covered else None


def archive_trial():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    totals, work, direct_work = Counter(), Counter(), Counter()
    decode_counts, decode_cases, boundary_cases = Counter(), [], []
    decisions, direct = [], []
    for row in report['records']:
        if row['mode'] != 'polarity' or row['discovery']['summary']['closed']:
            continue
        original, _ = normalize(report['cases'][row['case']]['source'], direct_work)
        initial = terminal(original, direct_work)
        if initial is not None:
            assert initial == row['answer']
            direct.append(row['case'])
        # A separate arm uses only the raw formula and the same overlap terminal.
        recovery = recover_core(report['cases'][row['case']]['source'], decode_counts)
        if recovery is None:
            boundary_cases.append(row['case'])
        else:
            core, _ = normalize(recovery[0], decode_counts)
            totals['rewritten_by_recovery'] += core != original
            decoded = terminal(core, decode_counts)
            if decoded is not None:
                assert decoded == row['answer']
                decode_cases.append(row['case'])
        cnf, _ = normalize(report['cases'][row['case']]['source'], work)
        steps = 0
        while True:
            result = terminal(cnf, work)
            if result is not None:
                assert result == row['answer']
                decisions.append(dict(case=row['case'], steps=steps, answer=result))
                break
            choice = discover_clause_elimination(cnf, work, pair_limit=64, candidate_limit=64)
            if choice['variable'] is None:
                break
            cnf = check_clause_elimination(cnf, choice, work, pair_limit=64)
            steps += 1
        totals['sources'] += 1
        totals['steps'] += steps
        totals['sources_with_steps'] += bool(steps)
        totals['max_steps'] = max(totals['max_steps'], steps)
    assert totals['sources'] == 87 and direct == [742]
    assert decisions == [dict(case=742, steps=0, answer=True)]
    return dict(**totals, report_sha256=hashlib.sha256(raw).hexdigest(),
                recognized=decisions, direct_cases=direct,
                direct_counters=dict(sorted(direct_work.items())), counters=dict(sorted(work.items())),
                decode_then_overlap=dict(recognized=decode_cases, boundary_declines=boundary_cases,
                                         counters=dict(sorted(decode_counts.items()))))


def nested_trial():
    inner, _ = protected_cnf([(1, 2, 3)], 2, 0)
    outer, _ = protected_cnf(inner, 2, 0)
    sizes = []

    def small_terminal(cnf):
        sizes.append(len(cnf))
        names = sorted({abs(lit) for c in cnf for lit in c})
        if len(names) > 3:
            return None
        for bits in product((False, True), repeat=len(names)):
            model = dict(zip(names, bits))
            if holds(cnf, model):
                return True, model
        return False, None

    counts = Counter()
    answer, model = decide_by_recovery(outer, small_terminal, counts)
    assert answer and holds(outer, model)
    assert sizes == [len(outer), len(inner), 1] and counts['recovery_layers'] == 2
    return dict(clauses_at_terminal=sizes, raw_variables=len(model),
                checked_lift_literals=counts['raw_model_check_literals'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-z3', action='store_true', help='also solve every padded CNF with Z3')
    args = parser.parse_args()
    projection_controls()
    cube = list(product(*[(v, -v) for v in (1, 2, 3)]))
    samples = [('single', cube[:1], 5, 0), ('all_but_one', cube[:-1], 5, 0),
               ('full_cube', cube, 5, 0), ('mixed', [(1, 2, 3), (-1, 2, 4), (-2, -3, 5)], 19, 32),
               ('even_prism', parity_prism(3, False), 5, 0), ('odd_prism', parity_prism(3, True), 5, 0)]
    trials = [family_trial(name, f, k, b, 1341+i, flip, args.check_z3)
              for i, (name, f, k, b) in enumerate(samples) for flip in (False, True)]
    print(json.dumps(dict(archive=archive_trial(), protected_inputs=trials, nested=nested_trial()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
