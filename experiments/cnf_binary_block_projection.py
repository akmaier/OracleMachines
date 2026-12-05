"""Recover extended 2-CNF boundary relations and compose them with certified two-row blocks."""
from experiments.cnf_binary_block_join import local_rows, partition_blocks, solve_outer
from experiments.cnf_horn_boundary_hull import block_flips, boundary_hull, extend_horn_blocks
from experiments.cnf_residual_dag import normalize
from experiments.verify_partial_plan_models import checked_model


def fold_to_binary(clauses, work):
    """Contract complementary pairs in deterministic disjoint batches and replay the proof."""
    active = set(clauses)
    trace = []
    rounds = 0
    trace_literals = 0
    while any(len(c) > 2 for c in active):
        pairs = []
        used = set()
        pivot = None
        for c in sorted(active):
            work['fold_scan_clauses'] += 1
            if len(c) <= 2 or c in used:
                continue
            for lit in c:
                work['fold_pivot_literal_visits'] += 1
                if pivot is not None and abs(lit) != pivot:
                    continue
                sibling = tuple(sorted(-x if x == lit else x for x in c))
                work['sibling_key_literals'] += len(c)
                if sibling in active and sibling not in used:
                    pivot = abs(lit)
                    tail = tuple(x for x in c if x != lit)
                    pairs.append((c, sibling, tail))
                    used.update((c, sibling))
                    break
        if not pairs:
            work['fold_declines'] += 1
            return None
        active.difference_update(used)
        active.update(tail for _, _, tail in pairs)
        trace.append(pairs)
        rounds += 1
        work['folds'] += len(pairs)
        work['fold_rounds'] += 1
        work['max_fold_rounds'] = max(work['max_fold_rounds'], rounds)
        trace_literals += sum(len(a)+len(b)+len(t) for a,b,t in pairs)
        work['peak_block_trace_literals'] = max(work['peak_block_trace_literals'], trace_literals)

    replay = set(clauses)
    for batch in trace:
        additions = []
        for left, right, tail in batch:
            if left not in replay or right not in replay:
                raise ValueError('Missing fold premise')
            a, b = set(left), set(right)
            if a & b != set(tail) or len(a-b) != 1 or a-b != {-l for l in b-a}:
                raise ValueError('Fold premises do not differ by one complementary literal')
            replay.remove(left)
            replay.remove(right)
            additions.append(tail)
            work['fold_check_literals'] += len(left) + len(right)
        replay.update(additions)
    if active != replay:
        raise ValueError('Fold replay disagrees with discovered binary core')
    return tuple(sorted(active))


def project_binary(core, ports, work):
    """Eliminate private variables exactly, retaining all non-tautological binary resolvents."""
    clauses = set(core)
    private = sorted({abs(l) for c in core for l in c} - ports)
    work['peak_projection_clauses'] = max(work['peak_projection_clauses'], len(clauses))
    for v in private:
        positive, negative, retained = [], [], set()
        for c in clauses:
            work['projection_scan_literals'] += len(c)
            if v in c:
                positive.append(tuple(l for l in c if l != v))
            elif -v in c:
                negative.append(tuple(l for l in c if l != -v))
            else:
                retained.add(c)
        for a in positive:
            for b in negative:
                work['projection_pairs'] += 1
                row = set(a+b)
                if not any(-l in row for l in row):
                    retained.add(tuple(sorted(row)))
        if () in retained:
            return ((),)
        clauses = retained
        work['peak_projection_clauses'] = max(work['peak_projection_clauses'], len(clauses))
    return tuple(sorted(clauses))


def projected_block_join(raw, work, *, materialize=False, allow_rows=True, recovery=None,
                         horn_hulls=False):
    """Return (SAT, model), (UNSAT, None), or (UNKNOWN, None) from the raw CNF alone."""
    raw = tuple(map(tuple, raw))
    cnf, labels = normalize(raw, work)
    if not cnf:
        return True, checked_model(raw, {}, work)
    if not cnf[0]:
        return False, None
    _, groups, internal, ports, bridges = partition_blocks(cnf, labels, work)
    links = list(bridges)
    relations = []
    row_choices = {}
    extend = []
    repairs = []
    horn_extensions = []
    for i, block in enumerate(internal):
        core = fold_to_binary(block, work)
        if core is None and recovery is not None:
            recovered = recovery(block, ports[i], work)
            if recovered is not None:
                core, local_repairs = recovered
                repairs.extend(local_repairs)
                work['recovered_blocks'] += 1
        if core is not None:
            if solve_outer(core, work) is None:
                return False, None
            relation = project_binary(core, ports[i], work) if materialize else core
            if () in relation:
                raise ValueError('Projection refutes a satisfiable binary core')
            if materialize:
                extend.append((core, ports[i]))
            relations.extend(relation)
            work['binary_blocks'] += 1
            work['relation_clauses'] += len(relation)
            work['relation_literals'] += sum(map(len, relation))
            continue
        rows = local_rows(block, groups[i], ports[i], work) if allow_rows else None
        if rows is None:
            if not horn_hulls:
                return None, None
            block = tuple(block)
            flips = block_flips(block, work)
            if flips is None:
                return None, None
            hull = boundary_hull(block, ports[i], flips, work)
            if hull is None:
                return False, None
            links.extend(hull)
            horn_extensions.append((block, sorted(ports[i]), flips))
            continue
        if not rows:
            return False, None
        selector = len(labels)+i+1
        row_choices[selector] = rows
        for bit, row in enumerate(rows):
            for v in sorted(ports[i]):
                literal = v if row[v] else -v
                if len(rows) == 1:
                    links.append((literal,))
                else:
                    links.append((-selector if bit else selector, literal))
        work['row_blocks'] += 1
    outer = links + relations
    work['outer_clauses'] += len(outer)
    work['outer_variables'] += len({abs(l) for c in outer for l in c})
    assignment = solve_outer(outer, work)
    if assignment is None:
        if materialize:
            unprojected = links + [c for core, _ in extend for c in core]
            work['negative_replay_clauses'] += len(unprojected)
            if solve_outer(unprojected, work) is not None:
                raise ValueError('Projected contradiction disagrees with the extended cores')
        return False, None
    for core, boundary in extend:
        pins = tuple((v if assignment.get(v, False) else -v,) for v in sorted(boundary))
        local = solve_outer(core + pins, work)
        if local is None:
            raise ValueError('Projected boundary model has no internal extension')
        assignment.update(local)
        work['extension_pins'] += len(pins)
    for selector, rows in row_choices.items():
        assignment.update(rows[int(assignment.get(selector, False))])
    if not extend_horn_blocks(horn_extensions, assignment, work):
        return None, None
    for clause, pivot in reversed(repairs):
        work['repair_check_literals'] += len(clause)
        if not any(assignment.get(abs(l), False) == (l > 0) for l in clause):
            assignment[abs(pivot)] = pivot > 0
            work['private_flips'] += 1
    return True, checked_model(raw, {v: assignment.get(i, False) for i, v in enumerate(labels, 1)}, work)
