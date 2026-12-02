"""Recover and check rectangular assignments with signed exclusions between columns."""
from collections import Counter
from math import isqrt

from experiments import cnf_metered_separators as separators
from experiments import cnf_residual_dag as native
from experiments import cnf_shared_row_boundary as prior

packed, matching = prior.packed, prior.matching
workspace = matching.cells.workspace
FORMAT = 'cnf-linked-column-packing-v1'


def relations(source, matrix, meter):
    """Retain the actual within-column permissions and each distinct cross-column clause."""
    if type(source) not in (tuple,list) or type(matrix) is not list or not matrix or type(matrix[0]) is not list:
        raise ValueError('Missing signed matrix')
    height,width = len(matrix),len(matrix[0])
    if width<3 or height<=width:
        raise ValueError('Invalid linked matrix dimensions')
    words = (height+63)//64
    meter.reserve((14+words)*height*width+(8+words)*height+6*width)
    meter.visit('index_linked_matrix',(9+width.bit_length()+words)*height*width+(1+words)*height)
    demands,seen,address = set(),set(),{}
    for r,row in enumerate(matrix):
        if type(row) is not list or len(row)!=width or any(type(v) is not int or not v for v in row):
            raise ValueError('Invalid signed demand')
        demands.add(tuple(sorted(row)))
        for j,v in enumerate(row):
            if v in address or -v in address:
                raise ValueError('Repeated demand variable')
            address[-v] = j,r
    lower = [[(1<<r)-1 for r in range(height)] for _ in range(width)]
    clear = [~(1<<r) for r in range(height)]
    links = set()
    for raw in source:
        if type(raw) not in (tuple,list):
            raise ValueError('Invalid source clause')
        if len(raw)==2:
            # One triangular mask update. The row-specific clearing mask is shared by all columns.
            meter.visit('bind_linked_exclusion',11+words)
            x,y = raw
            if type(x) is not int or type(y) is not int or not x or not y:
                raise ValueError('Invalid exclusion literal')
            if x==-y:
                continue
            a,b = address.get(x),address.get(y)
            if a is None or b is None or a==b:
                raise ValueError('Exclusion is not between two matrix cells')
            j,r = a
            k,s = b
            if j==k:
                if r<s:
                    r,s = s,r
                lower[j][r] &= clear[s]
            elif r!=s:
                # One true cell per demand already satisfies a same-row exclusion.
                meter.visit('collect_link',7)
                pair = (a,b) if a<b else (b,a)
                if pair not in links:
                    meter.reserve(8)
                    links.add(pair)
        else:
            with workspace(meter):
                meter.reserve(5*len(raw)+4)
                meter.visit('bind_linked_demand',(5+len(raw).bit_length())*len(raw)+2)
                if any(type(v) is not int or not v for v in raw):
                    raise ValueError('Invalid source literal')
                items = set(raw)
                if any(-v in items for v in items):
                    continue
                row = tuple(sorted(items))
                if row not in demands:
                    raise ValueError('Clause outside the proposed matrix')
                seen.add(row)
    if demands!=seen:
        raise ValueError('Missing signed source demand')
    meter.visit('order_link_clauses',(2+len(links).bit_length())*len(links))
    return lower,sorted(links)


def completion(height,width,groups,banned,meter):
    """Match restricted singleton rows to spare columns, then place unrestricted rows."""
    meter.reserve(7*height+5*width+5*len(banned))
    meter.visit('prepare_link_placement',7*(height+width)+4*len(banned))
    placement = [-1]*height
    occupied = set()
    for j,rows in groups:
        occupied.add(j)
        for r in rows:
            placement[r] = j
    spare = [j for j in range(width) if j not in occupied]
    restricted = sorted({r for j,r in banned if placement[r]<0 and j not in occupied})
    if restricted:
        count = len(restricted)
        size = count+len(spare)
        meter.reserve(14*size)
        graph = [[] for _ in range(size)]
        for i,r in enumerate(restricted):
            for k,j in enumerate(spare,count):
                meter.visit('singleton_domain_edge',5)
                if (j,r) not in banned:
                    meter.reserve(2)
                    graph[i].append(k)
                    graph[k].append(i)
        mate = [-1]*size
        for i,r in enumerate(restricted):
            if not matching.augment(graph,mate,i,meter):
                return None
        for i,r in enumerate(restricted):
            placement[r] = spare[mate[i]-count]
        spare = [j for k,j in enumerate(spare,count) if mate[k]<0]
    free = iter(spare)
    for r,j in enumerate(placement):
        if j<0:
            placement[r] = next(free)
    return placement


def conditional_component(lower,active,columns,disabled,tables,meter):
    """Filter only affected columns before calling the existing exact row packer."""
    with workspace(meter):
        masked = lower
        if disabled:
            by_column = {}
            height = len(lower[0])
            words = (height+63)//64
            meter.reserve(len(lower)+6*len(disabled))
            meter.visit('group_disabled_cells',len(lower)+4*len(disabled))
            masked = lower.copy()
            for j,r in disabled:
                by_column[j] = by_column.get(j,0)|(1<<r)
            for j,mask in by_column.items():
                meter.reserve((2+words)*height)
                meter.visit('filter_linked_column',(4+3*words)*height)
                masked[j] = [0 if mask & (1<<r) else neighbors & ~mask for r,neighbors in enumerate(lower[j])]
        gain,choices,table_words = prior.pack_component(masked,active,columns,tables,meter)
    meter.reserve(table_words)
    return gain,choices


def switch_quotient(lower,links,blocks,meter):
    """A tight pair of equal two-edge matchings has exactly two optimal orientations."""
    height,width = len(lower[0]),len(lower)
    if width+2*len(blocks)!=height:
        return None
    when,options = {},[]
    for i,(active,columns) in enumerate(blocks,1):
        meter.visit('screen_binary_component',4)
        if active.bit_count()!=4 or len(columns)!=2:
            return None
        vertices = list(prior.prior.dense.base.indices(active))
        candidates = []
        for j in columns:
            edges = [(a,b) for k,b in enumerate(vertices) for a in vertices[:k] if lower[j][b] & (1<<a)]
            meter.visit('recognize_switch_column',32+6*((height+63)//64))
            if len(edges)!=2 or set(edges[0]).intersection(edges[1]):
                return None
            candidates.append(edges)
        if candidates[0]!=candidates[1]:
            return None
        meter.reserve(72)
        first,second = candidates[0]
        left,right = columns
        orientations = (((left,first),(right,second)),((left,second),(right,first)))
        for sign,groups in zip((-i,i),orientations):
            for j,rows in groups:
                for r in rows:
                    when[j,r] = sign
        options.append(orientations)
    clauses = set()
    for a,b in links:
        meter.visit('project_switch_link',10)
        x,y = when.get(a),when.get(b)
        if x is None or y is None or x==-y:
            continue
        clause = (-x,) if x==y else tuple(sorted((-x,-y)))
        if clause not in clauses:
            meter.reserve(6)
            clauses.add(clause)
    model = solve_switches(len(options),clauses,meter)
    if model is None:
        return 'unsat',None
    groups = [part for i,orientations in enumerate(options,1) for part in orientations[model.get(i,False)]]
    return lift_groups(height,width,groups,links,meter)


def solve_switches(n,clauses,meter):
    """Solve the unit/binary projection and check both paths for a contradiction."""
    m = len(clauses)
    meter.visit('quotient_variables',n)
    meter.visit('quotient_clauses',m)
    meter.visit('solve_switch_2cnf',(48+n.bit_length())*n+(56+m.bit_length())*m)
    meter.reserve(36*n+30*m+8)
    ordered = sorted(clauses)
    model,conflict = native.two_cnf(ordered,Counter())
    if model is None:
        for key,start in [('forward',conflict['variable']),('backward',-conflict['variable'])]:
            current = start
            for target,idx in conflict[key]:
                c = ordered[idx]
                if (current,target) not in ((-c[0],c[-1]),(-c[-1],c[0])):
                    raise ValueError('Invalid quotient implication path')
                current = target
            if current!=-start:
                raise ValueError('Incomplete quotient implication path')
    return model


def lift_groups(height,width,groups,links,meter):
    meter.reserve(12*len(links))
    meter.visit('lift_quotient_endpoints',10*len(links))
    endpoints = {cell for link in links for cell in link}
    placement = completion(height,width,groups,endpoints,meter)
    if placement is None:
        return None
    if any(placement[a[1]]==a[0] and placement[b[1]]==b[0] for a,b in links):
        raise ValueError('Lifted quotient model violates a link')
    return 'sat',placement


def choice_quotient(lower,links,blocks,meter):
    """At tight capacity, a private pair must share exactly one of its columns."""
    height,width = len(lower[0]),len(lower)
    if height!=width+len(blocks) or not blocks:
        return None
    names,groups,source = {},{},[]
    for active,columns in blocks:
        meter.visit('screen_choice_component',4+len(columns))
        if active.bit_count()!=2 or not 3<=len(columns)<=separators.MAX_ARITY:
            return None
        a,b = prior.prior.dense.base.indices(active)
        values = []
        for j in columns:
            if not lower[j][b] & (1<<a):
                return None
            meter.reserve(20)
            meter.visit('encode_choice_value',14)
            value = len(groups)+1
            names[j,a] = names[j,b] = value
            groups[value] = j,(a,b)
            values.append(value)
        source.append(values)
    forbidden = set()
    for a,b in links:
        meter.visit('encode_choice_link',10)
        x,y = names.get(a),names.get(b)
        if x is not None and y is not None:
            # Each value belongs to one column and cross links always join two.
            pair = tuple(sorted((-x,-y)))
            if pair not in forbidden:
                meter.reserve(7)
                forbidden.add(pair)
    meter.visit('order_choice_links',(2+len(forbidden).bit_length())*len(forbidden))
    source.extend(sorted(forbidden))
    parsed = separators.normalize(source,meter)
    if parsed is None:
        return None
    bound = separators.bind_choices(parsed[0],meter)
    plan = separators.schedule(bound[2],bound[1],meter)
    if plan is None:
        return None
    meter.visit('choice_variables',len(blocks))
    meter.visit('choice_conflicts',len(forbidden))
    _,proof = separators.eliminate(bound,plan,meter,True)
    meter.reserve(separators.evidence_words(proof))
    if separators.check(source,proof,meter)=='unsat':
        return 'unsat',None
    selected = [groups[value] for value in proof['literals'] if value>0]
    return lift_groups(height,width,selected,links,meter)


def linked_packing(lower,links,meter,*,reuse=True,quotient=True):
    height,width = len(lower[0]),len(lower)
    blocks = prior.components(lower,meter)
    if quotient:
        with workspace(meter):
            result = switch_quotient(lower,links,blocks,meter)
            if result is None:
                result = choice_quotient(lower,links,blocks,meter)
        if result is not None:
            return result
    # A ban on a cell with no permitted partner affects singleton completion only.
    component_of = {}
    for i,(_,columns) in enumerate(blocks):
        for j in columns:
            mask = 0
            for r,neighbors in enumerate(lower[j]):
                if neighbors:
                    mask |= (1<<r)|neighbors
            meter.visit('index_sharing_cells', (3+2*((height+63)//64))*height+4*mask.bit_count())
            meter.reserve(7*mask.bit_count())
            for r in prior.prior.dense.base.indices(mask):
                component_of[j,r] = i
    meter.reserve(12*(height+width)+8*len(links))
    cache,tables = {},{}
    empty = frozenset()
    pending,visited = [empty],{empty}
    scratch_bans = 0
    while pending:
        banned = pending.pop()
        if len(banned)>scratch_bans:
            meter.reserve(8*(len(banned)-scratch_bans))
            scratch_bans = len(banned)
        meter.visit('linked_condition')
        keys = [[] for _ in blocks]
        meter.visit('project_link_condition',len(blocks)+len(banned)*(5+len(banned).bit_length()))
        for cell in sorted(banned):
            i = component_of.get(cell)
            if i is not None:
                keys[i].append(cell)
        gain,groups = 0,[]
        for i,(active,columns) in enumerate(blocks):
            key = i,tuple(keys[i])
            meter.visit('lookup_conditional_component',4+len(keys[i]))
            if reuse and key in cache:
                meter.visit('reuse_conditional_component')
                value,chosen = cache[key]
            else:
                meter.visit('solve_conditional_component')
                value,chosen = conditional_component(lower,active,columns,keys[i],tables,meter)
                if reuse:
                    meter.reserve(10+len(keys[i])+5*len(chosen)+sum(len(rows) for _,rows in chosen))
                    cache[key] = value,chosen
            gain += value
            groups.extend(chosen)
        if width+gain<height:
            continue
        with workspace(meter):
            placement = completion(height,width,groups,banned,meter)
        if placement is None:
            # Any successful assignment must omit a selected shared cell. Keeping
            # every group and sharing again would exceed this branch's maximum gain.
            meter.visit('blocked_singleton_completion',1+sum(len(rows) for _,rows in groups))
            split = [(j,r) for j,rows in groups for r in rows]
        else:
            split = None
            for a,b in links:
                meter.visit('test_link_assignment',5)
                if placement[a[1]]==a[0] and placement[b[1]]==b[0]:
                    split = a,b
                    break
            if split is None:
                return 'sat',placement
        for cell in split:
            meter.visit('branch_on_link_cell',5+2*len(banned))
            child = banned.union((cell,))
            if child not in visited:
                meter.reserve(8+4*len(child))
                visited.add(child)
                pending.append(child)
    return 'unsat',None


def classify(source,proof,meter,*,reuse=True,quotient=True):
    if type(proof) is not dict or set(proof)!={'format','matrix'} or proof['format']!=FORMAT:
        raise ValueError('Invalid linked-column certificate')
    matrix = proof['matrix']
    lower,links = relations(source,matrix,meter)
    if links:
        meter.visit('distinct_link',len(links))
        return linked_packing(lower,links,meter,reuse=reuse,quotient=quotient)
    h,w = len(matrix),len(matrix[0])
    if h>w+4:
        # In a wide surplus, disjoint row pairs form the existing bipartite
        # resource-matching problem even when many columns use the same pairs.
        pairs = prior.prior.dense.pairs
        meter.visit('scan_pair_resources',(3+(h+63)//64)*h*w)
        columns = (((s,r) for r,mask in enumerate(col) for s in prior.prior.dense.base.indices(mask))
                   for col in lower)
        domains = pairs.pair_domains(columns,h,meter)
        if domains is not None:
            chosen,cover = pairs.match_resources(domains,w,h-w,meter)
            if cover is not None:
                return 'unsat',None
            groups = [(j,edge) for edge,j in chosen.items()]
            return 'sat',completion(h,w,groups,(),meter)
    gain,groups = prior.packing(lower,meter)
    if w+gain<h:
        return 'unsat',None
    return 'sat',completion(h,w,groups,(),meter)


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+sum(3+len(row) for row in proof['matrix'])
    return prior.evidence_words(proof)


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with workspace(meter):
            return classify(source,proof,meter)[0]
    return prior.check(source,proof,meter,depth)


def observed_width(source,meter):
    """Screen a sampled demand width for larger surpluses and additional exclusions."""
    size = len(source)
    if size<4096:
        return None
    # Demand clauses often appear first or last in grouped inputs. A scan from
    # both ends also works on permutations where sparse random probes miss them.
    for i in range((size+1)//2):
        for raw in (source[i],source[size-1-i]):
            meter.visit('sample_wide_demand',2)
            if type(raw) not in (tuple,list):
                raise ValueError('Invalid source clause')
            w = len(raw)
            if w<3:
                continue
            meter.visit('estimate_rectangle_height',8+size.bit_length())
            root = (w-2+isqrt((w-2)**2+8*w*size))//(2*w)
            for h in (root,root+1):
                if h>w and abs(h+w*h*(h-1)//2-size)<=2*h:
                    return w
            return None
    return None


def anchor_coordinates(source,width,meter):
    """Read the partners of one demand. Other assigned rows can disambiguate its holes."""
    size = len(source)
    anchor = None
    for i in range((size+1)//2):
        for raw in (source[i],source[size-1-i]):
            meter.visit('find_anchor_demand',2)
            if type(raw) not in (tuple,list):
                raise ValueError('Invalid clause')
            if len(raw)==width:
                meter.visit('screen_anchor_demand',(5+width.bit_length())*width)
                if any(type(v) is not int or not v for v in raw):
                    raise ValueError('Invalid demand literal')
                if len({abs(v) for v in raw})==width:
                    anchor = tuple(sorted(raw))
                    break
        if anchor is not None:
            break
    if anchor is None:
        return None
    words = (width+63)//64
    meter.reserve((6+words)*width)
    pivot = {-v:1<<j for j,v in enumerate(anchor)}
    hints,wide = {},[]
    for raw in source:
        if type(raw) not in (tuple,list):
            raise ValueError('Invalid clause')
        if len(raw)!=2:
            meter.visit('collect_anchor_demand',2)
            meter.reserve(1)
            wide.append(raw)
            continue
        # These are speculative lookups. The relation checker validates both literals.
        meter.visit('probe_anchor_pair',5)
        x,y = raw
        try:
            a,b = pivot.get(x),pivot.get(y)
        except TypeError as exc:
            raise ValueError('Invalid binary literal') from exc
        if a is not None:
            if y not in hints:
                meter.reserve(5+words)
            hints[y] = hints.get(y,0)|a
            meter.visit('record_anchor_neighbor',3+words)
        if b is not None:
            if x not in hints:
                meter.reserve(5+words)
            hints[x] = hints.get(x,0)|b
            meter.visit('record_anchor_neighbor',3+words)
    found = prior.prior.dense.demand_rows(wide,meter)
    if found is None:
        return None
    demands,shortened = found
    height = len(demands)
    if shortened or anchor not in demands or height<=width or abs(height+width*height*(height-1)//2-size)>2*height:
        return None
    meter.reserve(11*height*width+10*height)
    meter.visit('prepare_anchor_cells',(9+words)*height*width)
    matrix = [list(anchor)]
    known = {-v:j for j,v in enumerate(anchor)}
    unresolved = {}
    for row in demands:
        if row==anchor:
            continue
        cells = [None]*width
        suggestions = {}
        for v in row:
            mask = hints.get(-v,0)
            if mask and mask.bit_count()==1:
                j = mask.bit_length()-1
                suggestions[j] = v if j not in suggestions else None
        for j,v in suggestions.items():
            if v is not None:
                cells[j],known[-v] = v,j
        holes = [v for v in row if -v not in known]
        if len(holes)==1:
            j = cells.index(None)
            cells[j],known[-holes[0]] = holes[0],j
        else:
            unresolved.update((-v,cells) for v in holes)
        matrix.append(cells)
    if unresolved:
        # Distinct signed neighbors must support the same missing position.
        first = {}
        for raw in source:
            meter.visit('disambiguate_anchor_row',6)
            if len(raw)!=2:
                continue
            x,y = raw
            for key,other in ((x,y),(y,x)):
                if key not in unresolved or other not in known:
                    continue
                cells,j = unresolved[key],known[other]
                if cells[j] is not None:
                    continue
                if (key,j) not in first:
                    meter.reserve(6)
                    first[key,j] = other
                previous = first[key,j]
                if previous!=other:
                    cells[j],known[key] = -key,j
                    del unresolved[key]
            if not unresolved:
                break
    if unresolved:
        return None
    return dict(format=FORMAT,matrix=matrix)


def decide(source,meter,depth=matching.DEPTH,*,trace=None):
    width = prior.candidate_width(len(source),meter)
    use_forest = width is not None
    if width is None:
        width = observed_width(source,meter)
    if width is not None:
        live = meter.live
        try:
            with workspace(meter):
                proof = prior.coordinates(source,width,meter) if use_forest else None
            if proof is None:
                with workspace(meter):
                    proof = anchor_coordinates(source,width,meter)
            if proof is not None:
                proof['format'] = FORMAT
                words = evidence_words(proof)
                meter.reserve(words)
                meter.visit('retain_linked_matrix',words)
                if trace is not None:
                    trace.update(mode='linked-columns',discovery_work=meter.work)
                try:
                    verdict = check(source,proof,meter,depth)
                except ValueError:
                    meter.release(words)
                    if trace is not None:
                        trace.clear()
                else:
                    return 'linked-columns',matching.cells.Answer(verdict,proof)
        except packed.LimitReached as stop:
            if stop.resource!='storage':
                raise
            meter.release(meter.live-live)
            if trace is not None:
                trace.clear()
    return prior.prior.decide(source,meter,depth,trace=trace)
