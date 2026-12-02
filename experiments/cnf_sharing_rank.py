"""Bound the total sharing by row components, matching whole components at equality."""
from . import cnf_anchored_sharing as prior
from . import cnf_component_choices as choices
from . import cnf_mandatory_pairs as mandatory_pairs
from . import cnf_partner_search as partners
from . import cnf_rectangle_matching as matching
from .cnf_singleton_partner_tree import component_masks

packed, options, workspace = prior.packed, prior.options, prior.workspace
FORMAT = 'cnf-sharing-rank-v1'
SLACK_FORMAT = 'cnf-slack-row-matching-v1'
MANDATORY_FORMAT = 'cnf-mandatory-pair-columns-v1'


def partition(lower, meter):
    h, w = len(lower[0]), len(lower)
    words = (h + 63) // 64
    meter.reserve((10 + 3*words)*h + 3*w + 16)
    meter.visit('scan_component_permissions', 2*h*w + h + w)
    graph, columns = [0]*h, []
    pair_count = 0
    for j, column in enumerate(lower):
        present = False
        for b, mask in enumerate(column):
            if mask:
                meter.visit('union_lower_permissions', 5 + 2*words)
                graph[b] |= mask
                pair_count += mask.bit_count()
                present = True
        if present:
            columns.append(j)
    active = 0
    # Visit in ascending order so higher-row bits added to lower rows never
    # enter the loop that turns each distinct edge into an undirected pair.
    for b, mask in enumerate(graph):
        if mask:
            active |= (1 << b) | mask
            meter.visit('index_component_neighbors', 5 + 3*words + (6 + 3*words)*mask.bit_count())
            for a in partners.indices(mask):
                graph[a] |= 1 << b
    excluded = ((1 << h) - 1) ^ active
    parts = list(component_masks(graph, meter, excluded))
    meter.visit('count_component_rank', 4 + 2*words + len(parts))
    return parts, columns, pair_count, active.bit_count() - len(parts)


def row_owners(height, rows, meter, *, scratch=0):
    meter.reserve(2*height + scratch)
    meter.visit('index_component_units', 2*height + 3*len(rows))
    owner = [-1]*height
    for i, members in enumerate(rows):
        for r in members:
            owner[r] = i
    return owner


def tight_placement(lower, links, parts, columns, meter, stats, *, binary=False, conditioned=False, early=True):
    """Every component must fit a distinct column. Links still need a witness."""
    h, w = len(lower[0]), len(lower)
    words = (h + 63) // 64
    meter.reserve(6*len(parts) + 2*w + 8)
    domains, rows = [], []
    for part in parts:
        members = tuple(partners.indices(part))
        rows.append(members)
        domain = []
        meter.reserve(6 + (9+words)*len(members))
        meter.visit('read_component_members', (6 + 2*words)*len(members))
        checks = []
        prefix = 0
        for b in members:
            if prefix:
                checks.append((b, prefix))
            prefix |= 1 << b
        for j in columns:
            for b, smaller in checks:
                meter.visit('test_whole_component', 4 + 2*words)
                if lower[j][b] & smaller != smaller:
                    break
            else:
                meter.reserve(2)
                domain.append(j)
        if not domain:
            stats['method'] = 'empty-domain'
            return 'unsat', None
        domains.append(domain)

    component = None
    if early and conditioned and len(links) >= w:
        # A dense set of links can rule out every spare column for a row.
        # Try the exact conditioned projection before speculative placements.
        component = row_owners(h,rows,meter)
        with workspace(meter):
            result = choices.condition_column(h,w,rows,domains,component,links,meter,stats,paired=conditioned == 2)
        if result is not None:
            stats['early_conditioning'] = True
            return result
    result = match_components(h, w, rows, domains, links, (), meter, stats)
    if result is not None:
        return result

    # Only a one-column domain supplies a forced assignment. Never turn
    # a tentative matching edge into an exclusion on another component.
    scratch = 18*len(links) + 4*len(parts) + 8
    if component is None:
        component = row_owners(h,rows,meter,scratch=scratch)
    else:
        meter.reserve(scratch)
    forbidden, singleton_bans = set(), set()
    for x, y in links:
        for (j,a),(k,b) in ((x,y),(y,x)):
            meter.visit('project_forced_exclusion', 10)
            i, target = component[a], component[b]
            if i >= 0 and i != target and len(domains[i]) == 1 and domains[i][0] == j:
                if target < 0:
                    singleton_bans.add((k,b))
                else:
                    forbidden.add((target,k))
    removed = 0
    for i, domain in enumerate(domains):
        meter.visit('filter_component_domain', 4*len(domain))
        meter.reserve(2*len(domain) + 2)
        domains[i] = [j for j in domain if (i,j) not in forbidden]
        removed += len(domain)-len(domains[i])
    stats.update(pruned_columns=removed, singleton_bans=len(singleton_bans))
    meter.visit('screen_pruned_domains', 2*len(domains))
    if any(not domain for domain in domains):
        stats['method'] = 'forced-exclusion'
        return 'unsat', None
    if removed or singleton_bans:
        result = match_components(h, w, rows, domains, links, singleton_bans, meter, stats)
        if result is not None:
            return result
    if binary or conditioned:
        return choices.binary_placement(h, w, rows, domains, component, links, meter, stats,
                                        conditioned=conditioned)
    return None


def assign_columns(w, domains, meter):
    owner, changes = [-1]*w, []
    meter.reserve(2*w + 4*len(domains) + 8)
    for i in range(len(domains)):
        if partners.augment(range(len(domains)), i, domains, owner, changes, meter) is not None:
            return None
    return owner


def match_components(h, w, rows, domains, links, banned, meter, stats):
    owner = assign_columns(w, domains, meter)
    if owner is None:
        stats['method'] = 'column-shortage'
        return 'unsat', None
    meter.visit('collect_matched_components', 3*w)
    groups = [(j, rows[i]) for j,i in enumerate(owner) if i >= 0]
    placement = options.slots.linked.completion(h, w, groups, banned, meter)
    if placement is None:
        return None
    for (j,a),(k,b) in links:
        meter.visit('verify_component_placement_link', 6)
        if placement[a] == j and placement[b] == k:
            stats['matching_conflict'] = True
            return None
    stats['method'] = 'component-matching'
    return 'sat', placement


def exact_packing(lower, links, columns, meter, stats):
    """Search active columns and lift the selected groups in the full matrix."""
    h,w = len(lower[0]),len(lower)
    meter.reserve(8*len(columns) + 6*len(links) + 12)
    meter.visit('compact_sharing_columns', 4*len(columns) + 6*len(links))
    index = {j:i for i,j in enumerate(columns)}
    compact = [lower[j] for j in columns]
    constraints = [((index[j],r),(index[k],s)) for (j,r),(k,s) in links if j in index and k in index]
    vertices, neighbors = prior.sharing_graph(compact, constraints, meter, stats)
    chosen = options.maximum_sharing(neighbors, meter)
    gain = chosen.bit_count()
    stats.update(maximum=gain, method='clique')
    if gain < h-w:
        return 'unsat', None
    meter.reserve(10*gain + 4)
    meter.visit('extract_compact_choices', (12 + (len(vertices)+63)//64)*gain)
    groups = {}
    for v in partners.indices(chosen):
        i, a, b = vertices[v]
        j = columns[i]
        if j not in groups:
            groups[j] = [a]
        groups[j].append(b)
    result = options.slots.linked.lift_groups(h,w,list(groups.items()),links,meter)
    if result is None:
        stats['boundary'] = 'singleton-extension'
        return 'open', None
    return result


def mandatory_placement(h, w, graph, selected, supports, links, meter, stats):
    forced = mandatory_pairs.certified_pairs(graph, selected, meter, stats)
    if not forced:
        return 'open', None
    meter.visit('index_mandatory_domains', 5*len(forced))
    if assign_columns(w, [supports[pair] for pair in forced], meter) is None:
        stats.update(method='mandatory-column-shortage')
        return 'unsat', None
    # Each one- or two-column mandatory pair is a necessary Boolean choice.
    # Wider pairs and other rows can be dropped for a negative projection.
    narrow = [pair for pair in forced if len(supports[pair]) <= 2]
    if not narrow:
        return 'open', None
    domains = [supports[pair] for pair in narrow]
    owner = row_owners(h,narrow,meter)
    clauses, _, _ = choices.binary_projection(w,domains,owner,links,meter,stats)
    model = choices.linked.solve_switches(len(narrow),clauses,meter)
    if model is None:
        stats['method'] = 'mandatory-binary-conflict'
        return 'unsat', None
    # A model is only a proposal. Lift it with all selected pairs and links.
    meter.reserve(10*len(selected) + 8)
    meter.visit('lift_mandatory_domains', 7*len(narrow) + 3*len(selected))
    fixed = {pair:[domain[0] if model.get(i+1,True) else domain[1]]
             for i,(pair,domain) in enumerate(zip(narrow,domains))}
    result = match_components(h,w,selected,[fixed.get(p,supports[p]) for p in selected],links,(),meter,stats)
    if result is not None and result[0]=='sat':
        stats['method'] = 'mandatory-column-placement'
        return result
    stats.pop('method',None)
    return 'open', None


def slack_placement(lower, links, columns, meter, stats, *, mandatory=False):
    """Bound disjoint row pairs, then try assigning one matching to physical columns."""
    h, w = len(lower[0]), len(lower)
    words = (h + 63) // 64
    supports = {}
    meter.visit('scan_pair_supports', (2*h + 1)*len(columns))
    for j in columns:
        column = lower[j]
        for b, smaller in enumerate(column):
            for a in partners.indices(smaller):
                meter.visit('check_pair_support', 10 + 5*words)
                # With c < a < b, all three edges are in this same column.
                if column[a] & smaller:
                    stats['boundary'] = 'column-triangle'
                    return 'open', None
                pair = (a,b)
                if pair not in supports:
                    meter.reserve(12)
                    supports[pair] = []
                meter.reserve(2)
                supports[pair].append(j)

    stats['distinct_pairs'] = len(supports)
    meter.reserve(48*h + 8*len(supports) + 32)
    meter.visit('build_row_matching_graph', 4*h + 8*len(supports))
    graph = matching.demand_graph(h, supports)
    selected, barrier = matching.select_pairs(graph, h-w, meter)
    if barrier is not None:
        bound = matching.matching_bound(graph, barrier, meter)
        if bound >= h-w:
            raise ValueError('Row barrier is insufficient')
        stats.update(method='row-matching-bound', row_bound=bound, barrier=barrier)
        return 'unsat', None

    meter.visit('look_up_pair_domains', 5*len(selected))
    domains = [supports[pair] for pair in selected]
    result = match_components(h, w, selected, domains, links, (), meter, stats)
    if result is not None and result[0] == 'sat':
        stats['method'] = 'row-matching-placement'
        return result
    # Failure to lift this selection leaves other row or column matchings possible.
    stats['boundary'] = 'selected-pair-columns' if result is not None else 'selected-pair-links'
    stats.pop('method', None)
    if mandatory:
        result = mandatory_placement(h,w,graph,selected,supports,links,meter,stats)
        if result[0] != 'open':
            stats['initial_boundary'] = stats.pop('boundary')
        return result
    return 'open', None


def packing(lower, links, meter, stats, *, binary=False, conditioned=False, slack=False, mandatory=False):
    h,w = len(lower[0]),len(lower)
    with workspace(meter):
        parts, columns, pair_count, rank = partition(lower, meter)
        stats.update(rank=rank, required=h-w, pairs=pair_count, components=len(parts))
        if rank < h-w:
            stats['method'] = 'component-bound'
            return 'unsat', None
        result = None
        if rank == h-w:
            with workspace(meter):
                result = tight_placement(lower,links,parts,columns,meter,stats,binary=binary,conditioned=conditioned)
            if result is not None and result[1] is not None:
                meter.reserve(h + 3)
        if result is None:
            if pair_count <= options.MAX_OPTIONS:
                result = exact_packing(lower,links,columns,meter,stats)
            elif (slack or mandatory) and rank > h-w:
                result = slack_placement(lower,links,columns,meter,stats,mandatory=mandatory)
            else:
                stats['boundary'] = 'vertex-limit'
                return 'open', None
    if result[1] is not None:
        meter.reserve(h+3)
    return result


def classify(source, proof, meter, stats=None):
    formats = (FORMAT, choices.FORMAT, choices.CONDITIONED_FORMAT, choices.PAIRED_FORMAT, SLACK_FORMAT, MANDATORY_FORMAT)
    if type(proof) is not dict or set(proof) != {'matrix','format'} or proof['format'] not in formats:
        raise ValueError('Invalid component certificate')
    lower,links = options.slots.relations(source,proof['matrix'],meter)
    fmt = proof['format']
    depth = 2 if fmt in (choices.PAIRED_FORMAT, SLACK_FORMAT, MANDATORY_FORMAT) else fmt==choices.CONDITIONED_FORMAT
    return packing(lower,links,meter,{} if stats is None else stats,binary=fmt==choices.FORMAT,
                   conditioned=depth,slack=fmt==SLACK_FORMAT,mandatory=fmt==MANDATORY_FORMAT)


def probe(catalog, source, limits, *, binary=False, conditioned=False, paired=False, slack=False, mandatory=False):
    try:
        meter = packed.Meter(history=catalog.words, limits=limits)
    except packed.LimitReached as stop:
        return dict(verdict='open', stop=stop.resource, required_resource=stop.required,
                    work=0, peak=catalog.words if catalog.words <= limits.storage else 0), None
    stats, cert = dict(verdict='open'), None
    try:
        if type(source) not in (tuple,list) or not source:
            raise ValueError('Missing source')
        matrix, lower, links = prior.bind(catalog, source, meter)
        links, moves = options.prior.repair(lower,links,meter)
        stats['bound_input_work'] = meter.work
        verdict, placement = packing(lower,links,meter,stats,binary=binary,
                                    conditioned=2 if paired or slack or mandatory else conditioned,
                                    slack=slack,mandatory=mandatory)
        if verdict != 'open':
            for r,cycle in moves:
                with workspace(meter):
                    meter.reserve(len(cycle)+2)
                    meter.visit('retain_repaired_matrix',5+5*len(cycle))
                    cells = [matrix[r][j] for j in cycle]
                    for i,j in enumerate(cycle):
                        matrix[r][j] = cells[i-1]
            stats.update(verdict=verdict,repairs=moves)
            format_id = choices.FORMAT if binary else FORMAT
            if conditioned:
                format_id = choices.CONDITIONED_FORMAT
            if paired or slack:
                format_id = SLACK_FORMAT if slack else choices.PAIRED_FORMAT
            if mandatory:
                format_id = MANDATORY_FORMAT
            cert = dict(format=format_id,matrix=matrix),placement
    except packed.LimitReached as stop:
        stats.update(stop=stop.resource,required_resource=stop.required)
    except ValueError:
        stats['rejected'] = True
    return dict(stats,work=meter.work,peak=meter.peak),cert
