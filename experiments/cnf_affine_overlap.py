"""Count a CNF when an affine-feasible assignment violates at most two leftovers."""
from collections import Counter

from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_residual_dag import holds, normalize


def pin(basis, literals, counts):
    """Impose that every literal is false. Return None for an inconsistent extension."""
    rows = basis.copy()
    counts['basis_rows_copied'] += len(rows)
    for lit in literals:
        counts['pin_literals'] += 1
        mask, rhs = 1 << (abs(lit) - 1), int(lit < 0)
        while mask:
            pivot = mask & -mask
            if pivot not in rows:
                rows[pivot] = (mask, rhs)
                break
            other, value = rows[pivot]
            mask ^= other
            rhs ^= value
            counts['pin_row_xors'] += 1
        if not mask and rhs:
            return None
    counts['max_basis_rank'] = max(counts['max_basis_rank'], len(rows))
    return rows


def point(basis, counts):
    mask = 0
    for pivot in sorted(basis, reverse=True):
        row, rhs = basis[pivot]
        if ((row & mask).bit_count() & 1) != rhs:
            mask |= pivot
        counts['point_backsub_rows'] += 1
    return mask


def count_slice(n, cnf, ids, basis, counts, *, check_triples):
    """Stream nonempty intersections. Checked absence of triples survives pinning."""
    total = 1 << (n - len(basis))
    for i, first in enumerate(ids):
        counts['singleton_queries'] += 1
        one = pin(basis, cnf[first], counts)
        if one is None:
            continue
        total -= 1 << (n - len(one))
        for j in range(i + 1, len(ids)):
            second = ids[j]
            counts['pair_queries'] += 1
            two = pin(one, cnf[second], counts)
            if two is None:
                continue
            total += 1 << (n - len(two))
            if check_triples:
                for k in range(j + 1, len(ids)):
                    third = ids[k]
                    counts['triple_queries'] += 1
                    three = pin(two, cnf[third], counts)
                    if three is not None:
                        return None, (first, second, third), point(three, counts)
    return total, (), None


def analyze(raw, counts=None, *, use_affine=True, witness=True):
    """Count assignments to all labels appearing in raw, including tautology-only labels.

    On decline the certificate gives three normalized clause IDs and one physical
    assignment satisfying the extracted equations and falsifying all three.
    use_affine=False is the same procedure with the empty equation system.
    """
    counts = Counter() if counts is None else counts
    raw = tuple(tuple(clause) for clause in raw)
    cnf, names = normalize(raw, counts)
    physical = {abs(lit) for c in raw for lit in c}
    counts['raw_label_literal_visits'] += sum(map(len, raw))
    n = len(names)
    ids, basis = list(range(len(cnf))), {}
    equations = []
    if use_affine:
        affine = extract_affine(cnf, counts)
        summary = check_affine(cnf, affine, counts)
        equations = affine['equations']
        ids = affine['leftovers']
        if summary['inconsistent']:
            return dict(models=0, equations=len(equations), leftovers=len(ids), conflict=True)
        for row in affine['reductions']:
            mask = row['mask']
            if mask:
                basis[mask & -mask] = (mask, row['rhs'])
    result = dict(equations=len(equations), leftovers=len(ids), free=n - len(basis))
    counts['max_basis_rank'] = max(counts['max_basis_rank'], len(basis))

    def physical_point(mask):
        assignment = dict.fromkeys(physical, False)
        assignment.update((v, bool(mask & (1 << i))) for i, v in enumerate(names))
        return assignment

    total, triple, mask = count_slice(n, cnf, ids, basis, counts, check_triples=True)
    if triple:
        for eq in equations:
            counts['decline_equation_literals'] += len(eq['variables'])
            if sum((mask >> (v - 1)) & 1 for v in eq['variables']) % 2 != eq['rhs']:
                raise ValueError('Triple witness violates an extracted equation')
        dense = {i + 1: bool(mask & (1 << i)) for i in range(n)}
        counts['decline_clause_literals'] += sum(len(cnf[c]) for c in triple)
        if any(holds([cnf[c]], dense) for c in triple):
            raise ValueError('Triple witness satisfies a claimed false clause')
        return dict(result, models=None, triple=triple, counterexample=physical_point(mask))

    result['models'] = total << (len(physical) - n)
    if total and witness:
        # Find one point by counting only inside affine slices of the certified domain.
        for v in range(1, n + 1):
            zero = pin(basis, (v,), counts)
            if zero is None or len(zero) == len(basis):
                continue  # The coordinate is already determined.
            counts['model_slice_counts'] += 1
            remaining, _, _ = count_slice(n, cnf, ids, zero, counts, check_triples=False)
            basis = zero if remaining else pin(basis, (-v,), counts)
        assignment = physical_point(point(basis, counts))
        counts['model_check_literals'] += sum(map(len, raw))
        if not holds(raw, assignment):
            raise ValueError('Constructed model fails the original input')
        result['model'] = assignment
    return result
