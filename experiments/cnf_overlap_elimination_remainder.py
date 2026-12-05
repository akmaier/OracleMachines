"""A conservative exact-3-CNF encoding and a checked route back to its source."""
from collections import defaultdict
from itertools import combinations

from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_affine_projection import check_projection, lift_projection, project_equations
from experiments.cnf_binary_equivalence import check_substitution, discover
from experiments.cnf_residual_dag import holds, normalize


def signed(literal, names):
    value = names[abs(literal)]
    return value if literal > 0 else -value


def protected_cnf(source, overlap_cap, growth_cap):
    """Return the raw CNF and a variable map used only by the experimental oracle."""
    if any(type(x) is not int or x < 0 for x in (overlap_cap, growth_cap)):
        raise ValueError('expected nonnegative integer caps')
    cnf, names = normalize(source)
    if not cnf or any(len(c) != 3 for c in cnf):
        raise ValueError('expected a nonempty normalized exact-3-CNF')
    degree = 3
    while 4 * degree * (degree - 2) <= growth_cap + 55:
        degree += 1
    side = max(degree, 2 * (overlap_cap // degree + 1) + 1)
    if side % 2 == 0:
        side += 1

    rows, copies, origin = [], defaultdict(list), {}
    var = 0
    for clause in cnf:
        fresh = []
        for lit in clause:
            var += 1
            copies[abs(lit)].append(var)
            origin[var] = names[abs(lit) - 1]
            fresh.append(var if lit > 0 else -var)
        rows.append(fresh)
    for group in copies.values():
        if len(group) < 2:
            continue
        for a, b in zip(group, group[1:] + group[:1]):
            var += 1
            rows.extend([[-a, b, var], [-a, b, -var]])

    anchors = var
    for anchor in range(1, anchors + 1):
        block = [anchor, *range(var + 1, var + 3 * side)]
        var += 3 * side - 1
        for i in range(side):
            for shift in range(degree):
                triple = (block[i], block[side + (i + shift) % side],
                          block[2 * side + (i + 2 * shift) % side])
                rows.extend(parity(triple, i % 2))
    return rows, origin


def recover_core(raw, counts):
    """Project checked affine rows, fold complementary clauses and merge binary SCCs.

    If the affine projection imposes a boundary condition, decline. Otherwise
    return the reduced CNF on physical labels and a function lifting its model.
    """
    cnf, original_names = normalize(raw, counts)
    affine = extract_affine(cnf, counts)
    check_affine(cnf, affine, counts)
    remaining = [cnf[i] for i in affine['leftovers']]
    interface = {abs(lit) for c in remaining for lit in c}
    projection = project_equations(affine['equations'], interface, counts)
    check_projection(affine['equations'], interface, projection, counts)
    if projection['boundary']:
        return None

    groups = defaultdict(list)
    for c in remaining:
        groups[tuple(sorted(map(abs, c)))].append(c)
    folded = []
    for group in groups.values():
        if len(group) == 2:
            common = set(group[0]).intersection(group[1])
            if len(common) == len(group[0]) - 1:
                folded.append(tuple(sorted(common)))
                counts['complementary_pairs_folded'] += 1
                continue
        folded.extend(group)

    names = original_names
    aliases = []

    def lift(core_model):
        physical = dict(core_model)
        for rep, block in reversed(aliases):
            value = physical.get(rep, False)
            for variable, positive in block:
                physical[variable] = value if positive else not value
        boundary_model = {v: physical.get(original_names[v - 1], False) for v in interface}
        dense = lift_projection(affine['equations'], interface, projection, boundary_model, counts)
        model = {abs(lit): False for c in raw for lit in c}
        model.update({original_names[v - 1]: value for v, value in dense.items()})
        counts['raw_model_check_literals'] += sum(map(len, raw))
        if not holds(raw, model):
            raise ValueError('Lifted model fails the raw formula')
        return model

    # Recompact after each rewrite and preserve its original-label transport.
    while True:
        cnf, surviving = normalize(folded, counts)
        names = [names[i - 1] for i in surviving]
        block = discover(cnf, counts)
        if block is None:
            labels = dict(enumerate(names, 1))
            return tuple(tuple(signed(lit, labels) for lit in c) for c in cnf), lift
        folded, mapping = check_substitution(cnf, block, counts)
        aliases.append((names[block['representative'] - 1],
                        [(names[v - 1], target > 0) for v, target in mapping.items()]))


def decide_by_recovery(raw, terminal, counts):
    """Try a partial solver at every layer. Its SAT replies include a physical model."""
    current = raw
    lifts = []
    while True:
        counts['terminal_calls'] += 1
        decision = terminal(current)
        if decision is not None:
            sat, model = decision
            if sat:
                for lift in reversed(lifts):
                    model = lift(model)
                if not holds(raw, model):
                    raise ValueError('Terminal model fails the original formula')
            return sat, model
        step = recover_core(current, counts)
        if step is None or len(step[0]) >= len(current):
            return None
        current, lift = step
        lifts.append(lift)
        counts['recovery_layers'] += 1


def all_first_pivot_growth(raw):
    """Exact change after DP, deduplication and full strict subsumption on ternary inputs."""
    cnf, names = normalize(raw)
    if any(len(c) != 3 for c in cnf):
        raise ValueError('expected ternary clauses')
    clauses = set(map(frozenset, cnf))
    occurrences, containing_pair = defaultdict(list), defaultdict(set)
    for c in clauses:
        for lit in c:
            occurrences[lit].append(c)
        for pair in combinations(c, 2):
            containing_pair[frozenset(pair)].add(c)
    deltas = []
    for v in range(1, len(names) + 1):
        removed = set(occurrences[v] + occurrences[-v])
        generated = set()
        for a in occurrences[v]:
            for b in occurrences[-v]:
                r = (a - {v}) | (b - {-v})
                if all(-lit not in r for lit in r):
                    generated.add(r)
        # All original clauses have width three. Every resolvent has width 2..4.
        new = 0
        redundant = set()
        for r in generated:
            if len(r) == 2:
                redundant.update(containing_pair[r] - removed)
            if r in clauses or any(frozenset(s) in clauses for s in combinations(r, 3)):
                continue
            if any(frozenset(s) in generated for w in range(2, len(r)) for s in combinations(r, w)):
                continue
            new += 1
        deltas.append(new - len(removed) - len(redundant))
    return deltas
