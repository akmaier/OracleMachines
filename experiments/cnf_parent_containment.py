"""Branchwise same-sign resolution-parent subsumption on a checked history view."""
from experiments import cnf_streamed_parent_history as history

blocks = history.blocks


def two_deletions(groups, words, meter):
    """Look up originals in the previous two width buckets, including suppressed rows."""
    last, older = {}, {}
    charge = 1 + words
    try:
        for group in groups:
            for entry in group:
                tail, mask = entry >> 4, entry & 15
                for a in blocks.bits(tail):
                    meter.visit('delete_one',charge)
                    smaller = tail ^ a
                    mask &= ~last.get(smaller,0)
                    if mask and older:
                        # The first deleted literal is the lower bit of the pair.
                        for b in blocks.bits(smaller & -a):
                            meter.visit('delete_two',charge)
                            mask &= ~older.get(smaller ^ b,0)
                            if not mask:
                                break
                    if not mask:
                        break
                if mask:
                    yield tail,mask
            meter.release(charge*len(older))
            older,last = last,{}
            for entry in group:
                meter.visit('witness_index',charge)
                meter.reserve(charge)
                last[entry >> 4] = entry & 15
    finally:
        meter.release(charge*(len(last)+len(older)))


def minimal_parents(groups, words, meter):
    """Index surviving witnesses under one of their literals, in increasing width."""
    postings = {}
    units = 0
    try:
        unit_mask = 0
        for group in groups:
            for entry in group:
                tail, mask = entry >> 4, (entry & 15) & ~unit_mask
                if not mask:
                    continue
                anchor = 0
                shortest = None
                for literal in blocks.bits(tail):
                    meter.visit('anchor_lookup',1+words)
                    bucket = postings.get(literal,())
                    if shortest is None or len(bucket)<shortest:
                        anchor,shortest = literal,len(bucket)
                    for witness in bucket:
                        meter.visit('anchored_subset',1+2*words)
                        if witness & mask and (witness >> 4) & ~tail == 0:
                            mask &= ~(witness & 15)
                            if not mask:
                                break
                    if not mask:
                        break
                if not mask:
                    continue
                yield tail,mask
                if not tail:
                    unit_mask = mask
                    continue
                if anchor not in postings:
                    meter.reserve(3+words)
                    units += 3+words
                    postings[anchor] = []
                meter.reserve(words)
                units += words
                meter.visit('witness_index',1+words)
                postings[anchor].append((tail << 4) | mask)
    finally:
        meter.release(units)


def check_supersets(groups, words, meter, gap):
    """Mark all covered longer parents by intersecting their literal ID columns."""
    limbs = (sum(map(len,groups))+63)//64
    # Width offsets, four exclusion vectors, their byte views and working vectors.
    fixed = len(groups)+1 + 20*(1+limbs)
    meter.reserve(fixed)
    units = fixed
    columns = {}
    try:
        meter.visit('width_offsets',2*len(groups))
        ends = [0]
        for group in groups:
            ends.append(ends[-1]+len(group))
        index = 0
        for group in groups:
            for entry in group:
                for lit in blocks.bits(entry >> 4):
                    if lit not in columns:
                        meter.reserve(3+words+limbs)
                        units += 3+words+limbs
                        meter.visit('column_init',limbs)
                        columns[lit] = bytearray(8*limbs)
                    meter.visit('column_set',2+words)
                    columns[lit][index//8] |= 1 << (index%8)
                index += 1
        for lit,wire in columns.items():
            meter.visit('column_pack',2*limbs)
            columns[lit] = int.from_bytes(wire,'little')
        covered = [0]*4
        for width,group in enumerate(groups):
            end = ends[-1] if gap is None else ends[min(width+gap+1,len(groups))]
            meter.visit('width_interval',1+3*limbs)
            if end == ends[width+1]:
                continue
            eligible = (1 << end) - (1 << ends[width+1])
            for witness in group:
                matches = eligible
                for lit in blocks.bits(witness >> 4):
                    meter.visit('superset_intersection',words+limbs)
                    matches &= columns[lit]
                    if not matches:
                        break
                if matches:
                    for world in blocks.WORLDS:
                        if witness & (1 << world):
                            meter.visit('covered_union',1+limbs)
                            covered[world] |= matches
        meter.visit('covered_bytes',4*(1+limbs))
        masks = [mask.to_bytes(8*limbs,'little') for mask in covered]
        index = 0
        for group in groups:
            for entry in group:
                meter.visit('covered_read',4+words)
                offset,bit = divmod(index,8)
                mask = entry & 15
                for world in blocks.WORLDS:
                    if masks[world][offset] & (1 << bit):
                        mask &= ~(1 << world)
                if mask:
                    yield entry >> 4,mask
                index += 1
    finally:
        meter.release(units)


class ContainedParents:
    """Keep neutral rows and remove only parent memberships with a strict witness."""
    def __init__(self, view, pivot, gap=None, *, checking=False):
        if gap not in (2,None) or pivot not in view.code.values():
            raise ValueError('Expected a live positive pivot and gap two or unrestricted')
        view.meter.visit('validate_pivot',len(view.code))
        self.view, self.pivot = view,pivot
        self.gap, self.checking = gap,checking

    def items(self):
        meter,words = self.view.meter,self.view.words
        signs = (self.pivot,self.pivot << 1)
        # At most n-1 nonpivot literals occur in a normalized pivot parent.
        widths = len(self.view.code)
        fixed = 8+6*widths
        meter.reserve(fixed)
        units = fixed
        sides = [[[] for _ in range(widths)] for _ in signs]
        try:
            for clause,tag in self.view.items():
                meter.visit('partition_width',1+3*words)
                if not clause & (signs[0] | signs[1]):
                    yield clause,tag
                    continue
                side = int(bool(clause & signs[1]))
                tail = clause ^ signs[side]
                meter.reserve(words)
                units += words
                sides[side][tail.bit_count()].append((tail << 4) | tag)
            for sign,groups in zip(signs,sides):
                if self.checking:
                    reduced = check_supersets(groups,words,meter,self.gap)
                elif self.gap == 2:
                    reduced = two_deletions(groups,words,meter)
                else:
                    reduced = minimal_parents(groups,words,meter)
                try:
                    for tail,mask in reduced:
                        meter.visit('parent_emit',words)
                        yield sign|tail,mask
                finally:
                    reduced.close()
                used = sum(map(len,groups))*words
                groups.clear()
                meter.release(used)
                units -= used
        finally:
            meter.release(units)
