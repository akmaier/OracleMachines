"""An exact four-cofactor projection stored as shared parent tails and right-parent bitmaps."""
from dataclasses import dataclass
from itertools import combinations
from struct import Struct

from experiments import cnf_packed_branch_projection as packed

HEADER = Struct('<4sBB')
MAGIC = b'OMPB'
WORLDS = range(4)
MAX_VARIABLES = 62  # two 64-bit words, including the four membership bits
EVEN = ((1 << (2*MAX_VARIABLES))-1)//3


def bits(word):
    while word:
        bit = word & -word
        yield bit
        word ^= bit


def subsets(clause, width):
    yield 0
    literals = tuple(bits(clause))
    for n in range(1, min(width,len(literals)) + 1):
        for subset in combinations(literals, n):
            yield sum(subset)


def opposite(bit):
    return bit << 1 if bit & EVEN else bit >> 1


@dataclass
class Layout:
    bank: dict
    pivot: int
    width: int
    left: list
    right: list
    witnesses: list
    words: int
    body_words: int
    limbs: int


def layout(bank, pivot, width, meter):
    if (type(pivot) is not int or pivot <= 0 or pivot.bit_count() != 1
            or not pivot & EVEN or pivot.bit_length() > 2*MAX_VARIABLES
            or type(width) is not int or not 0 <= width <= 3):
        raise ValueError('Expected a positive packed pivot and a witness width in 0..3')
    left, right, witnesses = [], [], []
    meter.reserve(16)
    limbs = 1
    for clause, tag in bank.items():
        if (type(clause) is not int or not 0 <= clause < (1 << (2*MAX_VARIABLES))
                or clause & (clause >> 1) & EVEN or type(tag) is not int or not 1 <= tag <= 15):
            raise ValueError('Invalid packed parent clause or membership')
        row_words = max(1,(clause.bit_length()+4+63)//64)
        limbs = max(limbs,row_words)
        meter.visit('input_scan', row_words * (3 + clause.bit_count()))
        if clause & pivot:
            bucket, tail = left, clause ^ pivot
        elif clause & (pivot << 1):
            bucket, tail = right, clause ^ (pivot << 1)
        elif clause.bit_count() <= width:
            bucket, tail = witnesses, clause
        else:
            continue
        meter.reserve(row_words)
        bucket.append((tail << 4) | tag)
    # Canonical parent IDs make the file independent of dictionary insertion order.
    for side in (left,right):
        scratch = len(side)
        meter.reserve(scratch)
        meter.visit('parent_order', limbs * scratch * (1 + scratch.bit_length()))
        side.sort()
        meter.release(scratch)
    words = (len(right) + 63) // 64
    meter.visit('body_shape', limbs * len(left))
    body_words = words * sum((row & 15).bit_count() for row in left)
    return Layout(bank, pivot, width, left, right, witnesses, words, body_words, limbs)


def encode_frontier(raw, meter, max_words):
    """Translate a checked literal bank into one- or two-word keys plus a mask slot."""
    if max_words not in (1,2):
        raise ValueError('Expected one or two parent words')
    names = set()
    for clause in raw:
        meter.visit('alphabet_scan', 1 + len(clause))
        for lit in clause:
            if abs(lit) not in names and len(names) == 32*max_words-2:
                raise packed.LimitReached('live-variables',len(names)+1)
            names.add(abs(lit))
    # Variable IDs can be sparse. The resident alphabet and sorting scratch fit
    # in the fixed 512-word allowance also used by the packed predecessor.
    meter.visit('alphabet_order', len(names)*(1 + len(names).bit_length()))
    code = {name:1 << (2*i) for i,name in enumerate(sorted(names))}
    words = max(1,(2*len(names)+4+63)//64)
    meter.reserve((words+1)*len(raw))
    bank = {}
    for clause,tag in raw.items():
        meter.visit('pack_input', words*(1 + len(clause)))
        key = 0
        for lit in clause:
            key |= code[abs(lit)] << (lit < 0)
        bank[key] = tag
    return bank,code


class Columns:
    """Literal and world postings over the canonical right-parent IDs."""
    def __init__(self, data, meter):
        # Full-width temporary masks include complements, byte conversions and row iterators.
        meter.reserve(32 * (1 + data.words))
        self.all = (1 << len(data.right)) - 1
        self.worlds = [0] * 4
        self.literal = {}
        self.intersections = {0:self.all}
        self.words = data.words
        self.meter = meter
        self.limbs = data.limbs
        # Build postings by random access to one 64-bit limb. Convert each
        # column to an integer once; every later full vector operation costs W.
        limb_columns = {}
        world_limbs = [[0]*self.words for _ in WORLDS]
        meter.reserve(4*(1 + self.words))
        meter.visit('column_initialize', 4*self.words)
        for i, row in enumerate(data.right):
            clause, tag = row >> 4, row & 15
            limb, position = divmod(i,64)
            bit = 1 << position
            for b in bits(clause):
                if b not in limb_columns:
                    meter.reserve(1 + self.limbs + self.words)
                    meter.visit('column_initialize', self.words)
                    limb_columns[b] = [0]*self.words
                meter.visit('column_limb', 2*data.limbs)
                limb_columns[b][limb] |= bit
            for w in WORLDS:
                if tag & (1 << w):
                    meter.visit('column_limb', 2*data.limbs)
                    world_limbs[w][limb] |= bit
        def join(limbs):
            meter.visit('column_pack', 2*self.words)
            wire = bytearray(8*self.words)
            for i, limb in enumerate(limbs):
                packed.WORD.pack_into(wire, 8*i, limb)
            return int.from_bytes(wire,'little')
        for label, limbs in limb_columns.items():
            meter.reserve(1 + self.limbs + self.words)
            self.literal[label] = join(limbs)
        self.worlds = [join(limbs) for limbs in world_limbs]
        meter.release((1+self.limbs+self.words)*len(limb_columns) + 4*(1+self.words))

    def containing(self, clause):
        self.meter.visit('subset_lookup', self.limbs)
        if clause not in self.intersections:
            mask = self.all
            for b in bits(clause):
                self.meter.visit('subset_intersection', self.limbs + self.words)
                mask &= self.literal.get(b,0)
                if not mask:
                    break
            self.meter.reserve(1 + self.limbs + self.words)
            self.intersections[clause] = mask
        return self.intersections[clause]

    def compatible(self, clause, tag):
        conflicts = 0
        for b in bits(clause):
            self.meter.visit('conflict_union', self.limbs + self.words)
            conflicts |= self.literal.get(opposite(b),0)
        self.meter.visit('compatible', 4 + (1+tag.bit_count()) * self.words)
        return [self.worlds[w] & ~conflicts if tag & (1 << w) else 0 for w in WORLDS]


def discovery_rows(data, columns, meter):
    # For every split D = S union T, cache the right IDs containing T.
    # Combine witnesses that have the same left trigger and active world.
    rules = {}
    for row in data.witnesses:
        clause, tag = row >> 4, row & 15
        for trigger in subsets(clause, data.width):
            meter.visit('compile_subset', data.limbs * (1 + trigger.bit_count()))
            matches = columns.containing(clause ^ trigger)
            if not matches:
                continue
            if trigger not in rules:
                meter.reserve(5 + data.limbs)
                rules[trigger] = [0] * 4
            excluded = rules[trigger]
            for w in WORLDS:
                if tag & (1 << w):
                    if not excluded[w]:
                        meter.reserve(data.words)
                    meter.visit('compile_union', 1 + data.words)
                    excluded[w] |= matches
    for row in data.left:
        tail, tag = row >> 4, row & 15
        needed = columns.compatible(tail, tag)
        for trigger in subsets(tail, data.width):
            meter.visit('trigger_lookup', data.limbs * (1 + trigger.bit_count()))
            masks = rules.get(trigger)
            if masks is not None:
                for w in WORLDS:
                    if masks[w] and needed[w]:
                        meter.visit('trigger_exclude', 1 + data.words)
                        needed[w] &= ~masks[w]
        yield needed


def verification_rows(data, columns, meter):
    # Independent of trigger discovery. For the actual left tail A, only the
    # missing literals D minus A have to occur in the right parent.
    for row in data.left:
        tail, tag = row >> 4, row & 15
        needed = columns.compatible(tail, tag)
        for witness in data.witnesses:
            meter.visit('check_witness', data.limbs)
            branch = (witness & 15) & tag
            if branch:
                matches = columns.containing((witness >> 4) & ~tail)
                if matches:
                    for w in WORLDS:
                        if branch & (1 << w) and needed[w]:
                            meter.visit('check_exclude', 1 + data.words)
                            needed[w] &= ~matches
        yield needed


@dataclass
class Relation:
    data: Layout
    body: bytearray
    pairs: int

    def rows(self):
        offset = 0
        size = 8 * self.data.words
        for parent in self.data.left:
            masks = [0] * 4
            for w in WORLDS:
                if parent & (1 << w):
                    masks[w] = int.from_bytes(self.body[offset:offset+size], 'little')
                    offset += size
            yield parent >> 4, masks

    def write(self, stream, meter):
        meter.visit('persist', 1 + self.data.body_words)
        stream.write(HEADER.pack(MAGIC, self.data.pivot.bit_length()-1, self.data.width))
        stream.write(self.body)


def project(bank, pivot, width, meter, *, certificate=None):
    """Build or cold-check a certificate. Keep successful resident state and roll back failed attempts."""
    with meter.attempt():
        data = layout(bank, pivot, width, meter)
        meter.reserve(1 + data.body_words)
        meter.visit('allocate_body', data.body_words)
        result = Relation(data, bytearray(8 * data.body_words), 0)
        if certificate is not None:
            meter.visit('read', data.body_words + 1)
            if (certificate.read(HEADER.size) != HEADER.pack(MAGIC,pivot.bit_length()-1,width)
                    or certificate.readinto(result.body) != len(result.body) or certificate.read(1)):
                raise ValueError('Incorrect parent-block header or length')
        resident = meter.live
        columns = Columns(data,meter)
        masks = (discovery_rows if certificate is None else verification_rows)(data,columns,meter)
        offset = 0
        size = 8 * data.words
        for parent, row in zip(data.left,masks,strict=True):
            tag = parent & 15
            meter.visit('pair_census', 1 + 4*data.words)
            result.pairs += (row[0] | row[1] | row[2] | row[3]).bit_count()
            if result.pairs > meter.limits.pairs:
                raise packed.LimitReached('pairs',result.pairs)
            for w in WORLDS:
                if tag & (1 << w):
                    meter.visit('body_word', 1 + data.words)
                    encoded = row[w].to_bytes(size,'little')
                    if certificate is None:
                        result.body[offset:offset+size] = encoded
                    elif result.body[offset:offset+size] != encoded:
                        raise ValueError('Incorrect branch or parent membership')
                    offset += size
        assert offset == len(result.body)
        meter.release(meter.live - resident)
        return result


def check_condition(data, bit):
    if (type(bit) is not int or bit <= 0 or bit.bit_count() != 1
            or bit.bit_length() > 2*MAX_VARIABLES or bit & (data.pivot | (data.pivot << 1))):
        raise ValueError('Expected a remaining signed literal')


def cofactor_counts(relation, variable, meter):
    """Consume both restrictions in one pass, counting edges before duplicate unions."""
    d = relation.data
    check_condition(d,variable)
    if not variable & EVEN:
        raise ValueError('Expected a positive variable')
    true_bits = (variable << 1, variable)  # false, true
    scratch = 24 * (1 + d.words)
    with meter.attempt():
        meter.reserve(scratch)
        right = [bytearray(8*d.words) for _ in true_bits]
        for i,row in enumerate(d.right):
            meter.visit('condition_right', 2+d.limbs)
            for j,bit in enumerate(true_bits):
                if not (row >> 4) & bit:
                    right[j][i//8] |= 1 << (i%8)
        meter.visit('condition_right_pack', 2*d.words)
        active_right = [int.from_bytes(r,'little') for r in right]
        neutral = [[0]*4 for _ in true_bits]
        for c,m in d.bank.items():
            meter.visit('condition_neutral',d.limbs)
            if c & (d.pivot | (d.pivot << 1)):
                continue
            for j,bit in enumerate(true_bits):
                if not c & bit:
                    meter.visit('neutral_memberships', m.bit_count())
                    for w in WORLDS:
                        neutral[j][w] += int(bool(m & (1 << w)))
        edges = [[0]*4 for _ in true_bits]
        totals = [0,0]
        for parent,(left,row) in zip(d.left,relation.rows(),strict=True):
            tag = parent & 15
            meter.visit('condition_decode', d.limbs + tag.bit_count()*d.words)
            for j,bit in enumerate(true_bits):
                if left & bit:
                    continue
                union = 0
                for w in WORLDS:
                    if tag & (1 << w):
                        meter.visit('condition_edges', 1 + 3*d.words)
                        surviving = row[w] & active_right[j]
                        edges[j][w] += surviving.bit_count()
                        union |= surviving
                meter.visit('condition_union', d.words)
                totals[j] += union.bit_count()
        meter.release(scratch)
    return [dict(distinct_pairs=n, branch_pairs=e, neutral_memberships=m)
            for n,e,m in zip(totals,edges,neutral,strict=True)]


def clauses(relation, world, true_bit=None):
    """Iterate ordinary clauses on demand, optionally in one restricted cofactor."""
    if type(world) is not int or world not in WORLDS:
        raise ValueError('Invalid world')
    if true_bit is not None:
        check_condition(relation.data,true_bit)
    satisfied = true_bit or 0
    false_bit = opposite(satisfied)
    data = relation.data
    for row,tag in data.bank.items():
        if tag & (1 << world) and not row & (data.pivot | (data.pivot << 1) | satisfied):
            yield row & ~false_bit
    for left, masks in relation.rows():
        if not left & satisfied:
            for ordinal in bits(masks[world]):
                right = data.right[ordinal.bit_length()-1] >> 4
                if not right & satisfied:
                    yield (left | right) & ~false_bit
