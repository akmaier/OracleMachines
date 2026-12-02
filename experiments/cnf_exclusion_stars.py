"""Recover columns from directed exclusion lists and bind those same lists exactly."""
from array import array
from bisect import bisect_right
from collections import defaultdict

from . import cnf_degree_retrieval as prior

options, packed, workspace = prior.options, prior.packed, prior.workspace


class Catalog(prior.Index):
    """Reuse an unordered pair address table across all widths of the same height."""

    def __init__(self):
        super().__init__(0)
        self.words += 4
        self.layouts = {}

    def learn_size(self, source, matrix, meter):
        h = len(matrix)
        meter.visit('retrieve_star_layout', 2)
        with meter.attempt():
            if h not in self.layouts:
                words = h*h+4*h+12
                meter.reserve(words)
                starts = tuple(r*(r-1)//2 for r in range(h+1))
                pairs = starts[-1]
                meter.visit('compile_symmetric_slots', 5*h*h+4*h)
                slots = tuple(tuple(pairs if r==s else starts[max(r,s)]+min(r,s)
                                    for s in range(h)) for r in range(h))
                layout = starts, slots
            else:
                layout = None
            super().learn_size(source, matrix, meter)
        if layout is not None:
            self.layouts[h] = layout
            self.words += words


class Partners(array):
    __slots__ = ('owner', 'column', 'score')

    def __new__(cls):
        return super().__new__(cls, 'i')

    def __init__(self):
        self.owner = self.column = -1
        self.score = 0


def index(source, meter):
    # Same 25% capacity margin as the bidirectional packed occurrence index.
    # A packed partner replaces a source-position read and a second literal read.
    item = array('i').itemsize
    meter.reserve((len(source)*item*5+31)//32)
    def create():
        meter.visit('create_star_bucket', 4)
        meter.reserve(17)  # packed header, hash entry, short-array rounding and three fields
        return Partners()
    groups = defaultdict(create)
    demands = []
    w = None
    for clause in source:
        meter.visit('read_star_clause', 2)
        if type(clause) not in (list, tuple):
            raise ValueError('Malformed source record')
        if len(clause)==2:
            x,y = clause
            # Two type gates, one first-endpoint lookup, one amortized packed append.
            meter.visit('store_signed_partner', 4)
            if type(x) is not int or type(y) is not int:
                raise ValueError('Invalid binary literal')
            try:
                groups[x].append(y)
            except OverflowError as error:
                raise ValueError('Second endpoint exceeds the packed word') from error
        else:
            if len(clause)<3 or (w is not None and len(clause)!=w):
                raise ValueError('Incompatible demand')
            w = len(clause)
            meter.reserve(2)
            meter.visit('retain_star_demand',2)
            demands.append(clause)
    if not demands:
        raise ValueError('Missing demand')
    for owner,row in enumerate(demands):
        meter.visit('bind_star_demand', 7*w)
        for v in row:
            if type(v) is not int or not v:
                raise ValueError('Invalid demand literal')
            g = groups[-v]
            opposite = groups.get(v)
            if g.owner>=0 or (opposite is not None and opposite.owner>=0):
                raise ValueError('Overlapping demand variables')
            g.owner = owner
    return groups, demands


def coordinates(groups, demands, fanout, meter):
    """Vote from each pivot literal and a bounded number of its distinct partners."""
    height, width = len(demands), len(demands[0])
    # Reorienting raw pairs can leave an entire demand with no outgoing stars.
    # Prefer the first row with enough outgoing partners at every center.
    pivot_row, best = 0, -1
    for i, row in enumerate(demands):
        meter.visit('select_pivot_demand', 4*width)
        support = sum(len(groups[-v])>=fanout for v in row)
        if support > best:
            pivot_row,best = i,support
        if support==width:
            break
    for col, literal in enumerate(demands[pivot_row]):
        pivot = groups[-literal]
        with workspace(meter):
            meter.reserve(4*fanout + 4)
            centers = []
            seen = set()
            for v in pivot:
                meter.visit('select_star_center', 5)
                neighbor = groups.get(v)
                if v not in seen and neighbor is not None and neighbor.owner>=0 and neighbor.owner!=pivot_row:
                    seen.add(v)
                    centers.append(neighbor)
                    if len(centers)==fanout:
                        break
            counts = {}
            centers.append(pivot)
            for center in centers:
                meter.visit('count_star_neighbors', 4*len(center)+1)
                for v in center:
                    if v not in counts:
                        meter.reserve(5)
                    counts[v] = counts.get(v,0)+1
            meter.visit('rank_star_neighbors', 5*len(counts))
            for v,n in counts.items():
                target = groups.get(v)
                if target is not None and n>target.score:
                    target.column, target.score = col,n
    meter.reserve(6 + height*(width+3))
    matrix = [None]*height
    matrix[pivot_row] = list(demands[pivot_row])
    meter.visit('fix_pivot_columns', 3*width)
    for j,v in enumerate(demands[pivot_row]):
        groups[-v].column = j
    holes = 0
    for owner,row in enumerate(demands):
        if owner == pivot_row:
            continue
        meter.visit('place_star_row', 7*width)
        with workspace(meter):
            meter.reserve(4*width+5)
            placed, strength, rest = [0]*width, [0]*width, []
            for v in row:
                g = groups[-v]
                j = g.column
                if j>=0 and g.score>strength[j]:
                    if placed[j]:
                        rest.append(placed[j])
                    strength[j],placed[j] = g.score,v
                else:
                    rest.append(v)
            holes += len(rest)
            if rest:
                meter.visit('fill_star_vacancies', width+len(rest))
                free = {j for j in range(width) if not placed[j]}
                meter.reserve(10*len(free))  # vacant columns and one vote table
                # An unplaced literal can look up its own outgoing neighbors. Two
                # agreeing votes suffice for a proposal; exact binding follows.
                for v in rest:
                    counts = {}
                    chosen = None
                    if len(free)>1:
                        for y in groups[-v]:
                            meter.visit('vote_vacant_star_slot', 5)
                            neighbor = groups.get(y)
                            if neighbor is None or neighbor.owner<0 or neighbor.column not in free:
                                continue
                            meter.visit('record_vacancy_vote',4)
                            j = neighbor.column
                            counts[j] = counts.get(j,0)+1
                            if counts[j]>=2:
                                chosen = j
                                break
                    if chosen is None:
                        chosen = min(free)
                        meter.visit('select_vacant_star_slot',len(free))
                    placed[chosen] = v
                    free.remove(chosen)
                    meter.visit('fix_disputed_star_label', 3)
                    groups[-v].column = chosen
            matrix[owner] = placed
    return matrix,holes,pivot_row


def relations(groups, matrix, layout, meter):
    """Collapse both orientations into one exclusion byte; decode only permitted pairs."""
    h, w = len(matrix), len(matrix[0])
    pairs = h*(h-1)//2
    chunks = (pairs+8)//8
    # Zero masks share a single value; charge the first materialization per row.
    mask_words = 3+(h+63)//64
    meter.reserve(h*w+4*w)
    lower = [[0]*h for _ in range(w)]
    links = set()
    with workspace(meter):
        starts,slots = layout
        meter.visit('match_star_scope',3)
        if len(groups)!=h*w:
            # The demands are disjoint and every demand cell has its own bucket.
            # Extra first endpoints can therefore be screened on the exceptional path.
            for x,g in groups.items():
                meter.visit('screen_star_bucket', 2)
                if g.owner<0:
                    meter.visit('validate_tautological_bucket', 3*len(g))
                    if not x or any(y != -x for y in g):
                        raise ValueError('Unknown first endpoint')
        mask_storage = 0
        retained = 0
        for j, column in enumerate(zip(*matrix)):
            with workspace(meter):
                meter.reserve(7*h+chunks+10)
                meter.visit('initialize_star_column', 4*h+chunks)
                local = {-v:r for r,v in enumerate(column)}
                data = bytearray(b'\x01')*pairs
                data.extend(bytes(8*chunks-pairs))  # reserve a diagonal sentinel
                data[pairs] = 1
                for r,v in enumerate(column):
                    row_slots = slots[r]
                    neighbors = groups[-v]
                    # The group fixes the first literal, row and column. Read
                    # the partner, look up and test its local row, index and store.
                    meter.visit('bind_star_partners', 5*len(neighbors)+3)
                    for y in neighbors:
                        s = local.get(y)
                        if s is not None:
                            data[row_slots[s]] = 0
                        else:
                            meter.visit('classify_star_exception', 6)
                            g = groups.get(y)
                            if g is None or g.owner<0:
                                if y==v:
                                    continue
                                raise ValueError('Unknown second endpoint')
                            if g.owner!=r:
                                meter.visit('record_cross_column_pair',5)
                                pair = ((j,r),(g.column,g.owner)) if j<g.column else ((g.column,g.owner),(j,r))
                                if pair not in links:
                                    meter.reserve(8)
                                    links.add(pair)
                if not data[pairs]:
                    raise ValueError('Repeated exclusion literal')
                data[pairs] = 0
                words = memoryview(data).cast('Q')
                materialized = 0
                for i in range(0,chunks,32):
                    block = words[i:i+32]
                    meter.visit('screen_star_permission_block', 5+2*len(block))
                    if not any(block):
                        continue
                    meter.visit('read_star_permission_block', 4+3*len(block))
                    for k,(word,) in enumerate(options.slots.WORD.iter_unpack(block),i):
                        while word:
                            meter.visit('decode_star_permission', 11+h.bit_length()+(h+63)//64)
                            bit = word & -word
                            pos = 8*k+(bit.bit_length()-1)//8
                            r = bisect_right(starts,pos)-1
                            if not lower[j][r]:
                                materialized += mask_words
                                meter.reserve(mask_words)
                            lower[j][r] |= 1<<(pos-starts[r])
                            word ^= bit
            # Keep all accumulated links charged across column workspaces.
            # Reserve below only for new entries already charged during this column.
            meter.reserve(8*(len(links)-retained)+materialized)
            retained = len(links)
            mask_storage += materialized
        meter.visit('sort_star_links', (2+len(links).bit_length())*len(links))
        meter.reserve(2*len(links))
        ordered = sorted(links)
    meter.reserve(8*len(ordered)+mask_storage)
    return lower,ordered


def decide_matrix(lower, links, matrix, meter):
    links,moves = options.prior.repair(lower,links,meter)
    graph = options.option_graph(lower,links,meter)
    if graph is None:
        return 'open',None,[]
    pairs,neighbors = graph
    selected = options.maximum_sharing(neighbors,meter)
    if selected.bit_count()<len(matrix)-len(matrix[0]):
        verdict,placement='unsat',None
    else:
        meter.visit('extract_sharing_options',(3+(len(pairs)+63)//64)*len(pairs))
        groups = [pair for i,pair in enumerate(pairs) if selected & (1<<i)]
        result = options.slots.linked.lift_groups(len(matrix),len(matrix[0]),groups,links,meter)
        if result is None:
            return 'open',None,[]
        verdict,placement = result
    # The placement already uses the repaired coordinates. Apply the same
    # permutations to the retained matrix before returning either certificate.
    for r,cycle in moves:
        with workspace(meter):
            meter.reserve(len(cycle)+2)
            meter.visit('retain_repaired_star_row', 5+5*len(cycle))
            cells=[matrix[r][j] for j in cycle]
            for i,j in enumerate(cycle):
                matrix[r][j]=cells[i-1]
    return verdict,placement,moves


def grouped_certificate(catalog,source,meter):
    """Use the cheap contiguous layout only when the observed suffix supports it."""
    last = source[-1]
    if type(last) not in (tuple,list) or len(last)<3:
        return None
    _,ids = catalog.nominate(source,meter,degrees=False)
    meter.reserve(2*len(ids)+2)
    meter.visit('read_nominated_dimensions',3*len(ids))
    shapes = {(catalog.donors[i].height,catalog.donors[i].width) for i in ids}
    if len(shapes)!=1:
        return None
    h,w = shapes.pop()
    if h<=w or h>len(source):
        return None
    for i in range(1,h+1):
        meter.visit('test_grouped_suffix',3)
        clause=source[-i]
        if type(clause) not in (tuple,list) or len(clause)!=w:
            return None
    with workspace(meter):
        literals = options.slots.ballots.demand_literals(source,h,w,meter)
        if literals is None:
            return None
        meter.reserve(12*h*w)
        meter.visit('index_option_literals',3*h*w)
        address = {-v:i for i,v in enumerate(literals)}
        proof = options.slots.ballots.grouped_proposal(source,literals,address,h,w,meter)
    if proof is not None:
        proof['format'] = options.FORMAT
        words=options.evidence_words(proof)
        meter.reserve(words)
        meter.visit('retain_target_matrix',words)
    return proof


def probe(catalog,source,limits,*,fanout=4):
    if type(fanout) is not int or fanout<1:
        raise ValueError('Invalid star fanout')
    meter = packed.Meter(history=catalog.words,limits=limits)
    result = dict(verdict='open',stage='index')
    cert = None
    try:
        if type(source) not in (list,tuple) or not source:
            raise ValueError('Invalid CNF')
        with workspace(meter):
            proof = grouped_certificate(catalog,source,meter)
            if proof is not None:
                try:
                    verdict,placement = options.classify(source,proof,meter)
                except ValueError:
                    pass
                else:
                    if verdict in ('sat','unsat'):
                        result.update(stage='grouped',verdict=verdict)
                        return dict(result,work=meter.work,peak=meter.peak),(proof,placement)
        before = meter.live
        groups,demands=index(source,meter)
        index_words=meter.live-before
        h,w = len(demands),len(demands[0])
        meter.visit('match_indexed_dimensions',4*len(catalog.donors))
        if h<=w or not any((d.height,d.width)==(h,w) for d in catalog.donors):
            raise ValueError('Unrecognized dimensions')
        result.update(stage='coordinates',index_work=meter.work)
        matrix,holes,pivot=coordinates(groups,demands,fanout,meter)
        result.update(stage='binding',unplaced_before_fill=holes,pivot_row=pivot,proposal_work=meter.work)
        lower,links=relations(groups,matrix,catalog.layouts[h],meter)
        del groups,demands
        meter.release(index_words)
        result.update(stage='sharing',cross_links=len(links),binding_work=meter.work)
        verdict,placement,moves=decide_matrix(lower,links,matrix,meter)
        result['repairs']=moves
        if verdict in ('sat','unsat'):
            result['verdict'],cert=verdict,(dict(format=options.FORMAT,matrix=matrix),placement)
    except packed.LimitReached as stop:
        result.update(stop=stop.resource,required=stop.required)
    except ValueError:
        result['rejected']=True
    return dict(result,work=meter.work,peak=meter.peak),cert
