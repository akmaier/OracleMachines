"""Recover a signed rectangle from sampled exclusions and bind its permission index once."""
from math import isqrt

from experiments import cnf_pair_deficits as prior
from experiments import cnf_incident_positions as positions

linked = prior.prior
shared = linked.prior
dense = positions.dense
packed,matching = prior.packed,prior.matching
workspace = prior.workspace
FORMAT = 'cnf-sampled-permissions-v1'
MAX_WIDTH_PROBES_PER_END = 4096


def stripe_positions(size,run,meter):
    """Permute short contiguous runs so grouped columns are sampled throughout."""
    for block in shared.sample_positions((size+run-1)//run,meter):
        start = block*run
        meter.visit('sample_source_run',3)
        yield from range(start,min(start+run,size))


def grouped_coordinates(source,literals,addr,h,w,meter):
    """Probe the first few exclusion stars in each putative contiguous column."""
    block = h*(h-1)//2
    missing = h+w*block-len(source)
    if not 0<=missing<h or not all(isinstance(c,(list,tuple)) for c in (source[0],source[-1])):
        return None
    if len(source[-1])!=w or len(source[0])!=2:
        return None
    with workspace(meter):
        meter.reserve(2*h*w+9*h+w)
        matrix = [[0]*w for _ in range(h)]
        for j in range(w):
            found = 0
            start = j*block
            for index in range(start,min(start+3*h,len(source))):
                clause = source[index]
                meter.visit('probe_grouped_exclusion',3)
                if type(clause) not in (tuple,list) or len(clause)!=2:
                    return None
                for v in clause:
                    meter.visit('bind_grouped_endpoint',5)
                    if type(v) is not int or v not in addr:
                        return None
                    cell = addr[v]
                    row = matrix[cell//w]
                    value = literals[cell]
                    if row[j]==0:
                        row[j] = value
                        found += 1
                    elif row[j]!=value:
                        return None
                if found==h:
                    break
            if found!=h:
                return None
        # The full signed checker independently validates every column assignment.
        return dict(format=FORMAT,matrix=matrix)


def recover(source,meter,width,height,backward=False):
    # Discovery may stop on a proposed row count. The cold checker must bind
    # every proposed demand and reject or account for every raw clause.
    demands,seen = [],set()
    for c in reversed(source) if backward else source:
        meter.visit('collect_sampled_rows')
        if type(c) not in (tuple,list):
            raise ValueError('Invalid clause')
        if len(c)==2:
            continue
        if len(c)!=width:
            return None
        meter.visit('read_sampled_row',4*width)
        if any(type(v) is not int or not v for v in c):
            raise ValueError('Invalid demand literal')
        if seen.intersection(c):
            continue
        meter.reserve(2+5*width)
        seen.update(c)
        demands.append(c)
        if len(demands)==height:
            break
    h,w = len(demands),width
    if not 3<=w<h or abs(len(source)-h-w*h*(h-1)//2)>h*w:
        return None
    cells,words = h*w,(h+63)//64
    meter.reserve(6*cells+6*h+8*w)
    meter.visit('index_sampled_demands',8*cells)
    literals = [v for row in demands for v in row]
    addr = {-v:i for i,v in enumerate(literals)}
    if len(addr)!=cells or any(v in addr for v in literals):
        return None
    grouped = grouped_coordinates(source,literals,addr,h,w,meter)
    if grouped is not None:
        return grouped
    # Allocate the membership forest only after the contiguous probe declines.
    meter.reserve((8+words)*cells)
    owners = list(range(cells))
    members = [[i] for i in owners]
    rows = [1<<(i//w) for i in owners]
    roots = set()
    gaps = None
    for index in stripe_positions(len(source),5,meter):
        c = source[index]
        meter.visit('sample_exclusion',2)
        if type(c) not in (tuple,list):
            raise ValueError('Invalid clause')
        if len(c)!=2:
            continue
        x,y = c
        if type(x) is not int or type(y) is not int or not x or not y:
            raise ValueError('Invalid binary literal')
        if x==-y:
            continue
        meter.visit('read_sample_endpoints',7)
        a,b = addr.get(x),addr.get(y)
        if a is None or b is None:
            return None
        u,v = owners[a],owners[b]
        if u==v:
            continue
        if rows[u]&rows[v]:
            return None
        if len(members[u])<len(members[v]):
            u,v = v,u
        moved = members[v]
        meter.visit('unite_sampled_columns',7+2*words+3*len(moved))
        for cell in moved:
            owners[cell] = u
        members[u].extend(moved)
        members[v] = []
        rows[u] |= rows[v]
        if gaps is not None and u in roots:
            meter.visit('update_sampled_row_gaps',4*len(moved))
            for cell in moved:
                r = cell//w
                gaps[r] -= 1
                if gaps[r]==1:
                    ambiguous -= 1
        elif gaps is None and 2*len(members[u])>h:
            roots.add(u)
            if len(roots)==w:
                gaps = [0]*h
                universe = (1<<h)-1
                for root in roots:
                    absent = universe^rows[root]
                    meter.visit('bind_sampled_row_gaps',4+words+4*absent.bit_count())
                    for r in dense.base.indices(absent):
                        gaps[r] += 1
                ambiguous = sum(g>1 for g in gaps)
        if gaps is not None and not ambiguous:
            break
    else:
        return None
    matrix = [[0]*w for _ in demands]
    meter.visit('emit_sampled_coordinates',4*cells)
    meter.visit('order_sampled_columns',w*(1+w.bit_length()))
    for j,r in enumerate(sorted(roots)):
        for cell in members[r]:
            matrix[cell//w][j] = literals[cell]
    for cell,r in enumerate(owners):
        if r not in roots:
            row = matrix[cell//w]
            meter.visit('place_missing_cell',w+3)
            row[row.index(0)] = literals[cell]
    return dict(format=FORMAT,matrix=matrix)


def private_groups(lower,meter):
    """Maximize sharing independently where exceptional columns use disjoint rows."""
    used = 0
    groups = []
    h = len(lower[0])
    words = (h+63)//64
    for j,col in enumerate(lower):
        active = 0
        meter.visit('index_private_support',(3+2*words)*h)
        for r,mask in enumerate(col):
            if mask:
                active |= (1<<r)|mask
        if not active:
            continue
        if used & active:
            return None
        used |= active
        rows = list(dense.base.indices(active))
        with workspace(meter):
            meter.reserve((3+words)*h+3*len(rows))
            exclusions = [0]*h
            for r in rows:
                # The dense permission triangle may have a sparse complement.
                omitted = active & ((1<<r)-1) & ~col[r]
                exclusions[r] |= omitted
                meter.visit('unpack_private_exclusions',5+3*words+(4+words)*omitted.bit_count())
                for s in dense.base.indices(omitted):
                    exclusions[s] |= 1<<r
            result = dense.base.local_packing(rows,exclusions,meter)
        if result is None:
            return None
        chosen,_,_ = result
        meter.reserve(4+len(chosen))
        groups.append((j,chosen))
    return groups


def classify(source,proof,meter):
    if type(proof) is not dict or set(proof)!={'format','matrix'} or proof['format']!=FORMAT:
        raise ValueError('Invalid sampled matrix')
    matrix = proof['matrix']
    lower,links = linked.relations(source,matrix,meter)
    h,w = len(matrix),len(matrix[0])
    if links:
        return linked.linked_packing(lower,links,meter)
    groups = None
    if h-w>4:
        meter.visit('screen_permission_pairs',(3+(h+63)//64)*h*w)
        cols = (((a,b) for b,mask in enumerate(col) for a in dense.base.indices(mask)) for col in lower)
        with workspace(meter):
            domains = dense.pairs.pair_domains(cols,h,meter)
            if domains is not None:
                chosen,cover = dense.pairs.match_resources(domains,w,h-w,meter)
                if cover is not None:
                    return 'unsat',None
                groups = [(j,pair) for pair,j in chosen.items()]
        if groups is None:
            with workspace(meter):
                groups = private_groups(lower,meter)
    if groups is None:
        gain,groups = shared.packing(lower,meter)
    else:
        meter.reserve(5*len(groups)+sum(len(rows) for _,rows in groups))
        gain = sum(len(rows)-1 for _,rows in groups)
    if w+gain<h:
        return 'unsat',None
    return 'sat',linked.completion(h,w,groups,(),meter)


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 6+sum(3+len(row) for row in proof['matrix'])
    return prior.evidence_words(proof)


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with workspace(meter):
            return classify(source,proof,meter)[0]
    return prior.check(source,proof,meter,depth)


def suitable(source,meter):
    size = len(source)
    if 24*size<packed.Limits().work:
        return None
    # A formula made entirely of binary clauses should return promptly to the
    # existing portfolio. Clause lengths here only select a speculative route.
    for i in range(min(MAX_WIDTH_PROBES_PER_END,(size+1)//2)):
        for backward,c in ((False,source[i]),(True,source[size-1-i])):
            meter.visit('sample_rectangle_size',2)
            if type(c) not in (tuple,list):
                raise ValueError('Invalid raw clause')
            w = len(c)
            if w<=2:
                continue
            h = (w-2+isqrt((w-2)**2+8*w*size))//(2*w)
            delta = h+w*h*(h-1)//2-size
            # A large deficit of source clauses can move the lower root by
            # one row. Small positive link excesses use the linked portfolio.
            if h>w and (abs(delta)<=4 and h-w<=4 or delta < -2*h or delta==0):
                return w,h+int(delta<0),backward
            return None
    return None


def decide(source,meter,depth=matching.DEPTH,*,trace=None):
    hint = suitable(source,meter)
    if hint:
        with workspace(meter):
            proof = recover(source,meter,*hint)
        if proof is not None:
            words = evidence_words(proof)
            meter.reserve(words)
            meter.visit('retain_sampled_matrix',words)
            if trace is not None:
                trace.update(mode='sampled-permissions',discovery_work=meter.work)
            try:
                verdict = check(source,proof,meter,depth)
            except ValueError:
                meter.release(words)
                if trace is not None:
                    trace.clear()
            else:
                return 'sampled-permissions',matching.cells.Answer(verdict,proof)
    return prior.decide(source,meter,depth,trace=trace)
