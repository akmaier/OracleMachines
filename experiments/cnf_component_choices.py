"""Project intact sharing components onto at most two eligible columns each."""
from . import cnf_linked_columns as linked

FORMAT = 'cnf-binary-component-columns-v1'
CONDITIONED_FORMAT = 'cnf-conditioned-component-columns-v1'
PAIRED_FORMAT = 'cnf-paired-component-columns-v1'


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
            return condition_column(height, width, rows, domains, component, links, meter, stats,
                                    paired=conditioned == 2)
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
        return condition_column(height, width, rows, domains, component, links, meter, stats, projection,
                                paired=conditioned == 2)
    return None


def condition_column(height, width, rows, domains, component, links, meter, stats, projection=None, *, reuse=True,
                     paired=False):
    """Fix one exceptional component. Every remaining link must be represented."""
    meter.reserve(6*height + 2*len(domains) + 8)
    meter.visit('find_column_exception', 3*len(domains) + 8*len(links))
    wide = [i for i,domain in enumerate(domains) if len(domain) > 2]
    isolated = {r for link in links for _,r in link if component[r] < 0}
    if paired and len(wide) + len(isolated) == 2:
        return paired_placement(height,width,rows,domains,component,links,wide,isolated,meter,stats,projection)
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
            model = solve_residual(base,denied,len(domains)-len(wide),meter,stats)
            if model is not None:
                placement = lift_residual(height,width,rows,domains,[(j,members)],links,model,meter)
                stats['method'] = 'conditioned-column'
                return 'sat', placement
        if reuse:
            meter.visit('retain_conditional_conflict', 4 + len(denied))
            meter.reserve(6 + 4*len(denied))
            rejected.add(key)
    stats['method'] = 'conditioned-column'
    return 'unsat', None


def solve_residual(base,denied,count,meter,stats):
    meter.reserve(6*(len(base)+len(denied)) + 4)
    meter.visit('assemble_conditional_units', 3*len(base) + 5*len(denied))
    clauses = base.union((-literal,) for literal in denied)
    stats['residual_solves'] += 1
    return linked.solve_switches(count, clauses, meter)


def lift_residual(height,width,rows,domains,groups,links,model,meter):
    meter.reserve(8*len(rows) + 8)
    meter.visit('lift_conditional_columns', 8*len(rows) + 8)
    groups.extend((domain[0] if model.get(i+1, True) else domain[1], rows[i])
                  for i,domain in enumerate(domains) if domain)
    placement = linked.completion(height,width,groups,(),meter)
    for (left,a),(right,b) in links:
        meter.visit('verify_conditional_placement', 6)
        if placement[a] == left and placement[b] == right:
            raise ValueError('Conditional model violates a signed link')
    return placement


def column_classes(candidates, by_column, incident, conditions, base, words, meter, grouped):
    """Keep the physical columns for each viable set of forbidden binary literals."""
    denied = {}
    for j in candidates:
        meter.reserve(8 + 4*len(by_column[j]))
        meter.visit('index_pair_occupants', 4 + 3*len(by_column[j]))
        denied[j] = set(by_column[j])
    for j,other,k in incident:
        meter.visit('project_pair_link', 6)
        literal = conditions.get((other,k))
        if j in denied and literal is not None:
            denied[j].add(literal)

    viable,masks,physical = {},{},[]
    for j,restrictions in denied.items():
        meter.visit('index_column_signature', 7 + 3*len(restrictions))
        key = frozenset(restrictions)
        if key not in viable:
            meter.reserve(8 + 4*len(key) + words)
            meter.visit('screen_pair_class', 3 + 4*len(key))
            viable[key] = not any(-lit in key or (lit,) in base for lit in key)
        if not viable[key]:
            continue
        if grouped:
            meter.visit('merge_equivalent_column', 3 + 2*words)
            masks[key] = masks.get(key,0) | (1 << j)
        else:
            # Price direct enumeration with the same unit pruning and cache.
            meter.reserve(4 + words)
            meter.visit('retain_physical_column', 2 + words)
            physical.append((key,1 << j))
    if grouped:
        meter.reserve(6*len(masks))
        meter.visit('collect_column_classes', 2*len(masks))
        return list(masks.items()),len(viable)
    return physical,len(viable)


def legal_pair(left_mask,right_mask,blocked,words,meter,stats):
    while left_mask:
        meter.visit('find_legal_column_pair', 8 + 5*words)
        stats['physical_mask_checks'] += 1
        bit = left_mask & -left_mask
        j = bit.bit_length()-1
        available = right_mask & ~blocked[j]
        if available:
            return j,(available & -available).bit_length()-1
        left_mask ^= bit
    return None


def paired_placement(height,width,rows,domains,component,links,wide,isolated,meter,stats,projection=None,*,grouped=True):
    """Exactly two exceptional components, each required to occupy one column."""
    words = (width+63)//64
    meter.reserve(3*height + (7+words)*width + 12*len(links) + 2*len(domains) + 30)
    meter.visit('index_two_exceptions', 3*height + (3+words)*width + 3*len(domains))
    members = [rows[i] for i in wide] + [(r,) for r in sorted(isolated)]
    candidates = [domains[i] for i in wide] + [range(width) for _ in isolated]
    domains = domains.copy()
    for i in wide:
        domains[i] = ()
    side = [-1]*height
    for index,group in enumerate(members):
        for r in group:
            side[r] = index

    # Diagonal pairs collide. Every signed exclusion between the two pivots
    # sets one additional bit, even when several row pairs exclude the same pair.
    blocked = [1 << j for j in range(width)]
    incident,internal = [[],[]],[]
    for (j,a),(k,b) in links:
        meter.visit('route_pair_link', 10)
        left,right = side[a],side[b]
        if left > right:
            j,a,k,b = k,b,j,a
            left,right = right,left
        if right < 0:
            internal.append(((j,a),(k,b)))
        elif left < 0:
            incident[right].append((k,component[a],j))
        elif left != right:
            meter.visit('block_physical_pair', 3 + 2*words)
            blocked[j] |= 1 << k
        # A cross-column link internal to one intact pivot cannot fire.
    if projection is None:
        projection = binary_projection(width,domains,component,internal,meter,stats)
    base,conditions,by_column = projection
    count = len(domains)-len(wide)
    classes,totals = [],[]
    for cols,edges in zip(candidates,incident):
        viable,total = column_classes(cols,by_column,edges,conditions,base,words,meter,grouped)
        classes.append(viable)
        totals.append(total)
    stats.update(method='paired-columns',choice_variables=count,physical_pairs=len(candidates[0])*len(candidates[1]),
                 signature_pairs=totals[0]*totals[1],viable_pairs=len(classes[0])*len(classes[1]),
                 tested_pairs=0,blocked_pairs=0,physical_mask_checks=0,unit_conflicts=0,
                 residual_solves=0,reused_conflicts=0)
    rejected = set()
    for left,left_mask in classes[0]:
        for right,right_mask in classes[1]:
            stats['tested_pairs'] += 1
            pair = legal_pair(left_mask,right_mask,blocked,words,meter,stats)
            if pair is None:
                stats['blocked_pairs'] += 1
                continue
            with linked.workspace(meter):
                meter.reserve(6 + 4*(len(left)+len(right)))
                meter.visit('combine_pair_units', 6 + 4*(len(left)+len(right)))
                if any(-lit in right for lit in left):
                    stats['unit_conflicts'] += 1
                    continue
                denied = left | right
                if denied in rejected:
                    stats['reused_conflicts'] += 1
                    continue
                model = solve_residual(base,denied,count,meter,stats)
                if model is not None:
                    groups = list(zip(pair,members))
                    return 'sat',lift_residual(height,width,rows,domains,groups,links,model,meter)
            meter.reserve(6 + 4*len(denied))
            meter.visit('retain_pair_conflict', 4 + len(denied))
            rejected.add(denied)
    return 'unsat',None
