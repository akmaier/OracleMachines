"""Recover a hidden cyclic order of shores and an iterated finite group product."""
from functools import cmp_to_key

from . import cnf_palette_abelian as groups


def input_order(frame, symbols, table, meter):
    """Compare two input positions by changing just their baseline entries."""
    _, output, baseline, _, lines = frame
    inputs = list(range(len(lines)))
    size = len(table)
    meter.visit('find_noncommuting_pair', 4 * size * size)
    pair = next(((x, y) for x in range(size) for y in range(x)
                 if table[x][y] != table[y][x]), None)
    if pair is None:
        return inputs

    x, y = pair
    forward = symbols[table[x][y]]
    backward = symbols[table[y][x]]
    meter.reserve(8 * len(inputs) + 10)
    meter.visit('bind_order_probes', 7 * size * len(inputs))
    probes = []
    for line in lines:
        inverse = {out: name for name, out in line.items()}
        probes.append((inverse[symbols[x]], inverse[symbols[y]]))

    valid = True
    def compare(i, j):
        nonlocal valid
        if i == j:
            return 0
        meter.visit('compare_input_positions')
        meter.visit('read_order_probe', 3 * len(inputs) + 8)
        row = baseline.copy()
        row[i], row[j] = probes[i][0], probes[j][1]
        observed = output[tuple(row)]
        if observed == forward:
            return -1
        if observed == backward:
            return 1
        valid = False
        return 0

    inputs.sort(key=cmp_to_key(compare))
    return inputs if valid else None


def recover(scopes, arity, meter):
    """Return one certified group table with its names in multiplication order."""
    with groups.indexed.workspace(meter):
        frame = groups.shared.transversal_lines(scopes, arity, meter)
        if frame is None:
            return None
        plane = groups.normalized_plane(frame, meter)
        if plane is None:
            return None
        symbols, index, table = plane
        m = len(table)
        meter.visit('verify_group_identity_and_inverses', 5 * m * m)
        if any(table[0][i] != i or table[i][0] != i for i in range(m)):
            return None
        inverse = [row.index(0) for row in table]  # Each row is a permutation.
        if any(table[j][i] != 0 for i, j in enumerate(inverse)):
            return None
        if not groups.associative(table, meter):
            return None
        order = input_order(frame, symbols, table, meter)
        if order is None:
            return None

        shores, output, _, _, lines = frame
        meter.reserve(10 * arity * m + 3 * arity + 8)
        meter.visit('bind_product_names', (8 + m.bit_length()) * m * arity)
        value = {v: index[y] for line in lines for v, y in line.items()}
        value.update((v, inverse[i]) for i, v in enumerate(symbols))
        for row, y in output.items():
            meter.visit('certify_ordered_product', 7 * arity)
            acc = 0
            for axis in order:
                acc = table[acc][value[row[axis]]]
            if acc != index[y]:
                return None
        names = tuple(v for axis in [*order, arity - 1]
                      for v in sorted(shores[axis], key=value.__getitem__))
        return names, groups.GroupTable(tuple(table))
