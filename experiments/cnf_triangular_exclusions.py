"""Bind a dense signed rectangle using one triangular exclusion mask per cell."""
from experiments import cnf_bridge_messages as previous

base, matching = previous.base, previous.matching
pairs = base.pairs
CUBE = 'cnf-signed-covering-assignment-v1'


def demand_rows(source, meter):
    """Index the wide demands and retain exclusions shortened by normalization."""
    demands, shortened = set(), []
    width = None
    for raw in source:
        if type(raw) not in (tuple,list):
            raise ValueError('Invalid clause')
        meter.visit('scan_demands')
        if len(raw) == 2:
            continue
        meter.visit('normalize_demand', (4 + len(raw).bit_length()) * len(raw))
        if any(type(v) is not int or v == 0 for v in raw):
            raise ValueError('Invalid literal')
        with base.prior.cut.scratch(meter, 4*len(raw)+2):
            items = set(raw)
            tautology = any(-v in items for v in items)
            row = tuple(sorted(items))
        if tautology:
            continue
        if len(row) == 2:
            shortened.append(row)
            meter.reserve(3)
        elif len(row) < 3 or (width is not None and len(row) != width):
            return None
        elif row not in demands:
            width = len(row)
            demands.add(row)
            meter.reserve(3+width)
    if len(demands) >= 3:
        return sorted(demands), shortened


def layout(source, meter, *, reuse=True):
    """Merge smaller components into larger ones and record only the lower triangle."""
    found = demand_rows(source, meter)
    if found is None:
        return None
    demands, shortened = found
    height, width = len(demands), len(demands[0])
    words = (height+63)//64
    count = height*width
    meter.reserve((18+words)*count + (6+words)*height)
    meter.visit('index_demands', count*(3+height.bit_length()))
    literals = [v for row in demands for v in row]
    if len({abs(v) for v in literals}) != count:
        return None
    address = {-v:i for i,v in enumerate(literals)}
    owner = list(range(count))
    members = [[i] for i in owner]
    lower = [0]*count
    bits = [1 << r for r in range(height)]
    row_bit = [bits[i//width] for i in owner]
    meter.visit('initialize_triangle', (7+words)*count)

    def bind(x, y):
        # Two dictionary reads, orientation, component identity, and one mask update.
        meter.visit('index_triangle_edge', 11+words)
        if type(x) is not int or type(y) is not int or not x or not y:
            raise ValueError('Invalid literal')
        if x == -y:
            return True
        a, b = address.get(x), address.get(y)
        if a is None or b is None or a == b:
            return False
        if a < b:
            a,b = b,a
        lower[a] |= row_bit[b]
        left, right = owner[a], owner[b]
        if left != right:
            if len(members[left]) < len(members[right]):
                left, right = right, left
            moved = members[right]
            if len(members[left])+len(moved) > height:
                return False
            meter.visit('merge_column_members', 7+3*len(moved))
            for cell in moved:
                owner[cell] = left
            members[left].extend(moved)
            members[right] = []
        return True

    for raw in source:
        if len(raw) == 2 and not bind(*raw):
            return None
    for row in shortened:
        if not bind(*row):
            return None

    # A component identifies at most one column. If exactly one column is
    # disconnected, its membership follows from the one-cell-per-demand rule.
    groups = {}
    for i, leader in enumerate(owner):
        groups.setdefault(leader, []).append(i)
    ordered = list(groups.values())
    disconnected = len(ordered) != width
    if disconnected:
        full = [rows for rows in ordered if len(rows) == height]
        if len(full) != width-1:
            return None
        rest = sorted(i for rows in ordered if len(rows) != height for i in rows)
        meter.visit('recover_disconnected_column', count+len(rest)*(1+height.bit_length()))
        ordered = full+[rest]
    if any(len(col)!=height or any(i//width!=r for r,i in enumerate(col)) for col in ordered):
        return None

    mask = (1 << height)-1
    graphs, supports, templates = [], [], {}
    meter.reserve(3*width)
    for col in ordered:
        if reuse:
            with matching.cells.workspace(meter):
                meter.reserve(2+height)
                key = tuple(lower[i] for i in col)
                meter.visit('compare_column_template', (4+2*words)*height)
                template = templates.get(key)
            if template is not None:
                graph,rows = template
                graphs.append(graph)
                supports.append(rows)
                meter.visit('reused_column_template')
                continue
            meter.reserve(height+5)
        meter.reserve((4+words)*height)
        meter.visit('constructed_column_template')
        # Start each later row with its measured lower triangle. For the upper
        # triangle assume exclusion from dense rows and permission from sparse
        # rows, then transpose only the exceptions to those defaults.
        dense = sum(1 << r for r,i in enumerate(col) if 2*lower[i].bit_count()>r)
        graph = [lower[i] | (dense & ~((1 << (r+1))-1)) for r,i in enumerate(col)]
        for r,i in enumerate(col):
            delta = lower[i] ^ ((1 << r)-1) if dense & row_bit[i] else lower[i]
            meter.visit('transpose_triangle', 7+5*words+(4+words)*delta.bit_count())
            for s in base.indices(delta):
                graph[s] ^= row_bit[i]
        graphs.append(graph)
        rows = [r for r,adj in enumerate(graph) if adj | (1 << r) != mask]
        supports.append(rows)
        if reuse:
            templates[key] = graph,rows
    matrix = [[literals[i] for i in row] for row in zip(*ordered)]
    meter.visit('finish_triangle', (7+words)*count)
    return matrix, graphs, supports, disconnected


def emit_model(matrix, chosen, meter):
    # The placement constructor already gives one consistent truth value per cell.
    # A variable occurring only in a discarded tautology needs no specified value.
    count = len(matrix)*len(matrix[0])
    meter.reserve(14*count+8)
    meter.visit('indexed_model', (9+count.bit_length())*count)
    model = pairs.stars.shared_model(matrix, chosen.keys(), chosen)
    return dict(format=CUBE, literals=[v if value else -v for v,value in zip(model['names'],model['values'])])


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==CUBE:
        return 4+len(proof['literals'])
    return previous.evidence_words(proof)


def check_cube(source,proof,meter):
    """Each non-tautological clause needs one assigned true literal."""
    if (type(source) not in (tuple,list) or set(proof)!={'format','literals'}
            or type(proof['literals']) is not list):
        raise ValueError('Malformed covering assignment')
    true = set()
    last = 0
    meter.reserve(4*len(proof['literals'])+4)
    meter.visit('bind_cube_literals',5*len(proof['literals']))
    for lit in proof['literals']:
        if type(lit) is not int or abs(lit)<=last:
            raise ValueError('Repeated, unordered or invalid assignment literal')
        true.add(lit)
        last = abs(lit)
    for raw in source:
        if type(raw) not in (tuple,list):
            raise ValueError('Invalid clause')
        meter.visit('scan_cube_clause',2+len(raw))
        if len(raw)==2:
            x,y = raw
            if type(x) is not int or type(y) is not int or not x or not y:
                raise ValueError('Invalid literal')
            meter.visit('cube_lookup')
            if x in true:
                continue
            meter.visit('cube_lookup',2)
            if y in true or x==-y:
                continue
        else:
            if any(type(v) is not int or not v for v in raw):
                raise ValueError('Invalid literal')
            for lit in raw:
                meter.visit('cube_lookup')
                if lit in true:
                    break
            else:
                with base.prior.cut.scratch(meter,4*len(raw)+2):
                    meter.visit('cube_tautology',3*len(raw))
                    items = set(raw)
                    if not any(-v in items for v in items):
                        raise ValueError('Uncovered source clause')
            continue
        raise ValueError('Uncovered source clause')


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==CUBE:
        with matching.cells.workspace(meter):
            check_cube(source,proof,meter)
        return 'sat'
    return previous.check(source,proof,meter,depth)


def nested_matching(domains, needed, width, meter):
    """For nested domains the maximum unmatched count is the largest prefix shortage."""
    classes = {}
    words = (width+63)//64
    for pair,mask in domains.items():
        classes.setdefault(mask,[]).append(pair)
    meter.reserve(8*len(classes)+3*len(domains))
    meter.visit('group_nested_domains',(4+words)*len(domains)+(2+len(classes).bit_length())*len(classes))
    ordered = sorted(classes,key=int.bit_count)
    prev = prefix = worst = cut = 0
    for mask in ordered:
        meter.visit('test_nested_prefix',6+3*words)
        if prev & ~mask:
            return None
        prefix += len(classes[mask])
        shortage = prefix-mask.bit_count()
        if shortage>worst:
            worst,cut = shortage,mask
        prev = mask
    meter.visit('nested_domain_classes',len(ordered))
    if len(domains)-worst < needed:
        outside = {p for p,mask in domains.items() if mask & ~cut}
        meter.visit('expand_nested_cover',(3+words)*len(domains)+width)
        return None,(outside,set(base.indices(cut)))
    chosen,used = {},0
    for mask in ordered:
        free = mask & ~used
        for pair in classes[mask]:
            if not free or len(chosen)>=needed:
                break
            bit = free & -free
            chosen[pair] = bit.bit_length()-1
            free ^= bit
            used |= bit
            meter.visit('expand_nested_matching',5+3*words)
    return chosen,None


def pair_evidence(matrix, graphs, supports, meter, nested):
    height, width = len(matrix), len(graphs)
    everything = (1 << height)-1
    words = (height+63)//64
    # Graph objects are shared only after exact comparison of their triangles.
    profiles = {}
    for j,graph in enumerate(graphs):
        key = id(graph)
        profiles[key] = profiles.get(key,0) | (1 << j)
    meter.reserve(6*len(profiles)+8*height)
    meter.visit('group_column_profiles',(4+(width+63)//64)*width)
    partner = [-1]*height
    domains = {}
    for columns in profiles.values():
        j = (columns & -columns).bit_length()-1
        graph = graphs[j]
        for v in supports[j]:
            partners = everything ^ (graph[v] | (1 << v))
            meter.visit('screen_indexed_pair', 6+3*words)
            if partners.bit_count()!=1:
                return None
            other = partners.bit_length()-1
            if partner[v] not in (-1,other):
                return None
            partner[v] = other
            if v < other:
                pair = v,other
                domains[pair] = domains.get(pair,0) | columns
    needed = height-width
    result = nested_matching(domains,needed,width,meter) if nested else None
    if result is None:
        meter.reserve(sum(4+mask.bit_count() for mask in domains.values()))
        meter.visit('expand_pair_domains',sum(2+3*mask.bit_count() for mask in domains.values()))
        available = {p:list(base.indices(mask)) for p,mask in domains.items()}
        result = pairs.match_resources(available,width,needed,meter)
    chosen,cover = result
    if cover is not None:
        return 'indexed-pair-deficit', pairs.capacity_core(matrix,domains,cover,meter)
    return 'indexed-pair-model', emit_model(matrix,chosen,meter)


def path_evidence(matrix, graphs, supports, meter):
    """Price private paths and cycles with the archived local packing and ring bounds."""
    used, optima = set(), {}
    capacity = len(graphs)
    for j,rows in enumerate(supports):
        if not rows:
            continue
        live = sum(1 << r for r in rows)
        words = (len(matrix)+63)//64
        meter.visit('indexed_private_rows', (5+2*words)*len(rows))
        if not used.isdisjoint(rows) or any((graphs[j][r]&live).bit_count()>2 for r in rows):
            return None
        used.update(rows)
        # Reuse the archived constructor and independently checked certificate types.
        with matching.cells.workspace(meter):
            result = base.local_packing(rows,graphs[j],meter)
        packing,classes,rings = result
        meter.reserve(10+5*len(rows))
        optima[j] = packing,classes,rings
        capacity += len(packing)-1
    if capacity >= len(matrix):
        chosen = {(pack[0],r):j for j,(pack,_,_) in optima.items() for r in pack[1:]}
        return 'indexed-private-model', emit_model(matrix,chosen,meter)
    groups, cycles = [], []
    count = len(matrix)*len(graphs)
    meter.reserve(6*count+8*(len(matrix)+len(graphs)))
    meter.visit('emit_private_capacity',(10+count.bit_length())*count)
    for j,col in enumerate(zip(*matrix)):
        if j not in optima:
            groups.append(sorted(col))
            continue
        inside = set(supports[j])
        outside = [v for r,v in enumerate(col) if r not in inside]
        _,classes,rings = optima[j]
        for group in classes:
            groups.append(sorted(outside+[col[r] for r in group]))
            outside = []
        for ring in rings:
            bags = [[col[r]] for r in ring]
            bags[0] = sorted(bags[0]+outside)
            cycles.append(bags)
            outside = []
    proof = dict(format=pairs.prior.capacity.FORMAT, demands=[sorted(row) for row in matrix], groups=groups)
    if cycles:
        proof.update(format=base.FORMAT,cycles=cycles)
    return 'indexed-private-deficit', proof


def other_evidence(matrix, graphs, supports, disconnected, source, meter):
    """Continue the established routes on the recovered graph without rereading the layout."""
    height = len(matrix)
    unusual = active = 0
    nonstar = False
    for graph,rows in zip(graphs,supports):
        if rows:
            degrees = [height-1-graph[r].bit_count() for r in rows]
            meter.visit('screen_bound_portfolio',(3+(height+63)//64)*len(rows))
            missing = sum(degrees)//2
            active += 1
            unusual += missing>1
            nonstar |= max(degrees)<missing
    legacy = not disconnected and unusual>2 and nonstar
    if not legacy and not (active==1 and nonstar):
        return None
    if legacy:
        for graph in graphs[1:]:
            meter.visit('compare_bound_columns',1 if graph is graphs[0] else height*(1+(height+63)//64))
            if graph is not graphs[0] and graph!=graphs[0]:
                break
        else:
            return None
    side = previous.side
    with matching.cells.workspace(meter):
        relaxed,rings = side.cycles.detach(graphs,supports,meter)
        result = base.factored_evidence(matrix,relaxed,supports,source,meter)
        if result is not None:
            mode,proof = result
            if rings and mode=='factored-private-model':
                side.cycles.restore_model(matrix,rings,proof,meter)
                mode = 'contact-cycle-model'
            elif rings:
                mode = 'contact-cycle-deficit'
            return mode,proof
    for method in (previous.crossing.crossing_evidence, previous.cut.cut_evidence,
                   previous.interface_evidence,side.previous.matching_evidence,side.reduced_evidence):
        with matching.cells.workspace(meter):
            options = (True,True,True) if method is previous.interface_evidence else ()
            result = method(matrix,graphs,supports,source,meter,*options)
        if result is not None:
            return result
    if legacy:
        columns = base.permission_lists(graphs,meter)
        return base.inherited_evidence(matrix,columns,source,meter)
    return None


def propose(source, meter, depth=matching.DEPTH, *, reuse=True, nested=True):
    # Prefer the dense-input representation when 64 operations per raw clause
    # would exhaust the shared work budget. Smaller inputs keep the prior route.
    if 64*len(source)<meter.limits.work:
        return previous.propose(source,meter,depth)
    with matching.cells.workspace(meter):
        found = layout(source,meter,reuse=reuse)
        result = None
        if found is not None:
            matrix,graphs,supports,disconnected = found
            with matching.cells.workspace(meter):
                result = pair_evidence(matrix,graphs,supports,meter,nested)
            if result is None:
                with matching.cells.workspace(meter):
                    result = path_evidence(matrix,graphs,supports,meter)
            if result is None:
                result = other_evidence(matrix,graphs,supports,disconnected,source,meter)
    if result is None or result[1] is None:
        return base.pairs.stars.propose(source,meter,depth)
    mode,proof = result
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence',words)
    return mode,proof


def decide(source, meter, depth=matching.DEPTH):
    mode,proof = propose(source,meter,depth)
    verdict = 'open' if proof is None else check(source,proof,meter,depth)
    return mode,matching.cells.Answer(verdict,proof)
