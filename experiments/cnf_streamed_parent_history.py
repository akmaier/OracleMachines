"""Read a four-branch frontier from a checked root and retained additive clause deltas."""
from experiments import cnf_parent_blocks as blocks

packed = blocks.packed


class HistoryView:
    """Union memberships of records that survive every eliminated pivot.

    Each individual run has unique clauses. Index the smaller runs and scan
    the largest once. Consumers may request another complete charged pass.
    """
    def __init__(self, root, steps, remaining, meter):
        # The caller supplies a source-checked remaining order and canonical,
        # immutable root/delta runs. Validate their layout without copying a
        # potentially long suffix merely to find its actually used variables.
        meter.reserve(8 + 2*len(steps))
        self.pivots = {s['pivot'] for s in steps}
        if len(self.pivots) != len(steps):
            raise ValueError('Repeated historical pivot')
        meter.visit('history_plan',len(steps)+len(remaining))
        if any(type(v) is not int or v <= 0 or v in self.pivots for v in remaining):
            raise ValueError('Invalid remaining variable order')
        self.root = root
        self.steps = steps
        self.meter = meter
        self.driver = max(range(len(steps)+1),key=lambda i:len(steps[i-1]['adds']) if i else len(root))
        if len(remaining) <= blocks.MAX_VARIABLES:
            names = set(remaining)
            if len(names) != len(remaining):
                raise ValueError('Repeated remaining variable')
        else:
            # A dormant next pivot still has a valid identity in the certificate.
            names = {remaining[0]}
            for i in range(len(steps)+1):
                for row, start, _ in self.records(i):
                    meter.visit('active_alphabet',len(row)-start)
                    for j in range(start,len(row)):
                        name = abs(row[j])
                        if name not in names and len(names) == blocks.MAX_VARIABLES:
                            raise packed.LimitReached('live-variables',len(names)+1)
                        names.add(name)
            # Scan the source-checked order once to establish containment.
            meter.visit('alphabet_containment',len(remaining))
            missing = names.copy()
            for v in remaining:
                missing.discard(v)
            if missing:
                raise ValueError('Surviving literal outside the remaining order')
        meter.visit('alphabet_order',len(names)*(1+len(names).bit_length()))
        self.code = {v:1 << (2*i) for i,v in enumerate(sorted(names))}
        self.words = max(1,(2*len(names)+4+63)//64)

    def records(self, run):
        if run:
            source = self.steps[run-1]['adds']
            for entry in source:
                self.meter.visit('read_delta',len(entry))
                if not any(abs(entry[i]) in self.pivots for i in range(1,len(entry))):
                    yield entry,1,entry[0]
        else:
            for row,tag in self.root.items():
                self.meter.visit('read_root',1+len(row))
                if not any(abs(v) in self.pivots for v in row):
                    yield row,0,tag

    def encoded(self, run):
        for row,start,tag in self.records(run):
            self.meter.visit('pack_record',self.words*(1+len(row)-start))
            clause = 0
            for i in range(start,len(row)):
                lit = row[i]
                clause |= self.code[abs(lit)] << (lit < 0)
            yield clause,tag

    def items(self):
        meter = self.meter
        charge = 1+self.words
        cached = {}
        try:
            for i in range(len(self.steps)+1):
                if i == self.driver:
                    continue
                for clause,tag in self.encoded(i):
                    meter.visit('merge_record',charge)
                    if clause not in cached:
                        meter.reserve(charge)
                    cached[clause] = cached.get(clause,0) | tag
            for clause,tag in self.encoded(self.driver):
                meter.visit('merge_record',charge)
                previous = cached.pop(clause,0)
                if previous:
                    meter.release(charge)
                yield clause,tag | previous
            while cached:
                clause,tag = cached.popitem()
                meter.release(charge)
                meter.visit('emit_remainder',charge)
                yield clause,tag
        finally:
            meter.release(charge*len(cached))


def packed_dictionary(view, meter):
    bank = {}
    charge = 1 + view.words
    with meter.attempt():
        for clause,tag in view.items():
            meter.reserve(charge)
            bank[clause] = tag
    return bank


class ParentSubclauses:
    """Suppress a parent membership covered by a same-sign parent one literal shorter."""
    def __init__(self, history, pivot, checking=False):
        self.history = history
        self.signs = pivot | (pivot << 1)
        self.checking = checking

    def items(self):
        meter = self.history.meter
        charge = self.history.words+1
        parents = {}
        alphabet = 0
        try:
            for clause,tag in self.history.items():
                meter.visit('parent_partition',self.history.words)
                if clause & self.signs:
                    meter.reserve(charge)
                    parents[clause] = tag
                    alphabet |= clause
                else:
                    yield clause,tag
            if self.checking:
                # Reverse enumeration from each shorter witness. The low bits
                # always contain its original mask, even after marking it.
                for witness,encoded in parents.items():
                    for bit in blocks.bits(alphabet & ~(witness | self.signs)):
                        meter.visit('successor_probe',charge)
                        parent = witness | bit
                        if parent in parents:
                            parents[parent] |= (encoded & 15) << 4
            for clause,encoded in parents.items():
                meter.visit('parent_emit',self.history.words)
                if self.checking:
                    mask = (encoded & 15) & ~(encoded >> 4)
                else:
                    mask = encoded
                    for bit in blocks.bits(clause & ~self.signs):
                        meter.visit('subclause_probe',charge)
                        mask &= ~parents.get(clause ^ bit,0)
                        if not mask:
                            break
                if mask:
                    yield clause,mask
        finally:
            meter.release(charge*len(parents))


class DirectColumns(blocks.Columns):
    """Reuse literal postings; intersect longer right triggers only for the current witness split."""
    def containing(self, clause):
        self.meter.visit('direct_lookup',self.limbs)
        if not clause:
            return self.all
        label = clause & -clause
        mask = self.literal.get(label,0)
        for bit in blocks.bits(clause ^ label):
            if not mask:
                break
            self.meter.visit('direct_intersection',self.limbs+self.words)
            mask &= self.literal.get(bit,0)
        return mask


def write_blocks(view, pivot, stream, meter):
    """Write ordinary OMPB rows incrementally, reserving the entire retained wire payload."""
    with meter.attempt():
        data = blocks.layout(view,pivot,3,meter)
        meter.reserve(1+data.body_words)
        retained = meter.live
        columns = DirectColumns(data,meter)
        meter.visit('persist',1)
        stream.write(blocks.HEADER.pack(blocks.MAGIC,pivot.bit_length()-1,3))
        pairs = 0
        words = 0
        for parent,row in zip(data.left,blocks.discovery_rows(data,columns,meter),strict=True):
            meter.visit('pair_census',1+4*data.words)
            pairs += (row[0] | row[1] | row[2] | row[3]).bit_count()
            if pairs > meter.limits.pairs:
                raise packed.LimitReached('pairs',pairs)
            for w in blocks.WORLDS:
                if parent & (1 << w):
                    meter.visit('serialize',1+data.words)
                    stream.write(row[w].to_bytes(8*data.words,'little'))
                    words += data.words
        if words != data.body_words:
            raise AssertionError('Wrong certificate length')
        meter.release(meter.live-retained)
    return pairs
