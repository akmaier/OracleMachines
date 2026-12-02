"""Project intact sharing components onto at most two eligible columns each."""
from . import cnf_linked_columns as linked

FORMAT = 'cnf-binary-component-columns-v1'
CONDITIONED_FORMAT = 'cnf-conditioned-component-columns-v1'


def binary_projection(width, domains, component, links, meter, stats):
    """An empty domain here marks the pivot, whose column is handled separately."""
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
    return clauses, conditions, by_column


def binary_placement(height, width, rows, domains, component, links, meter, stats, *, conditioned=False):
    """Called only at tight rank, with nonempty, soundly pruned group domains."""
    meter.visit('screen_binary_domains', 2 * len(domains))
    if any(len(domain) > 2 for domain in domains):
        stats['choice_boundary'] = 'wider-domain'
        if conditioned:
            return condition_column(height, width, rows, domains, component, links, meter, stats)
        return None

    projection = binary_projection(width, domains, component, links, meter, stats)
    clauses, _, _ = projection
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
    if conditioned:
        return condition_column(height, width, rows, domains, component, links, meter, stats, projection)
    return None


def condition_column(height, width, rows, domains, component, links, meter, stats, projection=None, *, reuse=True):
    """Fix one exceptional component. Every remaining link must be represented."""
    meter.reserve(6*height + 2*len(domains) + 8)
    meter.visit('find_column_exception', 3*len(domains) + 8*len(links))
    wide = [i for i,domain in enumerate(domains) if len(domain) > 2]
    isolated = {r for link in links for _,r in link if component[r] < 0}
    if len(wide) + len(isolated) != 1:
        stats['column_boundary'] = 'multiple-exceptions' if wide or isolated else 'no-exception'
        return None

    if wide:
        pivot = wide[0]
        members, candidates = rows[pivot], domains[pivot]
        domains = domains.copy()
        domains[pivot] = ()
    else:
        members, candidates = tuple(isolated), range(width)
    meter.reserve(8*width + 4*len(members) + 6*len(links) + 8)
    meter.visit('index_conditional_columns', 5*width + 3*len(members))
    pivot_rows = set(members)
    if projection is None:
        meter.visit('select_invariant_links', 5*len(links))
        internal = [link for link in links if link[0][1] not in pivot_rows and link[1][1] not in pivot_rows]
        projection = binary_projection(width, domains, component, internal, meter, stats)
    stats['choice_variables'] = len(domains)-len(wide)
    base, conditions, by_column = projection
    # Choosing column j forbids both its other occupants and signed endpoints
    # linked to a pivot row in j. Remaining constraints are shared by all branches.
    forbidden = {}
    for j in candidates:
        meter.reserve(3*len(by_column[j]) + 6)
        meter.visit('index_conditional_occupants', 4 + 3*len(by_column[j]))
        forbidden[j] = set(by_column[j])
    for (j,a),(k,b) in links:
        meter.visit('index_conditional_link', 10)
        if a not in pivot_rows:
            if b not in pivot_rows:
                continue
            j,a,k,b = k,b,j,a
        if j in forbidden:
            literal = conditions.get((component[b], k))
            if literal is not None:
                forbidden[j].add(literal)

    stats.update(pivot_kind='group' if wide else 'isolated-row', pivot_columns=len(candidates),
                 tested_columns=0, reused_conflicts=0, unit_conflicts=0, residual_solves=0,
                 shared_clauses=len(base))
    rejected = set()
    for j in candidates:
        stats['tested_columns'] += 1
        denied = forbidden[j]
        meter.visit('check_conditional_units', 3 + 4*len(denied))
        if any(-literal in denied or (literal,) in base for literal in denied):
            stats['unit_conflicts'] += 1
            continue
        with linked.workspace(meter):
            if reuse:
                meter.visit('compare_conditional_units', 4 + 3*len(denied))
                meter.reserve(6 + 4*len(denied))
                key = frozenset(denied)
                if key in rejected:
                    stats['reused_conflicts'] += 1
                    continue
            meter.reserve(6*(len(base)+len(denied)) + 4)
            meter.visit('assemble_conditional_units', 3*len(base) + 5*len(denied))
            clauses = base.union((-literal,) for literal in denied)
            stats['residual_solves'] += 1
            model = linked.solve_switches(len(domains)-len(wide), clauses, meter)
            if model is not None:
                meter.reserve(8*len(rows) + 8)
                meter.visit('lift_conditional_columns', 8*len(rows) + 8)
                groups = [(j, members)]
                groups.extend((domain[0] if model.get(i+1, True) else domain[1], rows[i])
                              for i,domain in enumerate(domains) if domain)
                placement = linked.completion(height, width, groups, (), meter)
                for (left,a),(right,b) in links:
                    meter.visit('verify_conditional_placement', 6)
                    if placement[a] == left and placement[b] == right:
                        raise ValueError('Conditional model violates a signed link')
                stats['method'] = 'conditioned-column'
                return 'sat', placement
        if reuse:
            meter.visit('retain_conditional_conflict', 4 + len(denied))
            meter.reserve(6 + 4*len(denied))
            rejected.add(key)
    stats['method'] = 'conditioned-column'
    return 'unsat', None
