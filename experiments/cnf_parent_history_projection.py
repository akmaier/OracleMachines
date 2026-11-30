"""Read checked additive histories with a join only on resolution parents."""
from dataclasses import replace
from itertools import chain

from experiments import cnf_parent_containment as containment
from experiments import cnf_streamed_parent_history as history

blocks, packed = history.blocks, history.packed


class ProjectionRows:
    """Layout input: unique pivot parents and short neutral witnesses from checked runs."""
    def __init__(self, view, pivot, following=None):
        self.view, self.code = view,view.code
        self.words, self.meter = view.words,view.meter
        self.meter.visit('split_pivot',2*len(self.code))
        if pivot not in self.code.values():
            raise ValueError('Expected a positive pivot in the input alphabet')
        if following is not None and (following==pivot or following not in self.code.values()):
            raise ValueError('Expected a different remaining variable')
        self.signs = pivot | (pivot << 1)
        self.pivot, self.following = pivot,following
        self.neutral_counts = None
        self.meter.reserve(16)  # descriptor and, after a scan, eight retained counts

    def items(self):
        v = self.view
        charge = 1+self.words
        scratch = 54 if self.following is not None else 0
        self.meter.reserve(scratch)
        histogram = [[0]*16 for _ in range(3)] if scratch else None
        cached = {}
        try:
            small = (i for i in range(len(v.steps)+1) if i!=v.driver)
            for run in chain(small,(v.driver,)):
                for clause,tag in v.encoded(run):
                    self.meter.visit('select_parent',self.words)
                    if not clause & self.signs:
                        if histogram is not None:
                            self.meter.visit('neutral_histogram',1+2*self.words)
                            incidence = 1 if clause & self.following else 2 if clause & (self.following<<1) else 0
                            histogram[incidence][tag] += 1
                        self.meter.visit('witness_width',self.words)
                        if clause.bit_count()<=3:
                            yield clause,tag
                        continue
                    self.meter.visit('parent_merge',charge)
                    if run==v.driver:
                        earlier = cached.pop(clause,0)
                        if earlier:
                            self.meter.release(charge)
                        yield clause,tag | earlier
                    else:
                        if clause not in cached:
                            self.meter.reserve(charge)
                        cached[clause] = cached.get(clause,0) | tag
            while cached:
                clause,tag = cached.popitem()
                self.meter.release(charge)
                self.meter.visit('remaining_parent',charge)
                yield clause,tag
            if histogram is not None:
                # At false, positive literals survive; at true, negative ones do.
                self.meter.visit('summarize_neutrals',2*4*16*3)
                self.neutral_counts = [[sum(histogram[0][tag]+histogram[side][tag]
                                           for tag in range(1,16) if tag & (1<<w))
                                       for w in blocks.WORLDS] for side in (1,2)]
        finally:
            self.meter.release(scratch+charge*len(cached))


class NeutralRows:
    """All inherited neutral memberships, including long clauses, for relation consumers."""
    def __init__(self, rows):
        self.rows = rows

    def items(self):
        rows = self.rows
        for run in range(len(rows.view.steps)+1):
            for clause,tag in rows.view.encoded(run):
                rows.meter.visit('select_neutral',rows.words)
                if not clause & rows.signs:
                    yield clause,tag


def replay(rows, stream, *, method=None):
    """Derive both the verified parents and every inherited neutral from the same history."""
    if method=='minimal':
        bank = containment.ContainedParents(rows,rows.pivot,checking=True)
    elif method=='one':
        bank = history.ParentSubclauses(rows,rows.pivot,checking=True)
    elif method is None:
        bank = rows
    else:
        raise ValueError('Unsupported parent reduction')
    relation = blocks.project(bank,rows.pivot,3,rows.meter,certificate=stream)
    relation.data.bank = NeutralRows(rows)
    relation.data.limbs = max(relation.data.limbs,rows.words)
    return relation


def cofactor_counts(relation):
    rows = relation.data.bank.rows
    if rows.neutral_counts is None:
        raise ValueError('Missing completed neutral census')
    # The bitmap decoder owns the edge counts. Neutral membership counts were
    # collected on the same source scan that produced its parent ordinals.
    meter = rows.meter
    with meter.attempt():
        meter.reserve(24)
        edges = replace(relation,data=replace(relation.data,bank={}))
        counts = blocks.cofactor_counts(edges,rows.following,meter)
        meter.visit('reuse_neutral_counts',8)
        for record,neutral in zip(counts,rows.neutral_counts,strict=True):
            record['neutral_memberships'] = neutral.copy()
        meter.release(24)
    return counts


def write_worlds(bank, pivot, stream, meter):
    """Compile one selector world's neutral exclusions at a time into the same OMPB file."""
    with meter.attempt():
        data = blocks.layout(bank,pivot,3,meter)
        meter.reserve(1+data.body_words)
        resident = meter.live
        columns = history.DirectColumns(data,meter)
        meter.reserve((1+data.words)*len(data.left))
        meter.visit('union_init',(1+data.words)*len(data.left))
        seen = [0]*len(data.left)
        meter.visit('persist')
        start = stream.tell()
        stream.write(blocks.HEADER.pack(blocks.MAGIC,pivot.bit_length()-1,3))
        pairs = written = 0
        row_bytes = 8*data.words
        for world in blocks.WORLDS:
            bit = 1 << world
            rules = {}
            units = 0
            for witness in data.witnesses:
                meter.visit('world_witness',data.limbs)
                if not witness & bit:
                    continue
                clause = witness >> 4
                for trigger in blocks.subsets(clause,data.width):
                    meter.visit('compile_subset',data.limbs*(1+trigger.bit_count()))
                    matches = columns.containing(clause ^ trigger) & columns.worlds[world]
                    meter.visit('world_matches',1+data.words)
                    if matches:
                        if trigger not in rules:
                            charge = 1+data.limbs+data.words
                            meter.reserve(charge)
                            units += charge
                        meter.visit('compile_union',1+data.words)
                        rules[trigger] = rules.get(trigger,0) | matches
            offset = start+blocks.HEADER.size
            for i,parent in enumerate(data.left):
                tag = parent & 15
                meter.visit('world_offset',2)
                if tag & bit:
                    tail = parent >> 4
                    needed = columns.worlds[world]
                    for literal in blocks.bits(tail):
                        meter.visit('world_conflict',data.limbs+data.words)
                        needed &= ~columns.literal.get(blocks.opposite(literal),0)
                    for trigger in blocks.subsets(tail,data.width):
                        if not needed:
                            break
                        meter.visit('trigger_lookup',data.limbs*(1+trigger.bit_count()))
                        if trigger in rules:
                            meter.visit('trigger_exclude',1+data.words)
                            needed &= ~rules[trigger]
                    meter.visit('pair_union',1+4*data.words)
                    pairs += (needed & ~seen[i]).bit_count()
                    if pairs>meter.limits.pairs:
                        raise packed.LimitReached('pairs',pairs)
                    seen[i] |= needed
                    slot = (tag & (bit-1)).bit_count()
                    meter.visit('seek_serialize',2+data.words)
                    stream.seek(offset+slot*row_bytes)
                    stream.write(needed.to_bytes(row_bytes,'little'))
                    written += data.words
                offset += tag.bit_count()*row_bytes
            rules.clear()
            meter.release(units)
        if written!=data.body_words:
            raise AssertionError('Incomplete parent block file')
        meter.visit('finish_stream')
        stream.seek(start+blocks.HEADER.size+8*written)
        meter.release(meter.live-resident)
    return pairs
