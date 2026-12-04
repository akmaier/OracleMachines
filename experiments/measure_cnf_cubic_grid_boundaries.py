"""Measure bounded-width elimination of missing cells from independently scrambled cubic masks."""
from argparse import ArgumentParser
from functools import partial
from itertools import combinations
from math import comb
from pathlib import Path
import json

from .cnf_cubic_block_counts import count_products as current_counter
from .cnf_cubic_grid_boundaries import boundary_grid_plan
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_grid_holes import binomial_signs, fixture, inspect_incidence, physical_reference
from .measure_cnf_cubic_response_planes import encode


count_products = partial(current_counter, pair_signs=False)
CAP = 4096


def minimum_width(rows, columns, missing):
    """Try every elimination prefix, deriving filled neighbors by paths through that prefix."""
    size = rows + columns
    neighbors = [0] * size
    for i, mask in enumerate(missing):
        neighbors[i] = mask << rows
        for j in range(columns):
            if mask & (1 << j):
                neighbors[rows+j] |= 1 << i
    best = [size] * (1 << size)
    best[0] = 0
    for removed, previous in enumerate(best):
        for v in range(size):
            bit = 1 << v
            if removed & bit:
                continue
            reached = neighbors[v]
            queue = reached & removed
            while queue:
                next_bit = queue & -queue
                extra = neighbors[next_bit.bit_length() - 1] & ~reached
                reached |= extra
                queue = (queue ^ next_bit) | (extra & removed)
            exposed = (reached & ~(removed | bit)).bit_count()
            best[removed | bit] = min(best[removed | bit], max(previous, exposed))
    return best[-1]


def width_audit():
    distribution = [0] * 4
    for graph in range(1 << 9):
        missing = tuple((graph >> (3*i)) & 7 for i in range(3))
        width = minimum_width(3, 3, missing)
        distribution[width] += 1
        plan = boundary_grid_plan(3, 3, 0, missing)
        assert (plan is None) == (width > 2)
        if plan is not None:
            assert max((len(s.boundary) for s in plan.steps), default=0) == width
    clique_widths = []
    for k in (4, 5):
        rows = [(1 << a) | (1 << b) for a, b in combinations(range(k), 2)]
        width = minimum_width(len(rows), k, rows)
        assert width == k-1
        clique_widths.append(width)
    return dict(graphs_by_width=distribution, subdivision_widths_for_k4_k5=clique_widths)


def tree(n, branched):
    # Subdivide a tree on the n row vertices. One extra column leaf balances the shores.
    edges = {(i, i) for i in range(n)}
    for i in range(1, n):
        parent = (i - 1) // 2 if branched else i - 1
        edges.add((parent, i))
    return edges


def parallel_paths(paths):
    # Each pair of the four-edge paths is a cycle. All paths share the two terminals.
    edges = set()
    for i in range(paths):
        edges.update(((2*i, 0), (2*i, i+2), (2*i+1, i+2), (2*i+1, 1)))
    return edges


def check(h, w, absent, phase, seed, name, timed=False, uniform=False, encoding_seed=None):
    n, blocks, order, cells, expected, side, ref_cost = fixture(
        h, w, absent, None, phase, seed, uniform, timed, encoding_seed)
    timings = {"physical_reference": ref_cost} if timed else {}

    def run(label, action):
        if timed:
            value, timings[label] = profile(action)
            return value
        return action()

    chart = run("verify_chart", lambda: inspect_incidence(blocks, [cells[j] for j in order], absent))
    assert chart is not None
    plan = run("compile_and_price", lambda: boundary_grid_plan(*chart))
    assert plan is not None
    old = run("previous", lambda: count_products(n, blocks, max_states=CAP, grid_boundaries=False))
    result = run("default", lambda: count_products(n, blocks, max_states=CAP))
    for answer in (old, result):
        assert answer.count == (expected if answer.states_needed <= CAP else None)
    assert result.states_needed <= min(old.states_needed, plan.states)
    bias = run("count_in_chart", plan.bias)
    assert ((1 << n) - bias) // 2 == expected
    at = count_products(n, blocks, max_states=result.states_needed)
    assert at.count == expected and at.states_visited == result.states_needed
    depths = []
    for step in plan.steps:
        depths.append(1 + max((depths[i] for i in step.inputs), default=0))
    return dict(shape=[h, w], missing=len(absent), pattern=name, phase=phase, syndrome=side, seed=seed,
                encoding_seed=seed if encoding_seed is None else encoding_seed,
                physical_width=n, expected=expected, prior_steps=old.states_needed, steps=result.states_needed,
                visited=result.states_visited, route=result.route, boundary_steps=plan.states,
                message_count=len(plan.steps), width=max(len(s.boundary) for s in plan.steps),
                depth=max(depths), components=len(plan.roots), outer=plan.outer,
                peak_table_entries=plan.metrics[1], timings=timings)


def clique_reference(k, vertex_phase, edge_sign, common):
    """Count from the supplied symmetric clique on k vertices, summed by zero weight."""
    t = -3
    total = 0
    for i, signed in enumerate(binomial_signs(k, vertex_phase.bit_count())):
        # binomial_signs counts chosen one bits. The character here labels zero bits.
        sign_at_zeros = signed * (-1)**vertex_phase.bit_count()
        weight = sign_at_zeros
        for d, copies in enumerate((comb(k-i, 2), i*(k-i), comb(i, 2))):
            if copies:
                weight *= (t**(i-d) + edge_sign)**copies
        total += weight
    edges = comb(k, 2)
    if not vertex_phase and edge_sign == 1:
        total += (1 - 2*common) << (k + edges)
    occupied = edges * (k - 2)
    bias, remainder = divmod((-2)**occupied * total, 1 << (1 + k + edges))
    assert remainder == 0
    n = 3*occupied - (1 + k + edges)
    return ((1 << n) - bias) // 2


def obstruction(k, vertex_phase, edge_phase, common):
    pairs = list(combinations(range(k), 2))
    h = len(pairs)
    absent = {(j, i) for j, pair in enumerate(pairs) for i in pair}
    cells = [(j, i) for j in range(h) for i in range(k) if (j, i) not in absent]
    targets = [0] * len(cells)
    side = common | (edge_phase << 1) | (vertex_phase << (1 + h))
    checks = [(1, 1 << (1 + j), 1 << (1 + h + i)) for j, i in cells]
    n, blocks, order = encode(checks, targets, side, 7727 + k)
    chart = inspect_incidence(blocks, [cells[j] for j in order], absent)
    assert chart is not None and boundary_grid_plan(*chart) is None
    expected = physical_reference(h, k, cells, targets, side, None)
    uniform_sign = None
    if edge_phase in (0, (1 << h) - 1):
        uniform_sign = -1 if edge_phase else 1
        assert clique_reference(k, vertex_phase, uniform_sign, common) == expected
    fit = count_products(n, blocks, max_states=CAP)
    old = count_products(n, blocks, max_states=CAP, grid_boundaries=False)
    assert old == fit and fit.count == (expected if fit.states_needed <= CAP else None)
    return dict(k=k, shape=[h, k], missing=len(absent), minimum_width=k-1,
                weight_classes=k+1 if uniform_sign else None, uniform_edge_sign=uniform_sign,
                vertex_phase=vertex_phase, edge_phase=edge_phase, common=common, physical_width=n,
                expected=expected, route=fit.route, steps=fit.states_needed, visited=fit.states_visited)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = []
    for n in (6, 8, 9, 10, 11, 12, 14, 16):
        for seed, phase in ((3023, 0), (5119, 3)):
            path = tree(n, False)
            cases.append(check(n, n, path, phase, seed, "path", timed=(n, phase) == (10, 3)))
            cases.append(check(n, n, tree(n, True), phase, seed, "branching tree"))
            cases.append(check(n, n, path | {(n-1, 0)}, phase, seed, "cycle"))
    for branches in (3, 5, 8, 12):
        cases.append(check(2*branches, branches+2, parallel_paths(branches), 3, 3023, "parallel paths"))
    path = {(0, 0), (0, 1), (1, 1)}
    cycle = {(i, i) for i in range(4)} | {(i, (i+1) % 4) for i in range(4)}
    cases.append(check(8, 8, path, 2, 5119, "archived three-edge path"))
    cases.append(check(6, 6, cycle, 0, 3023, "archived eight-cycle", uniform=True))
    cases.append(check(10, 10, cycle | {(i+4, j+4) for i, j in path}, 1, 9337, "cycle and separate tree"))
    cases.append(check(8, 8, {(0, 0), (1, 1), (2, 2)}, 3, 5119, "rectangle overlap with prior route"))
    renamed = []
    for name, edges in (("branching tree", tree(11, True)), ("cycle", tree(11, False) | {(10, 0)})):
        same = [check(11, 11, edges, 3, 5119, name, encoding_seed=e) for e in (31, 47, 967, 3023, 5119)]
        assert len({(row["syndrome"], row["expected"]) for row in same}) == 1
        renamed.extend(same)
    obstructions = [obstruction(k, vertex_phase, edge_phase, bit) for k in (4, 5, 8, 12)
                    for vertex_phase, edge_phase, bit in ((0, 0, 0), ((1 << k)//3, (1 << comb(k, 2))-1, 1))]
    pairs = list(combinations(range(6), 2))
    signs = [obstruction(6, 0, (1 << pairs.index((0, 1))) | (1 << pairs.index(second)), 0)
             for second in ((0, 2), (2, 3))]
    assert signs[0]["expected"] != signs[1]["expected"]
    report = dict(cap=CAP, width_audit=width_audit(), cases=cases, reencodings=renamed, clique_subdivisions=obstructions,
                  nonuniform_clique_signs=signs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
