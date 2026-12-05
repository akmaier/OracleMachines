"""Certify small boundary relations of clause groups and compose them by 2-SAT."""
from experiments.cnf_multiblock_equivalence import check_blocks, discover_all
from experiments.cnf_ordered_propagation import propagate_ordered
from experiments.cnf_propagated_weights import propagated_weights
from experiments.cnf_residual_dag import components, holds, normalize, restrict, two_cnf
from experiments.verify_partial_plan_models import checked_model


def close_slice(cnf, pins, work):
    """Derive forced physical values using units and one checked binary quotient."""
    fixed = dict(pins)
    residual = restrict(cnf, fixed, work) if fixed else cnf
    units, _, conflict = propagate_ordered(residual, work)
    if conflict is not None:
        return None, ()
    fixed.update(units)
    if units:
        residual = restrict(residual, units, work)
    evidence = discover_all(residual, work)
    if evidence:
        target, aliases = check_blocks(residual, evidence, work)
        quotient, names = normalize(target, work)
        forced, _, conflict = propagate_ordered(quotient, work)
        if conflict is not None:
            return None, ()
        representatives = {names[i-1]: value for i, value in forced.items()}
        lifted = dict(representatives)
        for v, rep in aliases.items():
            if abs(rep) in representatives:
                lifted[v] = representatives[abs(rep)] != (rep < 0)
        if lifted:
            fixed.update(lifted)
            residual = restrict(residual, lifted, work)
    return fixed, residual


def failed_units(residual, work):
    """One simultaneous sweep. Every added unit has a contradictory opposite restriction."""
    forced = {}
    for v in sorted({abs(l) for c in residual for l in c}):
        for bit in (False, True):
            work['failed_literal_tests'] += 1
            child = restrict(residual, {v: bit}, work)
            if propagate_ordered(child, work)[2] is not None:
                if v in forced:
                    return None
                forced[v] = not bit
    return forced


def slice_row(cnf, ports, pins, work):
    """Return SAT with an extension, UNSAT with a derivation by the rules, or UNKNOWN."""
    fixed, residual = close_slice(cnf, pins, work)
    if fixed is None:
        return 'unsat', None

    def extension():
        if ports <= fixed.keys():
            candidate = propagated_weights(residual, work)
            if candidate is not None:
                model = fixed | candidate
                if not holds(cnf, model):
                    raise ValueError('Invalid local extension')
                return model
        return None

    model = extension()
    if model is not None:
        return 'sat', model
    extra = failed_units(residual, work)
    if extra is None:
        return 'unsat', None
    if extra:
        forced, residual = close_slice(residual, extra, work)
        if forced is None:
            return 'unsat', None
        fixed.update(forced)
        model = extension()
        if model is not None:
            return 'sat', model
    return 'unknown', None


def local_rows(cnf, variables, ports, work):
    for pivot in sorted(variables, key=lambda v: (v not in ports, v)):
        rows = {}
        for value in (False, True):
            work['local_slices'] += 1
            status, model = slice_row(cnf, ports, {pivot: value}, work)
            if status == 'unknown':
                break
            if model is not None:
                key = tuple(model[v] for v in sorted(ports))
                rows.setdefault(key, model)
        else:
            return list(rows.values())
    return None


def partition_blocks(cnf, labels, work):
    owner = {}
    groups = []
    for clauses in components([c for c in cnf if len(c) >= 3], work):
        names = {abs(l) for c in clauses for l in c}
        owner.update(dict.fromkeys(names, len(groups)))
        groups.append(names)
    for v in range(1, len(labels)+1):
        if v not in owner:
            owner[v] = len(groups)
            groups.append({v})
    internal = [[] for _ in groups]
    ports = [set() for _ in groups]
    bridges = []
    for c in cnf:
        work['partition_literals'] += len(c)
        g = owner[abs(c[0])]
        if all(owner[abs(l)] == g for l in c):
            internal[g].append(c)
        else:
            a, b = c
            bridges.append((a, b))
            for l in c:
                ports[owner[abs(l)]].add(abs(l))
    work['blocks'] += len(groups)
    work['binary_bridges'] += len(bridges)
    return owner, groups, internal, ports, bridges


def solve_outer(outer, work):
    assignment, proof = two_cnf(outer, work)
    if assignment is None:
        start = proof['variable']
        for first, last, path in ((start, -start, proof['forward']), (-start, start, proof['backward'])):
            current = first
            for nxt, cid in path:
                clause = outer[cid]
                if set(clause) != {-current, nxt}:
                    raise ValueError('Incorrect outer implication')
                current = nxt
                work['checked_path_edges'] += 1
            if current != last:
                raise ValueError('Incomplete outer contradiction')
    return assignment


def binary_block_join(raw, work):
    """Partition on width >=3 and learn up to two complete port rows per block."""
    raw = tuple(map(tuple, raw))
    cnf, labels = normalize(raw, work)
    if not cnf:
        return True, checked_model(raw, {}, work)
    if not cnf[0]:
        return False, None
    owner, groups, internal, ports, bridges = partition_blocks(cnf, labels, work)
    choices = []
    outer = []
    for g, variables in enumerate(groups):
        rows = local_rows(internal[g], variables, ports[g], work)
        if rows is None:
            return None, None
        if not rows:
            return False, None
        choices.append(rows)
        work['boundary_rows'] += len(rows)
        if len(rows) == 1:
            outer.append((-(g+1),))
    for a, b in bridges:
        i, j = owner[abs(a)], owner[abs(b)]
        for u, left in enumerate(choices[i]):
            for v, right in enumerate(choices[j]):
                work['row_pairs'] += 1
                if left[abs(a)] != (a > 0) and right[abs(b)] != (b > 0):
                    outer.append((-(i+1) if u else i+1, -(j+1) if v else j+1))
    selector = solve_outer(outer, work)
    if selector is None:
        return False, None
    model = {}
    for i, rows in enumerate(choices, 1):
        model.update(rows[int(selector.get(i, False))])
    return True, checked_model(raw, {v: model.get(i, False) for i, v in enumerate(labels, 1)}, work)
