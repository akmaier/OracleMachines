"""Bounded suffix projection for four cofactors with at most 30 live variables."""
from array import array
from collections import Counter
from contextlib import contextmanager
from struct import Struct

from experiments.cnf_four_branch_projection import Limits

WORD = Struct('<Q')
CHUNK = 64
EVEN = 0x5555555555555555


class LimitReached(Exception):
    def __init__(self, resource, required):
        super().__init__(resource, required)
        self.resource = resource
        self.required = required


class Meter:
    """Logical words and record visits. Python allocation overhead is measured separately."""
    def __init__(self, history=0, previous_work=0, limits=Limits()):
        self.limits = limits
        self.live = self.peak = self.work = 0
        self.counts = Counter()
        self.reserve(history)
        self.visit('prefix', previous_work)
        # Fixed frame allowance covers scalar locals, iterator frames (trie depth <= 3),
        # accounting counters, the dense alphabet and its bounded sorting workspace.
        self.reserve(512)

    def reserve(self, words):
        if self.live + words > self.limits.storage:
            raise LimitReached('storage', self.live + words)
        self.live += words
        self.peak = max(self.peak, self.live)

    def release(self, words):
        self.live -= words
        assert self.live >= 0

    @contextmanager
    def attempt(self):
        """Discard uncommitted payload on a failed attempt; work and high water persist."""
        initial = self.live
        try:
            yield
        except Exception:
            self.live = initial
            raise

    def visit(self, kind, count=1):
        if self.work + count > self.limits.work:
            raise LimitReached('work', self.work + count)
        self.work += count
        self.counts[kind] += count


class Alphabet:
    def __init__(self, rows, meter):
        frequency = Counter()
        for row in rows:
            meter.visit('alphabet_scan', 1 + len(row))
            for lit in row:
                if abs(lit) not in frequency and len(frequency) == 30:
                    raise LimitReached('live-variables', 31)
                frequency[abs(lit)] += 1
        n = len(frequency)
        meter.visit('alphabet_order', n * (1 + n.bit_length()))
        self.names = sorted(frequency, key=lambda v: (frequency[v], v))
        self.code = {v: 1 << (2*i) for i, v in enumerate(self.names)}
        self.universe = (1 << (2*n)) - 1

    def pack(self, row):
        code = 0
        for lit in row:
            code |= self.code[abs(lit)] << (lit < 0)
        return code


def pack_rows(rows, alphabet, meter):
    for row, mask in rows.items():
        meter.visit('pack_input', 1 + len(row))
        if type(mask) is not int or not 1 <= mask <= 15:
            raise ValueError('Invalid branch mask')
        clause = alphabet.pack(row)
        if not clause & (clause >> 1) & EVEN:
            yield clause, mask


class WidthBins:
    """One packed word per arrival, with fixed-capacity blocks charged before use."""
    def __init__(self, meter):
        self.meter = meter
        meter.reserve(31 * 3)
        self.heads = [None] * 31

    def add(self, clause, mask):
        self.meter.visit('bin_write')
        width = clause.bit_count()
        head = self.heads[width]
        if head is None or head[1] == CHUNK:
            self.meter.reserve(CHUNK + 4)
            self.meter.visit('bin_initialize', CHUNK)
            head = [array('Q', [0]) * CHUNK, 0, head]
            self.heads[width] = head
        head[0][head[1]] = (clause << 4) | mask
        head[1] += 1

    def drain(self):
        for i in range(len(self.heads)):
            head = self.heads[i]
            self.heads[i] = None
            while head is not None:
                for j in range(head[1]):
                    self.meter.visit('bin_read')
                    word = head[0][j]
                    yield word >> 4, word & 15
                head = head[2]
                self.meter.release(CHUNK + 4)
        self.meter.release(31 * 3)


class Node:
    __slots__ = ('labels', 'children', 'rows')

    def __init__(self):
        self.labels = 0
        self.children = {}
        self.rows = []


class Witnesses:
    """Index each clause on its first three signed bits in a fixed order."""
    def __init__(self, bank, meter):
        self.bank = bank
        self.meter = meter
        self.words = 8
        meter.reserve(self.words)
        self.root = Node()

    def add(self, clause):
        node = self.root
        bits = clause
        for _ in range(3):
            if not bits:
                break
            self.meter.visit('anchor_insert')
            label = bits & -bits
            bits ^= label
            if label not in node.children:
                # Three fields, container headers and incoming key/value edge.
                self.meter.reserve(8)
                self.words += 8
                node.labels |= label
                node.children[label] = Node()
            node = node.children[label]
        self.meter.visit('posting_insert')
        self.meter.reserve(1)
        self.words += 1
        node.rows.append(clause)

    def remaining(self, clause, mask, strict=False):
        return self._search(self.root, clause, mask, strict)

    def _search(self, node, clause, missing, strict):
        self.meter.visit('index_node')
        for witness in node.rows:
            self.meter.visit('subset_word')
            if (not strict or witness != clause) and witness & clause == witness:
                missing &= ~self.bank[witness]
                if not missing:
                    return 0
        labels = node.labels & clause
        while labels:
            label = labels & -labels
            labels ^= label
            missing = self._search(node.children[label], clause, missing, strict)
            if not missing:
                break
        return missing


def candidates(bank, pivot_bit, meter, report):
    """Generate neutral rows and non-tautological compatible resolvents once per pair."""
    # Each polarity has at most 15 lists, plus mask, lengths and sum of widths.
    meter.reserve(2 * 16 * 5)
    positive, negative = {}, {}
    parents = 0
    scan = 0
    for clause, mask in bank.items():
        scan += 3 + clause.bit_count()
        meter.visit('projection_scan', 3 + clause.bit_count())
        if clause & pivot_bit:
            groups, tail = positive, clause ^ pivot_bit
        elif clause & (pivot_bit << 1):
            groups, tail = negative, clause ^ (pivot_bit << 1)
        else:
            continue
        meter.reserve(1)
        parents += 1
        if mask not in groups:
            groups[mask] = [[], 0]
        group = groups[mask]
        group[0].append(tail)
        group[1] += tail.bit_count()
    pairs = copies = pair_work = 0
    for a, (left, lw) in positive.items():
        for b, (right, rw) in negative.items():
            meter.visit('group_plan')
            common = a & b
            if common:
                count = len(left) * len(right)
                pairs += count
                copies += count * common.bit_count()
                pair_work += 3*count + len(right)*lw + len(left)*rw
    report.update(pairs=pairs, branch_pairs=copies, legacy_projection_work=(
        scan + len(positive)*len(negative) + pair_work))
    if pairs > meter.limits.pairs:
        raise LimitReached('pairs', pairs)
    # Preserve the existing conservative literal-work charge for all pairs.
    meter.visit('resolution_bound', pair_work)
    meter.visit('neutral_scan', len(bank))
    for clause, mask in bank.items():
        if not clause & (pivot_bit | (pivot_bit << 1)):
            yield clause, mask
    meter.visit('group_emit', len(positive)*len(negative))
    for a, (left, _) in positive.items():
        for b, (right, _) in negative.items():
            common = a & b
            if common:
                for x in left:
                    for y in right:
                        clause = x | y
                        if not (clause & (clause >> 1) & EVEN):
                            yield clause, common
    meter.release(parents + 2 * 16 * 5)


def construct(stream, meter):
    bins = WidthBins(meter)
    for clause, mask in stream:
        bins.add(clause, mask)
    bank = {}
    index = Witnesses(bank, meter)
    meter.reserve(1)  # retained snapshot header
    for clause, mask in bins.drain():
        mask &= ~bank.get(clause, 0)
        if mask:
            missing = index.remaining(clause, mask)
            if missing:
                if clause not in bank:
                    meter.reserve(3 + clause.bit_count())
                    index.add(clause)
                bank[clause] = bank.get(clause, 0) | missing
    meter.release(index.words)
    return bank


def write_snapshot(stream, bank, meter):
    meter.visit('write_snapshot', len(bank) + 1)
    stream.write(WORD.pack(len(bank)))
    for clause, mask in bank.items():
        stream.write(WORD.pack((clause << 4) | mask))


def load_snapshot(stream, alphabet, meter):
    def word():
        data = stream.read(WORD.size)
        if len(data) != WORD.size:
            raise ValueError('Truncated snapshot')
        meter.visit('read_snapshot')
        return WORD.unpack(data)[0]

    meter.reserve(1)
    bank = {}
    for _ in range(word()):
        packed = word()
        clause, mask = packed >> 4, packed & 15
        if (not mask or clause & ~alphabet.universe or clause & (clause >> 1) & EVEN
                or clause in bank):
            raise ValueError('Invalid or duplicate snapshot word')
        meter.reserve(3 + clause.bit_count())
        bank[clause] = mask
    return bank


def verify(stream, supplied, meter):
    """Check branchwise minimality, implication and positive support from streamed parents."""
    index = Witnesses(supplied, meter)
    for clause in supplied:
        index.add(clause)
    for clause, mask in supplied.items():
        if index.remaining(clause, mask, strict=True) != mask:
            raise ValueError('Redundant submitted membership')
    meter.reserve(2 * len(supplied))
    meter.visit('support_initialize', len(supplied))
    seen = dict.fromkeys(supplied, 0)
    for clause, mask in stream:
        meter.visit('verify_candidate')
        exact = supplied.get(clause, 0)
        if exact:
            seen[clause] |= mask & exact
        missing = mask & ~exact
        if missing and index.remaining(clause, missing):
            raise ValueError('Uncovered source membership')
    meter.visit('support_scan', len(supplied))
    if seen != supplied:
        raise ValueError('Foreign submitted membership')
    meter.release(index.words + 2 * len(supplied))
