"""Compile the open part of a checked cut into independent residual source CNFs."""
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import permutations

from experiments import cnf_neutral_cut as cut

packed = cut.packed


@contextmanager
def workspace(meter):
    """Release this operation's temporary logical storage on every exit."""
    start = meter.live
    try:
        yield
    finally:
        meter.release(meter.live - start)


@dataclass
class Answer:
    verdict: str
    evidence: object = None


def partition(rows, meter):
    """Group nonempty signed rows by connected components of their variable scopes."""
    parent = {}
    def root(n):
        while parent[n] != n:
            meter.visit('component_parent', 3)
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    for row in rows:
        meter.visit('component_row', 2+3*len(row))
        anchor = abs(row[0])
        for lit in row:
            n = abs(lit)
            if n not in parent:
                meter.reserve(4)
                parent[n] = n
            parent[root(n)] = root(anchor)
    groups = {}
    for row in rows:
        meter.visit('component_group', 3)
        component = root(abs(row[0]))
        if component not in groups:
            meter.reserve(4)
            groups[component] = []
        meter.reserve(1)
        groups[component].append(row)
    return list(groups.values())


def simplify(rows, assumptions, meter):
    """Peel satisfied rows, falsified literals, unit consequences and pure literals."""
    fixed = set(assumptions)
    meter.reserve(3*len(fixed)+12)
    meter.visit('initial_assumptions', 3*len(assumptions))
    if any(-lit in fixed for lit in fixed):
        raise ValueError('Inconsistent cell assumptions')
    retained = 0
    while True:
        reduced, signs, units = [], set(), set()
        row_units = scan_units = 0
        for row in rows:
            meter.visit('restrict_row', 2+3*len(row))
            if any(lit in fixed for lit in row):
                continue
            with cut.scratch(meter, 2+len(row)):
                tail = tuple(lit for lit in row if -lit not in fixed)
                if not tail:
                    return None, fixed
                meter.reserve(3+len(tail))
                row_units += 3+len(tail)
                reduced.append(tail)
            for lit in tail:
                if lit not in signs:
                    meter.reserve(6)  # polarity set and unit/pure scan workspace
                    scan_units += 6
                    signs.add(lit)
            if len(tail)==1:
                units.add(tail[0])
        meter.visit('peel_signs', 2*len(units)+3*len(signs)+1)
        if any(-lit in units for lit in units):
            return None, fixed
        forced = units | {lit for lit in signs if -lit not in signs}
        meter.reserve(3*len(forced))
        fixed.update(forced)
        rows = reduced
        meter.release(scan_units+retained)
        retained = row_units
        if not forced:
            return rows, fixed


class CellSolver:
    """Normalize the raw source once. Its variable identifiers may be sparse."""
    def __init__(self, source, meter):
        if type(source) not in (list, tuple):
            raise ValueError('Expected a CNF')
        self.meter = meter
        self.names, self.rows = set(), []
        meter.reserve(10)
        for clause in source:
            if type(clause) not in (list, tuple):
                raise ValueError('Invalid raw clause')
            meter.visit('normalize_row', 2+len(clause)*(4+len(clause).bit_length()))
            with cut.scratch(meter, 5*len(clause)+4):
                if any(type(l) is not int or not l for l in clause):
                    raise ValueError('Invalid source literal')
                unique = set(clause)
                for lit in unique:
                    if abs(lit) not in self.names:
                        meter.reserve(4)
                        self.names.add(abs(lit))
                if not any(-l in unique for l in unique):
                    meter.reserve(3+len(unique))
                    self.rows.append(tuple(sorted(unique)))

    def complete(self, assumptions, depth, diagnostics):
        if type(depth) is not int or not 0 <= depth <= 9:
            raise ValueError('Expected source tree depth in 0..9')
        meter = self.meter
        meter.visit('validate_assumptions', 2*len(assumptions))
        if any(type(l) is not int or abs(l) not in self.names for l in assumptions):
            raise ValueError('Invalid source assumption')
        with workspace(meter):
            reduced, fixed = simplify(self.rows, assumptions, meter)
            if reduced is None:
                diagnostics['peel_conflicts'] += 1
                return Answer('unsat', [0])
            groups = partition(reduced, meter)
            diagnostics['components'] += len(groups)
            diagnostics['disconnected_cells'] += int(len(groups) > 1)
            diagnostics['residual_clauses'] += len(reduced)
            pending = False
            for group in groups:
                with workspace(meter):
                    meter.visit('component_support', sum(1+len(c) for c in group))
                    support = set()
                    for clause in group:
                        for lit in clause:
                            if abs(lit) not in support:
                                meter.reserve(3)
                                support.add(abs(lit))
                    diagnostics['max_component_variables'] = max(diagnostics['max_component_variables'], len(support))
                    if len(support)>64:
                        # A different component may still have a refutation.
                        pending = True
                        diagnostics['wide_components'] += 1
                        continue
                    engine = cut.SourceCompletion(group, meter)
                    trace = []
                    with cut.scratch(meter, (1 << (depth+1))-1):
                        proposal = engine.model([],depth,trace)
                        if proposal is None and None not in trace:
                            return Answer('unsat', trace)
                        if proposal is None:
                            pending = True
                            diagnostics['depth_stops'] += 1
                            continue
                        meter.reserve(len(support))
                        true_names = [n for n,value in zip(proposal['names'],proposal['values'],strict=True) if value]
                meter.visit('join_component', len(true_names)+1)
                meter.reserve(3*len(true_names))
                fixed.update(true_names)
            if pending:
                return Answer('open')
            meter.visit('lift_model', len(self.names)*(3+len(self.names).bit_length()))
            with cut.scratch(meter, 3*len(self.names)+4):
                names = sorted(self.names)
                model = dict(format=cut.witness.FORMAT,names=names,values=[n in fixed for n in names])
                return Answer('sat', model)


def source_axes(source, meter):
    """Rank up to six raw variables as in the previous control, including wider inputs."""
    with workspace(meter):
        score, seen, names = Counter(), set(), set()
        for row in source:
            meter.visit('rank_source_row',1+4*len(row))
            if len(row)>4:
                continue
            key = tuple(sorted(set(row)))
            if key in seen or any(-l in key for l in key):
                continue
            meter.reserve(4+len(key))
            seen.add(key)
            weight = 4 << (4-len(key))
            meter.visit('rank_literal',1+3*len(key))
            for lit in key:
                if abs(lit) not in names:
                    meter.reserve(10)
                    names.add(abs(lit))
                score[lit] += weight
        meter.visit('rank_order',len(names)*(4+len(names).bit_length()))
        return sorted(names,key=lambda n:(-score[n]*score[-n], n))[:6]


def column_orbits(source, axes, remaining):
    """Audit global column permutations of a partition into positive triples.

    Sorted identifiers merely propose coordinates. Accept only bijections that
    preserve the complete signed clause multiset, boundary and remaining lanes.
    """
    blocks = [sorted(row) for row in source if row and all(lit > 0 for lit in row)]
    if not blocks or any(len(row) != 3 or len(set(row)) != 3 for row in blocks):
        return None
    names = {abs(lit) for row in source for lit in row}
    covered = {lit for block in blocks for lit in block}
    if len(covered) != 3 * len(blocks) or covered != names:
        return None
    if (len(set(axes)) != len(axes) or not set(axes) <= names
            or any(type(i) is not int or not 0 <= i < 1 << len(axes) for i in remaining)):
        raise ValueError('Invalid boundary for symmetry audit')
    multiset = Counter(tuple(sorted(row)) for row in source)
    lanes = set(remaining)
    images = {i:{i} for i in lanes}
    actions = []
    for perm in permutations(range(3)):
        rename = {name:block[perm[i]] for block in blocks for i,name in enumerate(block)}
        if {rename[n] for n in axes} != set(axes):
            continue
        transported = Counter(tuple(sorted(rename[l] if l > 0 else -rename[-l] for l in row))
                              for row in source)
        if transported != multiset:
            continue
        targets = [axes.index(rename[n]) for n in axes]
        moved = {i:sum(1 << t for j,t in enumerate(targets) if i & (1 << j)) for i in lanes}
        if set(moved.values()) != lanes:
            continue
        actions.append(list(perm))
        for lane,image in moved.items():
            images[lane].add(image)
    # Enumerating all six candidates includes every composition of accepted
    # actions, since each check above is a set or multiset stabilizer.
    return dict(blocks=len(blocks), permutations=actions,
                orbits=[sorted(images[i]) for i in sorted(lanes) if i == min(images[i])])
