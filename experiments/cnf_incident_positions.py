"""Propose dense capacity certificates from indexed source occurrences and degree profiles."""
from array import array
from collections import defaultdict

from experiments import cnf_metered_separators as prior
from experiments import cnf_triangular_exclusions as dense

matching, packed = prior.matching, prior.packed
evidence_words, check = prior.evidence_words, prior.check
POSITION_BYTES = array('I').itemsize


def source_index(source, meter):
    """Index the positions of binary exclusions at both signed endpoints."""
    if len(source) >= 1 << (8*POSITION_BYTES):
        return None
    # Packed positions plus 25% growth allowance. Per-key fixed allowance covers
    # array headers, hash entries and short-array rounding. One word is eight bytes.
    position_words = (len(source)*2*POSITION_BYTES*5+31)//32
    if position_words>meter.limits.storage-meter.live:
        return None
    meter.reserve(position_words)
    def bucket():
        meter.reserve(14)
        return array('I')
    occurrences = defaultdict(bucket)
    demands = {}
    width = None
    for pos,raw in enumerate(source):
        if type(raw) not in (tuple,list):
            raise ValueError('Malformed source clause')
        if len(raw)==2:
            # One source visit, two signed literal reads and checks, two hash
            # lookups, two amortized packed appends and a tautology comparison.
            meter.visit('index_signed_occurrences',12)
            x,y = raw
            if type(x) is not int or type(y) is not int or not x or not y:
                raise ValueError('Invalid source literal')
            if x==-y:
                continue
            if x==y:
                return None
            occurrences[-x].append(pos)
            occurrences[-y].append(pos)
        else:
            meter.visit('bind_position_demand',2+(5+len(raw).bit_length())*len(raw))
            with matching.cells.workspace(meter):
                meter.reserve(5*len(raw)+3)
                if any(type(v) is not int or not v for v in raw):
                    raise ValueError('Invalid source literal')
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                row = tuple(sorted(items))
            if len(row)<3 or (width is not None and len(row)!=width):
                return None
            if row not in demands:
                width = len(row)
                meter.reserve(4+width)
                demands[row] = pos
    if len(demands)<3:
        return None
    return demands,occurrences


def neighbors(source, occurrences, lit, meter):
    """Resolve an occurrence back to its signed neighbor in the original clause."""
    positions = occurrences.get(lit,())
    meter.visit('read_neighbor_positions',2+6*len(positions))
    for pos in positions:
        x,y = source[pos]
        yield -y if x==-lit else -x


def recover_columns(source, demands, occurrences, meter):
    height,width = len(demands),len(demands[0])
    count = height*width
    meter.reserve(9*count+4*height+3*width)
    meter.visit('place_position_cells',11*count)
    row_of = {lit:i for i,row in enumerate(demands) for lit in row}
    if len({abs(v) for row in demands for v in row})!=count or not row_of.keys()>=occurrences.keys():
        return None
    assigned,columns = set(),[]
    for lit,r in row_of.items():
        if lit in assigned or len(occurrences.get(lit,()))!=height-1:
            continue
        col = [None]*height
        col[r] = lit
        meter.visit('test_column_anchor',4*height)
        for neighbor in neighbors(source,occurrences,lit,meter):
            i = row_of[neighbor]
            if col[i] is not None or neighbor in assigned:
                return None
            col[i] = neighbor
        assigned.update(col)
        columns.append(col)
    if len(columns)==width-1:
        col = []
        meter.visit('complete_position_column',3*count)
        for row in demands:
            rest = [lit for lit in row if lit not in assigned]
            if len(rest)!=1:
                return None
            col.append(rest[0])
        columns.append(col)
    if len(columns)!=width:
        return None
    return row_of,columns


def profile_graph(source, col, degrees, row_of, occurrences, meter):
    height = len(col)
    universe = (1<<height)-1
    words = (height+63)//64
    meter.reserve((5+words)*height)
    meter.visit('initialize_position_profile',(5+2*words)*height)
    rows = [r for r,d in enumerate(degrees) if d!=height-1]
    full = universe ^ sum(1<<r for r in rows)
    graph = [universe^(1<<r) for r in range(height)]
    for r in rows:
        mask = 0
        meter.visit('bind_representative_edges',(3+words)*degrees[r])
        for neighbor in neighbors(source,occurrences,col[r],meter):
            s = row_of[neighbor]
            if col[s]!=neighbor:
                return None
            mask |= 1<<s
        if mask.bit_count()!=degrees[r] or mask & (1<<r) or mask & full!=full:
            return None
        graph[r] = mask
    return graph,rows


def profile_layout(source,meter,reuse):
    indexed = source_index(source,meter)
    if indexed is None:
        return None
    demand_positions,occurrences = indexed
    # Accepted demands are disjoint, so their first signed literals distinguish them.
    meter.visit('order_position_demands',(3+len(demand_positions).bit_length())*len(demand_positions))
    demands = sorted(demand_positions,key=lambda row:row[0])
    layout = recover_columns(source,demands,occurrences,meter)
    if layout is None:
        return None
    row_of,cols = layout
    graphs,supports,templates = [],[],{}
    for col in cols:
        meter.visit('compare_position_degrees',5*len(col))
        degrees = tuple(len(occurrences.get(lit,())) for lit in col)
        if any(d>=len(col) for d in degrees):
            return None
        result = templates.get(degrees) if reuse else None
        if result is None:
            result = profile_graph(source,col,degrees,row_of,occurrences,meter)
            if result is None:
                return None
            meter.visit('read_position_profile')
            if reuse:
                meter.reserve(5+len(col))
                templates[degrees] = result
        else:
            meter.visit('reuse_position_profile')
        graph,rows = result
        graphs.append(graph)
        supports.append(rows)
    return cols,graphs,supports,demands


def path_groups(graph,rows,meter):
    """Cover active rows with exclusion edges and singletons, consuming leaves first."""
    live = sum(1<<r for r in rows)
    words = (len(graph)+63)//64
    meter.visit('screen_position_paths',(5+2*words)*len(rows))
    if any((graph[r]&live).bit_count()>2 for r in rows):
        return None
    leaves = [r for r in rows if (graph[r]&live).bit_count()<=1]
    pairs,singles = [],[]
    while live:
        while leaves and not live & (1<<leaves[-1]):
            leaves.pop()
        r = leaves.pop() if leaves else (live & -live).bit_length()-1
        live ^= 1<<r
        neighbors = graph[r]&live
        meter.visit('pair_position_path',12+8*words)
        if neighbors:
            s = (neighbors & -neighbors).bit_length()-1
            pairs.append((r,s))
            live ^= 1<<s
            boundary = (graph[r]|graph[s])&live
            leaves.extend(dense.base.indices(boundary))
        else:
            singles.append(r)
    return pairs,singles


def peeled_core(matrix,demands,graphs,supports,meter):
    """Drop a demand when one of its possible literals fills an entire capacity group."""
    groups = len(graphs)
    omitted,private,used = set(),{},set()
    for j,rows in enumerate(supports):
        if not rows:
            continue
        meter.reserve(10*len(rows)+5)
        meter.visit('screen_private_positions',4*len(rows))
        if not used.isdisjoint(rows):
            return None
        used.update(rows)
        parts = path_groups(graphs[j],rows,meter)
        if parts is None:
            return None
        pairs,singles = parts
        groups += len(pairs)+len(singles)-1
        # The full rows join one clique in this column. Every remaining
        # singleton is an entire group that disappears with its demand.
        anchor = pairs.pop() if pairs else (singles.pop(),)
        omitted.update(singles)
        private[j] = set(rows),anchor,pairs
    if groups>=len(matrix) or not omitted:
        return None
    retained = [r for r in range(len(matrix)) if r not in omitted]
    width = len(graphs)
    cells = len(retained)*width
    meter.reserve(6*cells+8*(len(retained)+width))
    meter.visit('copy_position_demands',3*len(matrix)+cells+len(retained))
    core = dict(format=dense.pairs.prior.capacity.FORMAT,
                demands=[list(demands[r]) for r in retained],groups=[])
    for j in range(width):
        if j in private:
            inside,anchor,pairs = private[j]
            meter.visit('filter_private_rows',3*len(retained))
            main = [matrix[r][j] for r in retained if r not in inside]
            main.extend(matrix[r][j] for r in anchor)
            for a,b in pairs:
                meter.visit('emit_position_pair',6)
                core['groups'].append(sorted((matrix[a][j],matrix[b][j])))
        else:
            main = [matrix[r][j] for r in retained]
        meter.visit('sort_position_clique',(4+len(main).bit_length())*len(main))
        core['groups'].append(sorted(main))
    meter.visit('peeled_position_demands',len(omitted))
    return 'peeled-private-deficit',core


def candidate(source,meter,*,reuse=True,peel=True):
    with matching.cells.workspace(meter):
        found = profile_layout(source,meter,reuse)
    if found is None:
        return None
    cols,graphs,supports,demands = found
    height,width = len(demands),len(graphs)
    distinct = len({id(g) for g in graphs})
    meter.reserve(3*height*width+4*(height+width)+distinct*height*(5+(height+63)//64))
    meter.visit('retain_position_layout',3*width)
    # The source occurrence arrays are gone before materializing the row view.
    meter.visit('transpose_position_columns',2*height*width)
    matrix = list(zip(*cols))
    with matching.cells.workspace(meter):
        result = dense.pair_evidence(matrix,graphs,supports,meter,True)
    if result is None and peel:
        with matching.cells.workspace(meter):
            result = peeled_core(matrix,demands,graphs,supports,meter)
    if result is None:
        result = dense.path_evidence(matrix,graphs,supports,meter)
    return result


def decide(source,meter,depth=matching.DEPTH,*,reuse=True,peel=True,trace=None):
    """Only a successful check of the raw source can promote a proposed profile."""
    if 28*len(source)>=packed.Limits().work:
        try:
            with matching.cells.workspace(meter):
                result = candidate(source,meter,reuse=reuse,peel=peel)
        except packed.LimitReached as stop:
            if stop.resource!='storage':
                raise
            result = None
        if result is not None:
            mode,proof = result
            words = evidence_words(proof)
            meter.reserve(words)
            meter.visit('retain_evidence',words)
            start = meter.work
            if trace is not None:
                trace.update(mode='positions-'+mode,discovery_work=start)
            try:
                verdict = check(source,proof,meter,depth)
            except ValueError:
                # Equal degrees can hide different edges. The old route gets
                # only the budget left after the unsuccessful source check.
                meter.release(words)
                meter.visit('rejected_position_candidate')
                if trace is not None:
                    trace.clear()
            else:
                return 'positions-'+mode,matching.cells.Answer(verdict,proof)
    mode,proof = prior.propose(source,meter,depth)
    if trace is not None:
        trace.update(mode=mode,discovery_work=meter.work)
    verdict = 'open' if proof is None else check(source,proof,meter,depth)
    return mode,matching.cells.Answer(verdict,proof)
