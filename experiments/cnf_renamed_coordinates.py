"""Propose signed coordinates from surviving variable names, then check the new raw source."""
from dataclasses import dataclass

from . import cnf_coordinate_bank as prior
from . import cnf_indexed_runs as runs

rule = prior.rule
packed, workspace = rule.packed, rule.workspace


@dataclass
class Hit:
    template: int
    proof: dict
    verdict: str
    placement: list | None
    patch: dict


def candidates(bank, demand, meter):
    key = prior.row_key(demand, meter)
    if key is None:
        return []
    exact = bank.rows.get(key, ())
    meter.visit('lookup_template_marker', 3)
    if exact:
        return list(exact)
    # Inspect four cells per stored row on a marker miss. Two surviving names
    # suffice to nominate a template even if the demand has changed polarity.
    width = len(demand)
    meter.reserve(5*width + 3*len(bank.proofs))
    meter.visit('index_lookup_names', 3*width)
    names = {abs(v) for v in demand}
    positions = sorted({0, width//3, 2*width//3, width-1})
    matches = []
    for index,proof in enumerate(bank.proofs):
        matrix = proof['matrix']
        if len(matrix[0]) != width:
            continue
        support = 0
        for row in matrix:
            meter.visit('sample_stored_row', 2 + 3*len(positions))
            support = max(support, sum(abs(row[j]) in names for j in positions))
        if support >= 2:
            matches.append((-support,index))
    meter.visit('rank_partial_matches', (2+len(matches).bit_length())*len(matches))
    return [index for _,index in sorted(matches)]


def partition(bank, source, reverse, meter):
    """Validate arities once. Keep only offsets between binary runs and distinct signed demands."""
    wide, demands, ids = [], [], []
    seen = set()
    prefix_height = None
    order = reversed(source) if reverse else source
    for pos,clause in enumerate(order):
        meter.visit('partition_source_arity', 2)
        if type(clause) not in (list,tuple):
            return None
        if len(clause)==2:
            continue
        meter.reserve(2)
        wide.append(pos)
        meter.visit('normalize_source_demand', 7*len(clause)+2)
        with workspace(meter):
            meter.reserve(6*len(clause)+4)
            if any(type(x) is not int or not x for x in clause):
                return None
            literals = frozenset(clause)
            if any(-x in literals for x in literals) or literals in seen:
                continue
            if len(literals)<3:
                return None
            demand = clause if len(literals)==len(clause) else tuple(dict.fromkeys(clause))
        meter.reserve(6*len(literals)+8)
        seen.add(literals)
        demands.append(demand)
        if not ids:
            with workspace(meter):
                ids = candidates(bank,demand,meter)
            if ids:
                heights = {len(bank.proofs[index]['matrix']) for index in ids}
                meter.visit('read_candidate_heights', 3*len(ids))
                prefix_height = heights.pop() if len(heights)==1 else None
            if not ids and len(demands)==3:
                return None
        if pos+1==len(demands)==prefix_height:
            # A contiguous run of complete demands supplies a candidate already.
            # The frozen verifier validates every original record on this route.
            return None,demands,ids
    return (wide,demands,ids) if ids else None


def fill_ambiguous(source, matrix, pending, known, meter, stats, *, sample):
    """Vote only for a missing column of the target row, using known signed neighbors."""
    unresolved = {}
    for r,missing,free in pending:
        for v in missing:
            unresolved[-v] = (r,free,{})
    meter.reserve(10*len(unresolved))
    if sample:
        # A regular sparse sample of the original binary exclusions. All signed
        # constraints are reconstructed by the verifier, including unsampled ones.
        density = 4 if max(len(items) for _,items,_ in pending)>4 else 2
        step = max(2, len(source)//(density*len(matrix)*len(matrix[0])))
        for pos in range(step//2,len(source),step):
            clause = source[pos]
            meter.visit('sample_incident_exclusions', 5)
            if type(clause) not in (list,tuple) or len(clause)!=2:
                continue
            x,y = clause
            if type(x) is not int or type(y) is not int:
                return False
            for record,other in ((unresolved.get(x),y),(unresolved.get(y),x)):
                if record is None:
                    continue
                _,free,votes = record
                address = known.get(abs(other))
                j = address[1] if address is not None else None
                meter.visit('read_neighbor_column', 4)
                if j is not None and j in free:
                    if j not in votes:
                        meter.reserve(4)
                    votes[j] = votes.get(j,0) + 1
                    meter.visit('vote_missing_column', 3)

    unvoted = 0
    for r,missing,free in pending:
        with workspace(meter):
            scores = [(count,v,j) for v in missing for j,count in unresolved[-v][2].items()]
            meter.reserve(8*len(scores)+8*len(missing))
            meter.visit('order_missing_choices', (5+len(scores).bit_length())*len(scores)+6*len(missing))
            remaining = set(missing)
            for _,v,j in sorted(scores,reverse=True):
                if v in remaining and j in free:
                    matrix[r][j] = v
                    remaining.remove(v)
                    free.remove(j)
            unvoted += len(remaining)
            meter.visit('fill_unvoted_choices', 2*(2+len(remaining).bit_length())*len(remaining))
            for v,j in zip(sorted(remaining),sorted(free)):
                matrix[r][j] = v
    if stats is not None:
        stats['unvoted_cells'] = unvoted
    return True


def align(source, demands, template, meter, stats, *, sample):
    h,w = len(template),len(template[0])
    known = {}
    meter.reserve(8*h*w + 8*h)
    meter.visit('index_template_columns', 5*h*w)
    for r,row in enumerate(template):
        for j,v in enumerate(row):
            known[abs(v)] = r,j

    matrix, pending, unplaced = [None]*h, [], []
    missing_count = 0

    def place(r, row, missing):
        matrix[r] = row
        if not missing:
            return
        free = {j for j in range(w) if not row[j]}
        meter.visit('locate_missing_columns', 2*w)
        if len(missing)==1:
            row[free.pop()] = missing[0]
        else:
            meter.reserve(8*len(missing)+6)
            pending.append((r,missing,free))

    for demand in demands:
        if len(demand)!=w:
            return None
        row, missing, donor = [0]*w, [], None
        meter.visit('align_demand_cells', 7*w)
        for v in demand:
            address = known.get(abs(v))
            if address is None:
                missing.append(v)
            else:
                r,j = address
                if row[j]:
                    return None
                row[j] = v
                if donor is None:
                    donor = r
        missing_count += len(missing)
        if donor is None or matrix[donor] is not None:
            unplaced.append((row,missing))
        else:
            place(donor,row,missing)
    vacancies = [r for r,row in enumerate(matrix) if row is None]
    meter.visit('order_transported_demands', 3*h)
    for r,(row,missing) in zip(vacancies,unplaced):
        place(r,row,missing)
    if stats is not None:
        stats.update(missing_names=missing_count, ambiguous_rows=len(pending),
                     ambiguous_cells=sum(len(missing) for _,missing,_ in pending))
    if pending and not fill_ambiguous(source,matrix,pending,known,meter,stats,sample=sample):
        return None
    return dict(format=rule.FORMAT,matrix=matrix)


def encode(template, matrix, index, meter):
    """Retain signed cell differences against the chosen matrix in row-major order."""
    h,w = len(template),len(template[0])
    score = 0
    for r in range(min(h,8)):
        j = r%w
        old,new = template[r][j],matrix[r][j]
        score += (new==old) - (new==-old)
    direction = -1 if score<0 else 1
    meter.visit('choose_template_sign', 5*min(h,8))
    edits = []
    meter.reserve(6)
    for r,(old,row) in enumerate(zip(template,matrix)):
        meter.visit('compare_template_cells', (2 if direction==1 else 3)*w)
        baseline = old if direction==1 else map(int.__neg__,old)
        for j,(before,after) in enumerate(zip(baseline,row)):
            if before!=after:
                meter.visit('save_template_edit', 4)
                meter.reserve(2)
                edits.extend((r*w+j,after))
    if len(edits)>=h*w:
        meter.reserve(6+h*(3+w))
        meter.visit('retain_full_matrix', h*(3+w))
        return dict(template=index,matrix=[row.copy() for row in matrix])
    return dict(template=index,direction=direction,edits=edits)


def decode(proofs, patch):
    """Expand a stored patch for independent checking on the target CNF."""
    if type(patch) is not dict:
        raise ValueError('Invalid template patch')
    index = patch.get('template')
    if type(index) is not int or not 0<=index<len(proofs):
        raise ValueError('Invalid template index')
    template = proofs[index]['matrix']
    h,w = len(template),len(template[0])
    if set(patch)=={'template','matrix'}:
        matrix=patch['matrix']
        if type(matrix) is not list or len(matrix)!=h or any(type(row) is not list or len(row)!=w for row in matrix):
            raise ValueError('Invalid full matrix')
        return dict(format=rule.FORMAT,matrix=[row.copy() for row in matrix])
    if set(patch)!={'template','direction','edits'}:
        raise ValueError('Invalid patch fields')
    direction,edits=patch['direction'],patch['edits']
    if type(direction) is not int or direction not in (-1,1) or type(edits) is not list or len(edits)%2:
        raise ValueError('Invalid signed patch')
    matrix = [[direction*v for v in row] for row in template]
    previous = -1
    for i in range(0,len(edits),2):
        pos,value=edits[i:i+2]
        if type(pos) is not int or not previous<pos<h*w or type(value) is not int or not value:
            raise ValueError('Invalid cell edit')
        matrix[pos//w][pos%w]=value
        previous=pos
    return dict(format=rule.FORMAT,matrix=matrix)


def patch_words(patch):
    if 'edits' in patch:
        return 6+len(patch['edits'])
    return 6+sum(3+len(row) for row in patch['matrix'])


def probe(bank, source, limits, *, stats=None, sample=True, meter=None):
    """Read the target demands and verify a transient signed matrix. The bank is read-only."""
    if meter is None:
        meter = packed.Meter(history=bank.words,limits=limits)
    elif meter.live != bank.words + 512 or meter.limits != limits or meter.work:
        raise ValueError("A fresh meter must include the complete bank")
    if not bank.proofs or type(source) not in (tuple,list) or not source:
        return None,meter
    reverse = type(source[-1]) in (list,tuple) and len(source[-1])>2
    with workspace(meter):
        indexed = partition(bank,source,reverse,meter)
    if indexed is None:
        return None,meter
    wide,demands,ids = indexed
    # Demand references normally point into the input. Reserve a full extra row
    # for any normalized tuple created by removing repeated literals.
    meter.reserve(2*len(wide or ())+2*len(demands)+2*len(ids)+sum(
        len(d) for d in demands if isinstance(d,tuple)))
    for index in ids:
        template = bank.proofs[index]['matrix']
        h,w = len(template),len(template[0])
        if len(demands)!=h:
            continue
        with workspace(meter):
            meter.reserve(6+h*(3+w))
            with workspace(meter):
                proof = align(source,demands,template,meter,stats,sample=sample)
            if proof is None:
                continue
            before = meter.work
            details = {} if stats is not None else None
            if stats is not None:
                stats['proposal_work'] = before
                stats['binding'] = 'full' if wide is None else 'indexed'
            try:
                with workspace(meter):
                    if wide is None:
                        verdict,placement = rule.classify(source,proof,meter,stats=details)
                    else:
                        verdict,placement = runs.classify(source,reverse,wide,proof['matrix'],meter,details)
            except ValueError:
                continue
            if placement is not None:
                meter.reserve(h)
            checked = meter.work
            if stats is not None:
                stats['check_work'] = checked-before
            patch = encode(template,proof['matrix'],index,meter)
            if stats is not None:
                stats.update(proposal_work=before, check_work=checked-before, encode_work=meter.work-checked,
                             repair_cycles=len(details.get('moves',())))
            return Hit(index,proof,verdict,placement,patch),meter
    return None,meter
