"""Measure recursive hints and binary joins on connected block families."""
from collections import Counter
from itertools import combinations
import json

from experiments.cnf_binary_block_join import binary_block_join, close_slice
from experiments.cnf_propagated_weights import propagated_weights
from experiments.cnf_residual_dag import components, holds
from experiments.cnf_weight_hint_families import agreement, append_block, formula
from experiments.measure_cnf_affine_overlap import signed_presentation
from experiments.measure_cnf_propagated_weights import PREVIOUS, REPORT


def agreement_graph(size, edges):
    raw = []
    for i in range(size):
        append_block(raw, 6, 6*i)
    raw.extend((-(6*i+1), -(6*j+1)) for i, j in edges)
    return raw


def two_row_cycle(size, width, ports):
    raw = []
    for i in range(size):
        for clause in agreement(width)[:-width]:
            row = tuple((width*i+abs(l)) * (1 if l > 0 else -1) for l in clause)
            raw.extend((row, tuple(-l for l in row)))
        j = (i+1) % size
        for offset in range(1, ports+1):
            sign = 1 if offset % 2 else -1
            raw.append((sign*(width*i+offset), sign*(width*j+offset)))
    return raw


def three_color(size, edges):
    raw = []
    for i in range(size):
        bits = [3*i+j for j in (1, 2, 3)]
        raw.append(tuple(bits))
        raw.extend((-a, -b) for a, b in combinations(bits, 2))
    raw.extend((-(3*i+j), -(3*k+j)) for i, k in edges for j in (1, 2, 3))
    return raw


def presentation(raw, seed):
    if seed is None:
        return raw, {abs(l): abs(l) for c in raw for l in c}
    return signed_presentation(raw, seed)


def validate(raw, expected):
    import z3
    work = Counter()
    answer, model = binary_block_join(raw, work)
    assert answer is expected
    x = {abs(l): z3.Bool(f'x{abs(l)}') for c in raw for l in c}
    oracle = z3.Solver()
    oracle.add(formula(raw, x))
    verdict = oracle.check()
    assert verdict in (z3.sat, z3.unsat)
    sat = verdict == z3.sat
    if answer is not None:
        assert answer == sat
    if answer:
        assert model.keys() == x.keys() and holds(raw, model)
    return dict(sat=sat, accepted=answer is not None, clauses=len(raw), work=work)


def normalized_rows(raw):
    return tuple(sorted({tuple(sorted(c)) for c in raw}))


def path_trace(raw, mapping, blocks):
    """Check a balanced successful hint tree on the actual clauses, in physical labels."""
    counter = Counter()

    def visit(residual, ids):
        if not ids:
            assert not residual
            return 0
        assert propagated_weights(residual, counter) is None
        middle = len(ids)//2
        block = ids[middle]
        lit = mapping[6*block+1]
        fixed, child = close_slice(residual, {abs(lit): lit < 0}, counter)
        expected = {}
        for j in range(1, 7):
            t = mapping[6*block+j]
            expected[abs(t)] = (j > 3) != (t < 0)
        assert fixed == expected
        # The pin satisfies every clause touching this block, including its bridges.
        assert normalized_rows(child) == tuple(c for c in residual if
                                                all(abs(l) not in fixed for l in c))
        groups = components(child, counter)
        parts = [side for side in (ids[:middle], ids[middle+1:]) if side]
        assert len(groups) == len(parts)
        heights = []
        for side in parts:
            label = abs(mapping[6*side[0]+1])
            group, = (g for g in groups if any(any(abs(l) == label for l in c) for c in g))
            heights.append(visit(normalized_rows(group), side))
        return 1 + max(heights, default=0)

    depth = visit(normalized_rows(raw), list(range(blocks)))
    assert depth == blocks.bit_length()
    return depth


def measure():
    paths, cycles, colors = [], [], []
    for size in (1, 2, 3, 7, 15, 31):
        raw = agreement_graph(size, [(i, i+1) for i in range(size-1)])
        for seed in (None, 42, 917):
            source, mapping = presentation(raw, seed)
            row = validate(source, True)
            assert row['work']['blocks'] == size and row['work']['boundary_rows'] == size
            paths.append(dict(size=size, seed=seed, depth=path_trace(source, mapping, size), **row))
    for size, width, ports in ((3, 6, 2), (4, 6, 2), (7, 8, 8), (8, 8, 8), (15, 6, 4), (16, 6, 4)):
        raw = two_row_cycle(size, width, ports)
        for seed in (None, 42, 917):
            source, _ = presentation(raw, seed)
            row = validate(source, size % 2 == 0)
            assert row['work']['boundary_rows'] == 2*size
            assert row['work']['row_pairs'] == 4*size*ports
            assert bool(row['work']['checked_path_edges']) == (size % 2 == 1)
            cycles.append(dict(size=size, width=width, ports=ports, seed=seed, **row))
    for size in (3, 4):
        raw = three_color(size, combinations(range(size), 2))
        for seed in (None, 42, 917):
            source, _ = presentation(raw, seed)
            row = validate(source, None)
            assert row['sat'] == (size == 3)
            colors.append(dict(clique=size, seed=seed, **row))
    prior = json.loads(PREVIOUS.read_bytes())
    cases = json.loads(REPORT.read_bytes())['cases']
    frontier = {r['case'] for r in prior['records']} - set(map(int, prior['original_witnesses']))
    roots = []
    for i in sorted(frontier):
        work = Counter()
        answer, model = binary_block_join(cases[i]['source'], work)
        assert answer is None and model is None and work['blocks'] == 1 and not work['binary_bridges']
        roots.append(dict(case=i, answer=answer, work=work))
    return dict(paths=paths, cycles=cycles, three_colors=colors, archive_roots=roots)


if __name__ == '__main__':
    print(json.dumps(measure(), sort_keys=True, indent=1))
