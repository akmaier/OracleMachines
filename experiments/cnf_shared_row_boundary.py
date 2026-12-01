"""Recognize dense signed rectangles and solve their small shared-row boundary exactly."""
from experiments import cnf_incident_positions as prior

packed, matching = prior.packed, prior.matching
FORMAT = 'cnf-shared-row-boundary-v1'
MAX_MISSING_PAIRS = 32


def candidate_width(size, meter):
    """Cheap dispatch for a nearly complete rectangle with one to four excess rows."""
    meter.visit('screen_boundary_size')
    if size < 4096:
        return None
    for excess in range(1, 5):
        lo, hi = excess + 3, 1 << ((size.bit_length()+2)//3+1)
        while lo < hi:
            h = (lo + hi)//2
            meter.visit('screen_boundary_size', 8)
            if h + (h-excess)*h*(h-1)//2 < size-4:
                lo = h+1
            else:
                hi = h
        width = lo-excess
        meter.visit('screen_boundary_size', 8)
        difference = lo + width*lo*(lo-1)//2 - size
        if -4 <= difference <= MAX_MISSING_PAIRS:
            return width
    return None


def sample_positions(size, meter):
    """Permute a power-of-two range bijectively and skip positions outside the source."""
    bits = (size-1).bit_length()
    mask = (1<<bits)-1
    shift = (bits+1)//2
    for i in range(mask+1):
        meter.visit('permute_boundary_position', 6+2*((bits+63)//64))
        value = (i*0x9E3779B1) & mask
        value ^= value >> shift
        pos = (value*0x85EBCA77) & mask
        if pos<size:
            yield pos


def dominant_columns(members, rows, height, width, meter):
    """Count missing column memberships once there is one majority tree per column."""
    meter.visit('screen_partial_forest', 2*len(members))
    roots = {r for r,cells in enumerate(members) if 2*len(cells)>height}
    if len(roots)!=width:
        return None
    mask = (1<<height)-1
    missing = [0]*height
    meter.visit('check_column_complements', (3+3*((height+63)//64))*width+3*height)
    for root in roots:
        absent = mask ^ rows[root]
        meter.visit('count_missing_memberships', 5*absent.bit_count())
        for r in prior.dense.base.indices(absent):
            missing[r] += 1
    return roots,missing,sum(c>1 for c in missing)


def coordinates(source, width, meter, *, mixed=True, complete=True):
    """A spanning forest proposes columns. The checker still binds every source clause."""
    found = prior.dense.demand_rows(source,meter)
    if found is None:
        return None
    demands,shortened = found
    height = len(demands)
    if shortened or len(demands[0])!=width or not width < height <= width+4:
        return None
    count,words = height*width,(height+63)//64
    meter.reserve((18+words)*count+7*(height+width))
    meter.visit('index_boundary_forest', (12+words)*count)
    literals = [v for row in demands for v in row]
    if len({abs(v) for v in literals})!=count:
        return None
    address = {-v:i for i,v in enumerate(literals)}
    owner = list(range(count))
    members = [[i] for i in owner]
    rows = [1<<(i//width) for i in owner]
    remaining = count
    milestones = {width+max(1,height//d) for d in (1,2,4,8)} if complete else set()
    roots = None
    positions = sample_positions(len(source),meter) if mixed else range(len(source))
    for pos in positions:
        raw = source[pos]
        meter.visit('sample_boundary_clause', 2)
        if len(raw)!=2:
            continue
        x,y = raw
        meter.visit('probe_boundary_edge', 9)
        if type(x) is not int or type(y) is not int or not x or not y:
            raise ValueError('Malformed binary literal')
        if x==-y:
            continue
        a,b = address.get(x),address.get(y)
        if a is None or b is None:
            return None
        left,right = owner[a],owner[b]
        if left==right:
            continue
        if rows[left] & rows[right]:
            return None
        if len(members[left])<len(members[right]):
            left,right = right,left
        moved = members[right]
        meter.visit('merge_boundary_trees', 8+2*words+3*len(moved))
        if roots is not None and left in roots:
            # A majority tree remains the larger tree on every valid merge.
            meter.visit('update_missing_memberships', 5*len(moved))
            for cell in moved:
                r = cell//width
                missing[r] -= 1
                if missing[r]==1:
                    ambiguous -= 1
        for cell in moved:
            owner[cell] = left
        members[left].extend(moved)
        members[right] = []
        rows[left] |= rows[right]
        remaining -= 1
        if remaining==width:
            roots = [r for r,cells in enumerate(members) if cells]
            break
        if roots is None and remaining in milestones:
            tracked = dominant_columns(members,rows,height,width,meter)
            if tracked is not None:
                roots,missing,ambiguous = tracked
        if roots is not None and not ambiguous:
            break
    if roots is None or (remaining>width and ambiguous):
        return None
    meter.visit('emit_boundary_matrix', 5*count+width*(1+width.bit_length()))
    matrix = [[0]*width for _ in demands]
    for j,root in enumerate(sorted(roots)):
        for i in members[root]:
            matrix[i//width][j] = literals[i]
    if remaining>width:
        meter.visit('complete_partial_forest', 3*count)
        large = set(roots)
        for i,root in enumerate(owner):
            if root not in large:
                row = matrix[i//width]
                row[row.index(0)] = literals[i]
                meter.visit('inferred_boundary_cell',width)
    return dict(format=FORMAT,matrix=matrix)


def source_permissions(source, matrix, meter):
    """Bind every demand and reconstruct exactly the absent within-column exclusions."""
    if type(source) not in (tuple,list) or type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing signed matrix')
    height,width = len(matrix),len(matrix[0])
    if width < 3 or height <= width:
        raise ValueError('Invalid boundary dimensions')
    words = (height+63)//64
    meter.reserve((14+words)*height*width+6*(height+width))
    meter.visit('bind_boundary_cells', (9+width.bit_length()+words)*height*width)
    address, demands, seen = {},set(),set()
    for r,row in enumerate(matrix):
        if type(row) is not list or len(row)!=width or any(type(v) is not int or not v for v in row):
            raise ValueError('Invalid matrix row')
        demands.add(tuple(sorted(row)))
        for j,v in enumerate(row):
            if -v in address or v in address:
                raise ValueError('Repeated demand variable')
            address[-v] = j,r
    lower = [[(1<<r)-1 for r in range(height)] for _ in range(width)]
    for raw in source:
        if type(raw) not in (list,tuple):
            raise ValueError('Malformed source clause')
        if len(raw)==2:
            meter.visit('read_boundary_exclusion', 11+2*words)
            x,y = raw
            if type(x) is not int or type(y) is not int or not x or not y:
                raise ValueError('Invalid exclusion literal')
            if x == -y:
                continue
            a,b = address.get(x),address.get(y)
            if a is None or b is None or a[0]!=b[0] or a[1]==b[1]:
                raise ValueError('Exclusion outside the proposed column')
            high,low = (a[1],b[1]) if a[1]>b[1] else (b[1],a[1])
            lower[a[0]][high] &= ~(1<<low)
        else:
            with matching.cells.workspace(meter):
                meter.reserve(5*len(raw)+4)
                meter.visit('check_boundary_demand', (5+len(raw).bit_length())*len(raw)+2)
                if any(type(v) is not int or not v for v in raw):
                    raise ValueError('Invalid source literal')
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                row = tuple(sorted(items))
                if row not in demands:
                    raise ValueError('Clause outside the proposed rectangle')
                seen.add(row)
    if seen != demands:
        raise ValueError('Missing source demand')
    return lower


def components(lower, meter):
    """Columns in different components can never use the same row for sharing."""
    height = len(lower[0])
    words = (height+63)//64
    meter.reserve((6+words)*len(lower))
    meter.visit('find_boundary_rows', (5+2*words)*len(lower)*height)
    blocks = []
    for j,column in enumerate(lower):
        active = 0
        for r,neighbors in enumerate(column):
            if neighbors:
                active |= neighbors | (1<<r)
        if not active:
            continue
        columns = [j]
        remaining = []
        for mask,others in blocks:
            meter.visit('join_boundary_components', 5+3*words)
            if mask & active:
                active |= mask
                columns.extend(others)
                meter.visit('join_boundary_columns', len(others))
            else:
                remaining.append((mask,others))
        blocks = remaining+[(active,columns)]
    return blocks


def sharing_options(graph, meter):
    """Enumerate cliques of size at least two by extending in decreasing row order."""
    words = (len(graph)+63)//64
    step_words = 5+2*words
    stored = 5+(2+words)*len(graph)
    meter.reserve(stored+step_words)
    stack = [(0,(1<<len(graph))-1)]
    options = []
    while stack:
        chosen,candidates = stack.pop()
        meter.release(step_words)
        while candidates:
            k = candidates.bit_length()-1
            bit = 1<<k
            candidates ^= bit
            extended = chosen|bit
            meter.visit('extend_boundary_clique', 6+5*words)
            if chosen:
                meter.reserve(2+words)
                stored += 2+words
                options.append(extended)
            common = candidates & graph[k]
            if common:
                meter.reserve(step_words)
                stack.append((extended,common))
    return options,stored


def pack_component(lower, active, exceptional, tables, meter):
    """Keep the maximum extra places for each reachable used-row mask."""
    vertices = list(prior.dense.base.indices(active))
    n = len(vertices)
    words = (n+63)//64
    row_words = (len(lower[0])+63)//64
    meter.reserve(5*n+6*len(exceptional))
    best = {0:(0,())}
    best_words = 9+words
    meter.reserve(best_words)
    new_cache = 0
    for j in exceptional:
        meter.visit('encode_boundary_relation', (5+row_words+words)*n*n)
        graph = tuple(sum(1<<i for i,s in enumerate(vertices[:k]) if lower[j][r] & (1<<s))
                      for k,r in enumerate(vertices))
        if graph not in tables:
            meter.visit('boundary_table')
            options,stored = sharing_options(graph,meter)
            new_cache += stored
            tables[graph] = options
        else:
            meter.visit('reuse_boundary_relation')
        # Count both generations during expansion, including the witness for each mask.
        meter.reserve(best_words)
        updated_words = best_words
        updated = best.copy()
        meter.visit('copy_boundary_states', 3*len(best))
        for used,(score,choices) in best.items():
            for opt in tables[graph]:
                meter.visit('combine_boundary_option', 5+3*words)
                if used & opt:
                    continue
                gain = score+opt.bit_count()-1
                combined = used | opt
                old = updated.get(combined)
                if old is not None and old[0]>=gain:
                    continue
                cost = 9+words+(4+words)*(len(choices)+1)
                meter.reserve(cost)
                updated_words += cost
                meter.visit('retain_boundary_choice', 4+len(choices))
                updated[combined] = gain,choices+((j,opt),)
                if old is not None:
                    old_cost = 9+words+(4+words)*len(old[1])
                    meter.release(old_cost)
                    updated_words -= old_cost
        meter.release(best_words)
        best,best_words = updated,updated_words
    meter.visit('select_boundary_placement', 3*len(best)+n*n)
    gain,choices = max(best.values(),key=lambda entry:entry[0])
    placements = [(j,[v for i,v in enumerate(vertices) if mask & (1<<i)]) for j,mask in choices]
    return gain,placements,new_cache


def packing(lower, meter, *, factor=True):
    blocks = components(lower,meter)
    if not factor and blocks:
        blocks = [(sum(mask for mask,_ in blocks),[j for _,cols in blocks for j in cols])]
    gain,placements = 0,[]
    tables = {}
    for active,columns in blocks:
        meter.visit('boundary_component')
        with matching.cells.workspace(meter):
            score,choices,new_cache = pack_component(lower,active,columns,tables,meter)
        n = active.bit_count()
        meter.reserve(new_cache+4*len(choices)+2*n)
        gain += score
        placements.extend(choices)
    return gain,placements


def classify(source, proof, meter, *, factor=True):
    if type(proof) is not dict or set(proof)!={'format','matrix'} or proof['format']!=FORMAT:
        raise ValueError('Malformed boundary proof')
    matrix = proof['matrix']
    lower = source_permissions(source,matrix,meter)
    gain,choices = packing(lower,meter,factor=factor)
    height,width = len(matrix),len(matrix[0])
    if width+gain < height:
        return 'unsat',None
    meter.reserve(6*height+4*width)
    meter.visit('check_boundary_placement', 8*(height+width)+sum(len(rows)**2 for _,rows in choices))
    columns = [None]*height
    occupied = set()
    for j,rows in choices:
        occupied.add(j)
        for i,r in enumerate(rows):
            if columns[r] is not None or any(not lower[j][r] & (1<<s) for s in rows[:i]):
                raise ValueError('Inconsistent shared placement')
            columns[r] = j
    spare = iter(j for j in range(width) if j not in occupied)
    for r,j in enumerate(columns):
        if j is None:
            columns[r] = next(spare)
    return 'sat',columns


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+sum(3+len(row) for row in proof['matrix'])
    return prior.evidence_words(proof)


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with matching.cells.workspace(meter):
            return classify(source,proof,meter)[0]
    return prior.check(source,proof,meter,depth)


def decide(source,meter,depth=matching.DEPTH,*,trace=None):
    width = candidate_width(len(source),meter)
    if width is not None:
        live = meter.live
        try:
            with matching.cells.workspace(meter):
                proof = coordinates(source,width,meter)
            if proof is not None:
                words = evidence_words(proof)
                meter.reserve(words)
                meter.visit('retain_boundary_certificate',words)
                start = meter.work
                if trace is not None:
                    trace.update(mode='shared-row-boundary',discovery_work=start)
                try:
                    verdict = check(source,proof,meter,depth)
                except ValueError:
                    meter.release(words)
                    meter.visit('rejected_boundary_matrix')
                    if trace is not None:
                        trace.clear()
                else:
                    return 'shared-row-boundary',matching.cells.Answer(verdict,proof)
        except packed.LimitReached as stop:
            if stop.resource!='storage':
                raise
            meter.release(meter.live-live)
            if trace is not None:
                trace.clear()
    return prior.decide(source,meter,depth,trace=trace)
