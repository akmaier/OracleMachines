"""Compose checked unary/binary consequences of locally renamable Horn blocks."""
from itertools import combinations, product

from experiments.cnf_binary_block_join import partition_blocks, solve_outer
from experiments.cnf_ordered_propagation import propagate_ordered
from experiments.cnf_polarity_horn import check_polarity, discover_polarity
from experiments.cnf_residual_dag import normalize, propagate
from experiments.verify_partial_plan_models import checked_model


def block_flips(block, work):
    # Allow every pair in the explicit input, including blocks above the archive cap.
    pairs = sum(len(c) * (len(c) - 1) // 2 for c in block)
    work['peak_horn_pair_constraints'] = max(work['peak_horn_pair_constraints'], pairs)
    proof = discover_polarity(block, work, pair_limit=pairs)
    renamed = check_polarity(block, proof, work, pair_limit=pairs)
    if renamed is None:
        return None
    return frozenset(proof['flipped'])


def pinned_model(block, flips, pins, work):
    """UP is complete under pins on a checked Horn renaming. Return original labels."""
    clauses = block + tuple((literal,) for literal in pins)
    work['pinned_calls'] += 1
    work['pin_literals'] += len(pins)
    work['peak_query_pins'] = max(work['peak_query_pins'], len(pins))
    fixed, _, conflict = propagate_ordered(clauses, work)
    if conflict is not None:
        if propagate(clauses, work)[2] is None:
            raise ValueError('Pinned conflict failed independent unit-propagation replay')
        work['checked_pin_conflicts'] += 1
        return None
    # Default false in the Horn orientation. UP runs in the input orientation.
    model = dict.fromkeys(flips, True)
    model.update(fixed)
    return checked_model(clauses, model, work)


def boundary_hull(block, ports, flips, work, order=2):
    work['peak_horn_ports'] = max(work['peak_horn_ports'], len(ports))
    if pinned_model(block, flips, (), work) is None:
        return None
    hull = []
    for width in range(1, order + 1):
        for variables in combinations(sorted(ports), width):
            for signs in product((-1, 1), repeat=width):
                pins = tuple(v * sign for v, sign in zip(variables, signs))
                work[f'width_{width}_queries'] += 1
                if pinned_model(block, flips, pins, work) is None:
                    hull.append(tuple(-literal for literal in pins))
    work['hull_clauses'] += len(hull)
    work['peak_block_hull_clauses'] = max(work['peak_block_hull_clauses'], len(hull))
    return hull


def extend_horn_blocks(extensions, assignment, work):
    """Check every selected row and extend it without changing shared variables."""
    for block, boundary, flips in extensions:
        pins = tuple(v if assignment.get(v, False) else -v for v in boundary)
        work['full_row_checks'] += 1
        local = pinned_model(block, flips, pins, work)
        if local is None:
            work['failed_full_rows'] += 1
            return False
        assignment.update(local)
    return True


def horn_hull_join(raw, work, *, order=2):
    """A checked decision or UNKNOWN. Only successful full-pin models certify SAT."""
    if order not in (1, 2):
        raise ValueError('Only unary and binary relaxations enter the outer 2-SAT check')
    raw = tuple(map(tuple, raw))
    cnf, labels = normalize(raw, work)
    if not cnf:
        return True, checked_model(raw, {}, work)
    if cnf == ((),):
        return False, None
    _, _, internal, ports, bridges = partition_blocks(cnf, labels, work)
    outer = list(bridges)
    extensions = []
    for clauses, boundary in zip(internal, ports):
        if all(len(c) <= 2 for c in clauses):
            outer.extend(clauses)
            continue
        block = tuple(clauses)
        flips = block_flips(block, work)
        if flips is None:
            work['unrecognized_blocks'] += 1
            return None, None
        hull = boundary_hull(block, boundary, flips, work, order)
        if hull is None:
            return False, None
        outer.extend(hull)
        extensions.append((block, sorted(boundary), flips))

    work['outer_clauses'] += len(outer)
    assignment = solve_outer(outer, work)
    if assignment is None:
        return False, None
    if not extend_horn_blocks(extensions, assignment, work):
        return None, None
    original = {v: assignment.get(i, False) for i, v in enumerate(labels, 1)}
    return True, checked_model(raw, original, work)
