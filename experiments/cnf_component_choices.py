"""Project intact sharing components onto at most two eligible columns each."""
from . import cnf_linked_columns as linked

FORMAT = 'cnf-binary-component-columns-v1'


def binary_placement(height, width, rows, domains, component, links, meter, stats):
    """Called only at tight rank, with nonempty, soundly pruned group domains."""
    meter.visit('screen_binary_domains', 2 * len(domains))
    if any(len(domain) > 2 for domain in domains):
        stats['choice_boundary'] = 'wider-domain'
        return None

    clauses = set()
    def forbid(left, right):
        meter.visit('encode_component_conflict', 8)
        if left == -right:
            return
        clause = (-left,) if left == right else tuple(sorted((-left, -right)))
        if clause not in clauses:
            meter.reserve(6)
            clauses.add(clause)

    by_column = [[] for _ in range(width)]
    conditions = {}
    meter.reserve(4 * width + 4)
    for i, domain in enumerate(domains):
        value = i + 1
        if len(domain) == 1:
            forbid(-value, -value)
        for index, col in enumerate(domain):
            meter.reserve(10)
            meter.visit('index_component_choice', 10)
            # True chooses the first column. A one-column group is a unit.
            literal = value if index == 0 else -value
            conditions[i, col] = literal
            for other in by_column[col]:
                forbid(other, literal)
            by_column[col].append(literal)
    stats['column_collisions'] = sum(len(ids)*(len(ids)-1)//2 for ids in by_column)
    meter.visit('count_column_collisions', 4 * width)
    for (j,a), (k,b) in links:
        meter.visit('project_component_link', 9)
        left = conditions.get((component[a], j))
        right = conditions.get((component[b], k))
        if left is not None and right is not None:
            forbid(left, right)

    stats.update(choice_variables=len(domains), choice_clauses=len(clauses))
    model = linked.solve_switches(len(domains), clauses, meter)
    if model is None:
        stats['method'] = 'binary-components'
        return 'unsat', None

    meter.reserve(8 * len(rows) + 10 * len(links) + 8)
    meter.visit('decode_component_choices', 8 * len(rows))
    chosen = [domain[0] if model.get(i+1, True) else domain[1] for i,domain in enumerate(domains)]
    groups = list(zip(chosen, rows))
    banned = set()
    for x,y in links:
        for (j,a),(k,b) in ((x,y),(y,x)):
            meter.visit('restrict_singleton_after_choices', 7)
            owner = component[a]
            if owner >= 0 and chosen[owner] == j and component[b] < 0:
                banned.add((k,b))
    placement = linked.completion(height, width, groups, banned, meter)
    if placement is not None:
        for (j,a),(k,b) in links:
            meter.visit('check_binary_placement_link', 6)
            if placement[a] == j and placement[b] == k:
                break
        else:
            stats['method'] = 'binary-components'
            return 'sat', placement
    # A different group model or singleton assignment may still extend.
    stats['choice_boundary'] = 'singleton-extension'
    return None
