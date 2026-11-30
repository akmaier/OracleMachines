"""Finite checks for resource cliques missing at most one edge each."""

import json
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments import measure_cnf_signed_proof_transfer as prior


def inspect_source(source):
    """Return signed endpoint pairs of the missing exclusions, or None on a miss."""
    demands = [row for row in source if len(row) >= 3]
    if not demands or any(len(row) != len(demands[0]) for row in demands):
        return None
    owner = {lit: i for i, row in enumerate(demands) for lit in row}
    height, width = len(demands), len(demands[0])
    if height < 3 or len({abs(lit) for lit in owner}) != height * width or 0 in owner:
        return None
    neighbors = {lit: set() for lit in owner}
    for clause in source:
        if len(clause) >= 3:
            continue
        if len(clause) != 2:
            return None
        a, b = (-lit for lit in clause)
        if a not in owner or b not in owner or owner[a] == owner[b]:
            return None
        neighbors[a].add(b)
        neighbors[b].add(a)

    unseen = set(owner)
    missing = []
    while unseen:
        start = unseen.pop()
        component, todo = [start], [start]
        while todo:
            for neighbor in neighbors[todo.pop()]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    component.append(neighbor)
                    todo.append(neighbor)
        if len(component) != height or len({owner[lit] for lit in component}) != height:
            return None
        deficient = [lit for lit in component if len(neighbors[lit]) != height - 1]
        if deficient:
            if len(deficient) != 2:
                return None
            a, b = deficient
            if (len(neighbors[a]) != height - 2 or len(neighbors[b]) != height - 2
                    or a in neighbors[b]):
                return None
            missing.append(tuple(sorted((a, b))))
    return owner, sorted(missing)


def matching_size(pairs):
    """Small independent oracle. The audit uses at most three edited columns."""
    for size in range(len(pairs), 0, -1):
        if any(len(set().union(*group)) == 2 * size for group in combinations(pairs, size)):
            return size
    return 0


def clause_tables(matrix, source):
    """One bit per raw Boolean assignment, including multiple true choices per row."""
    names = sorted(abs(lit) for row in matrix for lit in row)
    assignments = 1 << len(names)
    full = (1 << assignments) - 1
    literal = {}
    for i, name in enumerate(names):
        positive = sum(1 << row for row in range(assignments) if row & (1 << i))
        literal[name], literal[-name] = positive, full ^ positive
    tables = {}
    for clause in source:
        value = 0
        for lit in clause:
            value |= literal[lit]
        tables[clause] = value
    return assignments, full, tables


def exhaustive_edits():
    height, width = 5, 3
    rng = Random(1130)
    names = rng.sample(range(10, 1000), height * width)
    signed = [n if rng.getrandbits(1) else -n for n in names]
    matrix = [signed[i:i + width] for i in range(0, len(signed), width)]
    columns = list(zip(*matrix))
    binaries = [tuple(sorted((-a, -b))) for col in columns for a, b in combinations(col, 2)]
    source = [tuple(row) for row in matrix] + binaries
    rng.shuffle(source)
    assignments, full, tables = clause_tables(matrix, source)
    alternatives = [[None] + [tuple(sorted((-a, -b))) for a, b in combinations(col, 2)]
                    for col in columns]
    results = Counter()
    for edit in product(*alternatives):
        removed = set(edit) - {None}
        edited = [c for c in source if c not in removed]
        owner, missing = inspect_source(edited)
        recovered = {tuple(sorted((-a, -b))) for a, b in missing}
        assert recovered == removed
        size = matching_size([(owner[a], owner[b]) for a, b in missing])
        models = full
        for clause in edited:
            models &= tables[clause]
        sat = bool(models)
        assert sat == (height <= width + size)
        results[len(removed), 'sat' if sat else 'unsat'] += 1

    # A second deletion in one column, a spurious cross-column edge, and
    # an extra unit all leave this recognizer's domain.
    double = set(alternatives[0][1:3])
    controls = [[c for c in source if c not in double],
                source + [(-matrix[0][0], -matrix[1][1])], source + [(matrix[0][0],)]]
    assert all(inspect_source(formula) is None for formula in controls)
    return dict(shape=[height, width], edits=sum(results.values()), raw_assignments=assignments,
                counts={str(k): {v: results[k, v] for v in ('sat', 'unsat')} for k in range(4)},
                rejected_controls=len(controls))


def signed_control(height, width):
    source, edited, evidence = prior.generated_control(height, width, 41311 * height + width)
    assert inspect_source(source)[1] == []
    owner, missing = inspect_source(edited)
    assert len(missing) == 1
    a, b = missing[0]
    assert {frozenset(c) for c in source} - {frozenset(c) for c in edited} == {frozenset((-a, -b))}
    adjacent = {lit: set() for lit in (a, b)}
    for clause in edited:
        if len(clause) == 2:
            x, y = (-lit for lit in clause)
            for end, other in ((x, y), (y, x)):
                if end in adjacent:
                    adjacent[end].add(other)
    paths = len(adjacent[a] & adjacent[b])
    assert paths == height - 2 and owner[a] != owner[b]
    verdict = prior.op.check_evidence(edited, evidence, prior.packed.Meter())
    assert (verdict == 'sat') == (height <= width + 1)
    return dict(shape=[height, width], signed_endpoints=[a, b], induced_paths=paths,
                checked_verdict=verdict)


def circuit_upper_bound():
    # Transcription of V_meta_75918__k10_aux.witness at f9f23d193772.
    gates = [('or', 2, 3), ('and', 5, 6), ('or', 7, 1), ('and', 4, 3), ('or', 4, 3),
             ('and', 2, 1), ('and', 10, 11), ('or', 9, 8), ('and', 13, 0), ('or', 12, 14)]
    table = 0
    for row in range(64):
        wires = [(row >> bit) & 1 for bit in range(6)]
        for op, a, b in gates:
            wires.append((wires[a] | wires[b]) if op == 'or' else (wires[a] & wires[b]))
        table |= wires[15] << row
    assert table == 16927037210686441608
    return dict(gates=len(gates), checked_rows=64, table=table)


if __name__ == '__main__':
    print(json.dumps(dict(exhaustive=exhaustive_edits(),
                          signed_controls=[signed_control(h, 11) for h in (12, 13)],
                          pequalnp_witness=circuit_upper_bound()), indent=2))
