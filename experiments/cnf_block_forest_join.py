"""Exact one-bit messages on pendant blocks and two-port tables on the remaining core."""
from collections import defaultdict, deque
from functools import partial
from itertools import product

from experiments.cnf_affine_overlap import pin, point
from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_binary_block_join import partition_blocks, solve_outer
from experiments.cnf_binary_block_projection import projected_block_join
from experiments.cnf_horn_boundary_hull import block_flips, pinned_model
from experiments.cnf_repairable_binary_core import recover_binary
from experiments.cnf_residual_dag import normalize
from experiments.verify_partial_plan_models import checked_model


def binary_model(block, work, pins):
    clauses = block + tuple((l,) for l in pins)
    return checked_model(clauses, solve_outer(clauses, work), work)


def affine_model(block, basis, variables, inconsistent, work, pins):
    if inconsistent:
        return None
    clauses = block + tuple((l,) for l in pins)
    # pin() makes its arguments false. Reuse the checked basis for every row.
    restricted = pin(basis, (-l for l in pins), work)
    if restricted is None:
        # Replay against original clauses and unit assumptions, without the cached basis.
        unique = tuple(sorted(set(clauses)))
        cert = extract_affine(unique, work)
        if not check_affine(unique, cert, work)['inconsistent']:
            raise ValueError('Inconsistent affine pins failed independent replay')
        work['affine_pin_conflicts_replayed'] += 1
        return None
    bits = point(restricted, work)
    model = {v: bool(bits & (1 << (v-1))) for v in variables}
    return checked_model(clauses, model, work)


def local_solver(block, work):
    if all(len(c) <= 2 for c in block):
        work['binary_blocks'] += 1
        return partial(binary_model, block, work)
    flips = block_flips(block, work)
    if flips is not None:
        work['horn_blocks'] += 1
        return partial(pinned_model, block, flips, work=work)
    cert = extract_affine(block, work)
    checked = check_affine(block, cert, work)
    if checked['pure']:
        work['affine_blocks'] += 1
        basis = {row['mask'] & -row['mask']: (row['mask'], row['rhs'])
                 for row in cert['reductions'] if row['mask']}
        variables = {abs(l) for c in block for l in c}
        return partial(affine_model, block, basis, variables, checked['inconsistent'], work)
    work['unsupported_blocks'] += 1
    return None


def peel_graph(owner, count, bridges, work):
    # One edge per unordered pair of physical endpoints, including equivalences.
    bundles = defaultdict(list)
    for a,b in bridges:
        bundles[tuple(sorted((abs(a), abs(b))))].append((a,b))
    adjacent = [set() for _ in range(count)]
    for edge in bundles:
        a,b = edge
        adjacent[owner[a]].add(edge)
        adjacent[owner[b]].add(edge)
    work['endpoint_pairs'] += len(bundles)
    queue = deque(i for i,edges in enumerate(adjacent) if len(edges) <= 1)
    removed = set()
    order = []
    heights = [0]*count
    while queue:
        child = queue.popleft()
        if child in removed:
            continue
        removed.add(child)
        work['peel_height'] = max(work['peel_height'], heights[child])
        if not adjacent[child]:
            order.append((child, None))
            continue
        edge = adjacent[child].pop()
        a,b = edge if owner[edge[0]] == child else edge[::-1]
        parent = owner[b]
        adjacent[parent].remove(edge)
        heights[parent] = max(heights[parent], heights[child]+1)
        work['peel_height'] = max(work['peel_height'], heights[parent])
        order.append((child, (a, b, parent, bundles[edge])))
        if len(adjacent[parent]) == 1:
            queue.append(parent)
    core = {}
    for i,edges in enumerate(adjacent):
        if i not in removed:
            core[i] = tuple(sorted({v for edge in edges for v in edge if owner[v] == i}))
    core_bridges = [c for edge,cs in bundles.items() if owner[edge[0]] in core and owner[edge[1]] in core
                    for c in cs]
    # Both ends in the core implies this edge was never peeled.
    work['core_blocks'] += len(core)
    work['core_endpoint_pairs'] += sum(len(adjacent[i]) for i in core)//2
    work['peak_core_ports'] = max(work['peak_core_ports'], max(map(len, core.values()), default=0))
    return order, core, core_bridges


def local_rows(block, ports, pins, work):
    solver = local_solver(tuple(block), work)
    if solver is None:
        return None
    rows = {}
    for bits in product((False, True), repeat=len(ports)):
        local_pins = [*pins, *(v if bit else -v for v,bit in zip(ports,bits))]
        work['local_queries'] += 1
        work['query_pin_literals'] += len(local_pins)
        model = solver(local_pins)
        if model is not None:
            rows[bits] = model
            work['feasible_local_rows'] += 1
    return rows


def bridge_message_join(raw, work, *, core_width=2):
    """Decide supported blocks on forests or a core with up to two ports per block."""
    if core_width not in (0, 2):
        raise ValueError('Choose forest-only (0) or the exact binary core (2)')
    raw = tuple(map(tuple, raw))
    cnf, labels = normalize(raw, work)
    if not cnf:
        return True, checked_model(raw, {}, work)
    if cnf == ((),):
        return False, None
    owner, groups, internal, _, bridges = partition_blocks(cnf, labels, work)
    order, core, outer = peel_graph(owner, len(groups), bridges, work)
    if any(len(ports) > core_width for ports in core.values()):
        work['core_width_declines'] += 1
        return None, None

    forced = [set() for _ in groups]
    stack = []
    assignment = {}
    for child, link in order:
        ports = (link[0],) if link else ()
        rows = local_rows(internal[child], ports, sorted(forced[child]), work)
        if rows is None:
            return None, None
        if not rows:
            return False, None
        if link is None:
            assignment.update(rows[()])
            continue
        a, b, parent, clauses = link
        choices = {}
        for parent_value in (False, True):
            for (child_value,), model in rows.items():
                values = {a:child_value, b:parent_value}
                work['message_clause_checks'] += len(clauses)
                if all(any(values[abs(l)] == (l > 0) for l in c) for c in clauses):
                    choices[parent_value] = model
                    break
        if not choices:
            return False, None
        if len(choices) == 1:
            forced[parent].add(b if True in choices else -b)
        work['messages'] += 1
        work['message_values'] += len(choices)
        # Both parent values can point to the same child's model.
        saved = {id(model): model for model in choices.values()}
        work['stored_witness_slots'] += sum(map(len, saved.values()))
        stack.append((b, choices))

    tables = []
    for i, ports in core.items():
        rows = local_rows(internal[i], ports, sorted(forced[i]), work)
        if rows is None:
            return None, None
        if not rows:
            return False, None
        for bits in product((False, True), repeat=len(ports)):
            if bits not in rows:
                outer.append(tuple(-v if bit else v for v,bit in zip(ports,bits)))
        tables.append((ports, rows))
        work['core_table_rows'] += len(rows)
        work['stored_witness_slots'] += sum(map(len, rows.values()))

    work['outer_clauses'] += len(outer)
    solution = solve_outer(outer, work)
    if solution is None:
        return False, None
    for ports, rows in tables:
        assignment.update(rows[tuple(solution.get(v, False) for v in ports)])
    for b, choices in reversed(stack):
        assignment.update(choices[assignment.get(b, False)])
    original = {v: assignment.get(i, False) for i,v in enumerate(labels, 1)}
    return True, checked_model(raw, original, work)


def bridge_portfolio(raw, work):
    """Keep earlier decisions on inputs outside the exact message route."""
    raw = tuple(map(tuple, raw))
    answer, model = bridge_message_join(raw, work)
    if answer is not None:
        return answer, model
    work['previous_router_calls'] += 1
    return projected_block_join(raw, work, recovery=recover_binary, horn_hulls=True)
