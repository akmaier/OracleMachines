"""Merging signed binary twins in the protected selector construction.

Rule (signed binary domination). Let y be a variable that occurs only in
binary clauses, and let x be another variable and sigma in {+1,-1}. Write
N(y) = {(a, s) : (a OR s*y) is a clause} for the signed binary neighbourhood
of y. If every (a, s) in N(y) has (a OR s*sigma*x) in the formula, delete every
clause containing y.

Claim. For every assignment A to the variables other than y:
A extends to a model of F  <=>  A is a model of F' = F minus y's clauses.
(=>) F' is a subset of F. (<=) Put y := sigma*x under A. Each deleted clause
(a OR s*y) becomes (a OR s*sigma*x), which is a clause of F', so A satisfies it.
Hence F and F' have the same projection onto all variables except y, the
same verdict, and models lift by y := sigma*x. Signed twins (N(y) equal to
the sign-adjusted N(x)) are the symmetric special case; repeated deletion
merges a whole twin class into one representative.

This script, using protected_selectors from measure_cnf_occurrence_elimination:
  * detects signed twin classes canonically (no construction metadata) and
    merges each class into one representative;
  * checks, independently with Z3, (a) equal verdicts, (b) the projection
    claim: no assignment to the kept variables satisfies F' while some deleted
    twin has both values blocked, and (c) model lifting on SAT inputs;
  * repeats on signed shuffles (presentation seeds None, 42, 7, 2026) for the
    SAT seed [] and the UNSAT 3-variable cube seed, twins = 5 and 7;
  * controls: (i) one missing implication: identical-neighbourhood twin
    detection rejects the weakened variable, but domination still merges it
    soundly; (ii) one flipped implication (incomparable neighbourhoods):
    forced substitution y := x is shown to change the projection, with a
    concrete witness assignment.

Run from the repository root: python3 -m experiments.claude_signed_twins
Written by the Claude assistant; no existing file is modified.
"""
from collections import Counter, defaultdict
from itertools import product
import json

import z3

from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_occurrence_elimination import protected_selectors

SHUFFLES = (None, 42, 7, 2026)
CUBE = list(product((1, -1), (2, -2), (3, -3)))


def normalize_clauses(raw):
    out = set()
    for c in raw:
        s = frozenset(c)
        if not any(-l in s for l in s):
            out.add(tuple(sorted(s, key=lambda l: (abs(l), l))))
    return sorted(out)


def binary_only(cnf):
    """Variables occurring only in binary clauses, with their signed neighbourhoods."""
    occurs_long, nbhd = set(), defaultdict(set)
    for c in cnf:
        if len(c) == 2:
            a, b = c
            nbhd[abs(a)].add((b, 1 if a > 0 else -1))
            nbhd[abs(b)].add((a, 1 if b > 0 else -1))
        else:
            occurs_long.update(abs(l) for l in c)
    return {v: frozenset(n) for v, n in nbhd.items() if v not in occurs_long}


def twin_classes(cnf):
    """Group binary-only variables whose neighbourhoods agree up to a global sign."""
    groups = defaultdict(list)
    for v, n in binary_only(cnf).items():
        flipped = frozenset((a, -s) for a, s in n)
        key = min(sorted(n), sorted(flipped))
        sign = 1 if key == sorted(n) else -1
        groups[tuple(key)].append((v, sign))
    return [sorted(g) for g in groups.values() if len(g) > 1]


def dominated(cnf, y, x, sigma):
    if y == x or sigma not in (-1, 1):
        return False
    own = [c for c in cnf if any(abs(l) == y for l in c)]
    if not own or any(len(c) != 2 for c in own):
        return False
    clauses = set(cnf)
    for c in own:
        mapped = tuple(sorted((sigma * x * (1 if l > 0 else -1) if abs(l) == y else l for l in c),
                              key=lambda l: (abs(l), l)))
        if mapped not in clauses:
            return False
    return True


def delete_variable(cnf, y):
    return [c for c in cnf if y not in map(abs, c)]


def merge(cnf):
    """Merge every signed twin class; returns the reduced formula and the lift map."""
    lift = {}
    for group in twin_classes(cnf):
        (rep, rep_sign), rest = group[0], group[1:]
        for y, y_sign in rest:
            sigma = rep_sign * y_sign
            assert dominated(cnf, y, rep, sigma)
            cnf = delete_variable(cnf, y)
            lift[y] = (rep, sigma)
    return cnf, lift


def zvars(cnf, pool):
    for c in cnf:
        for l in c:
            pool.setdefault(abs(l), z3.Bool(f'x{abs(l)}'))
    return pool


def lit(pool, l):
    return pool[abs(l)] if l > 0 else z3.Not(pool[abs(l)])


def clause_expr(pool, c):
    return z3.Or([lit(pool, l) for l in c])


def solve(cnf):
    pool = zvars(cnf, {})
    s = z3.Solver()
    s.add([clause_expr(pool, c) for c in cnf])
    r = s.check()
    assert r in (z3.sat, z3.unsat)
    if r == z3.unsat:
        return False, None
    m = s.model()
    return True, {v: z3.is_true(m.eval(x, model_completion=True)) for v, x in pool.items()}


def projection_counterexample(original, reduced, deleted):
    """Z3 search for A |= reduced with some deleted y blocked at both values.

    Since reduced is a subset of original's clauses, this is the only way the
    projections can differ. Returns a witness assignment or None.
    """
    deleted = set(deleted)
    if any(sum(abs(l) in deleted for l in c) > 1 for c in original):
        raise ValueError('This projection check requires independent deleted variables')
    pool = zvars(reduced, {})
    s = z3.Solver()
    s.add([clause_expr(pool, c) for c in reduced])
    blocked_any = []
    for y in deleted:
        own = [c for c in original if y in map(abs, c)]
        others = lambda c: [l for l in c if abs(l) != y]
        for c in own:
            zvars([others(c)], pool)
        # y = True is blocked iff some clause containing -y has all other literals false.
        blocked_true = z3.Or([z3.Not(clause_expr(pool, others(c))) for c in own if -y in c] or [z3.BoolVal(False)])
        blocked_false = z3.Or([z3.Not(clause_expr(pool, others(c))) for c in own if y in c] or [z3.BoolVal(False)])
        blocked_any.append(z3.And(blocked_true, blocked_false))
    s.add(z3.Or(blocked_any))
    status = s.check()
    assert status in (z3.sat, z3.unsat)
    if status == z3.sat:
        m = s.model()
        return {v: z3.is_true(m.eval(x, model_completion=True)) for v, x in pool.items()}
    return None


def holds(cnf, a):
    return all(any(a[abs(l)] == (l > 0) for l in c) for c in cnf)


def evaluate(raw, expected):
    cnf = normalize_clauses(raw)
    classes = twin_classes(cnf)
    reduced, lift = merge(cnf)
    truth, _ = solve(cnf)
    merged_truth, model = solve(reduced)
    assert truth == expected and merged_truth == truth
    assert projection_counterexample(cnf, reduced, list(lift)) is None
    lifted = None
    if model is not None:
        full = dict(model)
        for v in {abs(l) for c in cnf for l in c} - set(full):
            if v in lift:
                rep, sigma = lift[v]
                full[v] = full[rep] if sigma == 1 else not full[rep]
            else:
                full[v] = False
        lifted = holds(cnf, full)
        assert lifted
    return dict(variables=len({abs(l) for c in cnf for l in c}), clauses=len(cnf),
                twin_classes=len(classes), class_sizes=dict(Counter(len(g) for g in classes)),
                signed_members=sum(1 for g in classes for v, s in g if s != g[0][1]),
                merged_variables=len(lift), reduced_clauses=len(reduced),
                verdict=truth, projection_preserved=True, model_lifted=lifted)


def controls():
    out = {}
    raw = protected_selectors([], 5)            # SAT seed, identity presentation
    cnf = normalize_clauses(raw)
    group = twin_classes(cnf)[0]
    (x, xs), (y, ys) = group[0], group[1]
    sigma = xs * ys
    y_clauses = [c for c in cnf if y in map(abs, c)]
    # (i) missing implication: drop one binary clause of y.
    weakened = [c for c in cnf if c != y_clauses[0]]
    in_class = any(y in [v for v, _ in g] for g in twin_classes(weakened))
    ok = dominated(weakened, y, x, sigma)
    reduced = delete_variable(weakened, y)
    out['missing_implication'] = dict(
        removed_clause=list(y_clauses[0]), y_still_detected_as_twin=in_class,
        y_dominated_by_x=ok,
        projection_preserved_after_deleting_y=projection_counterexample(weakened, reduced, [y]) is None,
        verdict_equal=solve(weakened)[0] == solve(reduced)[0])
    # (ii) flipped implication: replace one (a OR s*y) by (a OR -s*y).
    c0 = y_clauses[0]
    flipped_clause = tuple(sorted((-l if abs(l) == y else l for l in c0), key=lambda l: (abs(l), l)))
    flipped = [c for c in cnf if c != c0] + [flipped_clause]
    forced = sorted({tuple(sorted({(sigma * x if l > 0 else -sigma * x) if abs(l) == y else l
                                    for l in c}, key=lambda l: (abs(l), l)))
                     for c in flipped})
    forced = [c for c in forced if not any(-l in c for l in c)]
    # Projection onto variables other than y: compare F (y free) with the
    # substituted formula on the kept variables.
    pool = zvars(flipped + forced, {})
    s = z3.Solver()
    yv = pool[y]
    sub = z3.substitute(z3.And([clause_expr(pool, c) for c in flipped]), (yv, z3.BoolVal(True)))
    sub2 = z3.substitute(z3.And([clause_expr(pool, c) for c in flipped]), (yv, z3.BoolVal(False)))
    s.add(z3.Or(sub, sub2))                      # A extends to F
    s.add(z3.Not(z3.And([clause_expr(pool, c) for c in forced])))   # A fails the merged formula
    witness = s.check() == z3.sat
    out['flipped_implication'] = dict(
        flipped_clause=list(flipped_clause),
        y_still_detected_as_twin=any(y in [v for v, _ in g] for g in twin_classes(flipped)),
        y_dominated_by_x=dominated(flipped, y, x, sigma),
        forced_merge_loses_projected_assignment=witness,
        verdict_original=solve(flipped)[0], verdict_forced_merge=solve(forced)[0])
    assert ok and not in_class and out['missing_implication']['projection_preserved_after_deleting_y']
    assert witness and not out['flipped_implication']['y_dominated_by_x']
    assignment = {v: z3.is_true(s.model().eval(symbol, model_completion=True)) for v, symbol in pool.items()}
    for value in (False, True):
        assignment[y] = value
        if holds(flipped, assignment):
            break
    assert holds(flipped, assignment) and not holds(forced, assignment)
    out['flipped_implication']['witness_true_labels'] = sorted(v for v, b in assignment.items() if b)
    return out


def main():
    rows = []
    for expected, seed in ((True, []), (False, CUBE)):
        for twins in (5, 7):
            for shuffle in SHUFFLES:
                raw, _ = presentation(protected_selectors(seed, twins), shuffle)
                row = evaluate(raw, expected)
                if shuffle is None:
                    reduced, _ = merge(normalize_clauses(raw))
                    groups = row['twin_classes']
                    def one_twin(v):
                        return (v-1)//twins + 1 if v <= twins*groups else v - (twins-1)*groups
                    remapped = [[one_twin(abs(l)) * (1 if l > 0 else -1) for l in c] for c in reduced]
                    assert normalize_clauses(remapped) == normalize_clauses(protected_selectors(seed, 1))
                    row['exact_one_twin_formula'] = True
                row.update(sat=expected, twins=twins, shuffle=shuffle)
                rows.append(row)
    result = dict(rows=rows, controls=controls(),
                  all_preserved=all(r['projection_preserved'] for r in rows))
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
