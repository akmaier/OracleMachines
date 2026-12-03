"""Recover the essential linear coordinates of a cubic four-symbol correction."""
from contextlib import closing
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_polynomial as anf
from .cnf_palette_quadratic import Quadratic


def set_bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def insert_row(rows, vector, meter, limbs):
    """Maintain an echelon basis indexed by leading bit."""
    while vector:
        meter.visit('eliminate_core_row', 5+3*limbs)
        key = vector.bit_length()-1
        if key not in rows:
            rows[key] = vector
            return
        vector ^= rows[key]


def parity(mask):
    return mask.bit_count()%2


def add_product(rows, left, right, meter, limbs):
    """Add the quadratic edges of two parity forms. Return their linear part."""
    meter.visit('pull_back_product', 3+3*limbs)
    for bit in set_bits(left):
        meter.visit('pull_back_product', 7+4*limbs)
        rows[bit.bit_length()-1] ^= right & ~bit
    for bit in set_bits(right):
        meter.visit('pull_back_product', 7+4*limbs)
        rows[bit.bit_length()-1] ^= left & ~bit
    return left & right


@dataclass(frozen=True)
class CubicCore(anf.ParityPlane):
    arity: int
    forms: tuple
    triples: tuple
    background: Quadratic | None
    linear: int

    @property
    def words(self):
        limbs = (self.arity+63)//64
        small = (len(self.forms)+63)//64
        graph_words = self.background.words if self.background else 0
        return graph_words + (len(self.forms)+1)*(1+limbs) + len(self.triples)*(1+small)+9

    def project(self, point, meter):
        limbs = (self.arity+63)//64
        meter.visit('project_cubic_point', 3+len(self.forms)*(4+3*limbs))
        return sum(parity(point & row) << i for i,row in enumerate(self.forms))

    def cubic_value(self, coordinates, meter):
        limbs = (len(self.forms)+63)//64
        meter.visit('evaluate_core_cubic', 3+len(self.triples)*(3+2*limbs))
        return sum((coordinates & t)==t for t in self.triples)%2

    def value(self, point, meter):
        meter.visit('evaluate_core_linear', 3+2*((self.arity+63)//64))
        quadratic = self.background.edge_parity(point,meter) if self.background else 0
        return (quadratic ^ parity(self.linear & point)
                ^ self.cubic_value(self.project(point,meter),meter))

    def _restricted(self, base, pivot, rest, slope, offset, meter):
        slope ^= self.linear
        if not self.triples and self.background:
            return self.background._restricted(base,pivot,rest,slope,offset,meter)
        n = self.arity
        limbs = (n+63)//64
        rank = len(self.forms)
        with anf.indexed.workspace(meter):
            meter.reserve((rank+8)*(4*limbs+9))
            origin = self.project(base,meter)
            def value_at(direction, image):
                point = base ^ direction
                meter.visit('query_core_section', 5+4*limbs)
                quadratic = self.background.edge_parity(point,meter) if self.background else 0
                return (quadratic ^ parity(point & slope)
                        ^ offset ^ self.cubic_value(origin ^ image,meter))
            if value_at(0,0)==0:
                return True
            if not rest:
                return False
            # The physical domain directions toggle one free bit and its parity pivot.
            echelon = {}
            section = []
            for bit in set_bits(rest):
                meter.visit('build_restricted_core', 7+4*limbs)
                direction = bit | pivot
                image = self.project(direction,meter)
                if value_at(direction,image)==0:
                    return True
                original = (direction,image)
                while image:
                    meter.visit('eliminate_restricted_core', 6+4*limbs)
                    key = image.bit_length()-1
                    if key not in echelon:
                        echelon[key] = (direction,image)
                        section.append(original)
                        break
                    lift, column = echelon[key]
                    direction ^= lift
                    image ^= column
                else:
                    # On the kernel, only the quadratic background varies. Its
                    # derivative is affine. Test its constant and all directions at once.
                    if self.background is None:
                        meter.visit('test_linear_core_fiber', 3+2*limbs)
                        if parity(direction & slope):
                            return True
                        continue
                    polar = 0
                    for active in set_bits(direction):
                        meter.visit('differentiate_core_background', 6+4*limbs)
                        polar ^= self.background.neighbors[active.bit_length()-1]
                    meter.visit('test_core_fiber', 9+8*limbs)
                    free = pivot | rest
                    if (polar & free) not in (0,free):
                        return True
                    if (self.background.edge_parity(direction,meter) ^ parity(polar & base)
                            ^ parity(direction & slope)):
                        return True
            # The function is constant on fibers. For a degree-three polynomial,
            # values through weight three in any section basis determine constancy.
            for size in (2,3):
                for columns in combinations(section,size):
                    direction = image = 0
                    meter.visit('combine_core_directions', size*(3+2*limbs))
                    for lift,column in columns:
                        direction ^= lift
                        image ^= column
                    if value_at(direction,image)==0:
                        return True
            return False


def factor(law, meter):
    """Compute F(x) = Q(x) + G(Lx), with G cubic on the least possible number of bits."""
    n = law.arity
    limbs = (n+63)//64
    with anf.indexed.workspace(meter):
        meter.reserve((n+12)*(4+4*limbs))
        k = n-1
        pair_count = k*(k-1)//2
        # A dense table charges one reference per slot and payload only for
        # occupied masks. Keep a sparse map when most pairs cannot occur.
        dense = pair_count <= 3*len(law.terms)
        packed = None
        sparse = {}
        edges = [0]*n
        for term in law.terms:
            meter.visit('read_cubic_tensor', 8+4*limbs)
            if term <= 0 or term.bit_length() >= n:
                raise ValueError('expected a monomial on the independent high coordinates')
            bits = tuple(set_bits(term))
            if len(bits)==2:
                a,b = bits
                edges[a.bit_length()-1] ^= b
                edges[b.bit_length()-1] ^= a
            elif len(bits)==3:
                if dense and packed is None:
                    meter.reserve(pair_count+2)
                    meter.visit('initialize_contraction_slots', pair_count)
                    packed = [0]*pair_count
                a,b,c = bits
                for left,right,other in ((a,b,c),(a,c,b),(b,c,a)):
                    j = right.bit_length()-1
                    index = j*(j-1)//2+left.bit_length()-1
                    meter.visit('transpose_cubic_tensor', 13+3*limbs)
                    if packed is not None:
                        if not packed[index]:
                            meter.reserve(limbs+1)
                        packed[index] ^= other
                    else:
                        if index not in sparse:
                            meter.reserve(7+limbs)
                        sparse[index] = sparse.get(index,0) ^ other
            else:
                raise ValueError('expected quadratic and cubic supports')
        echelon = {}
        vectors = sparse.values() if packed is None else packed
        meter.visit('read_contraction_slots', len(vectors)*2+1)
        for vector in vectors:
            insert_row(echelon,vector,meter,limbs)
        pivots = sorted(echelon)
        meter.visit('reduce_core_basis', (len(pivots)+1)*(len(pivots).bit_length()+3))
        for i,p in enumerate(pivots):
            bit = 1 << p
            for j in range(i+1,len(pivots)):
                q = pivots[j]
                meter.visit('reduce_core_basis', 5+4*limbs)
                if echelon[q] & bit:
                    echelon[q] ^= echelon[p]
        forms = tuple(echelon[p] for p in pivots)
        index = {p:i for i,p in enumerate(pivots)}
        pivot_bits = sum(1 << p for p in pivots)
        triples = []
        linear = 0
        for term in law.terms:
            meter.visit('section_cubic_tensor', 8+5*limbs)
            if term.bit_count()!=3 or term & ~pivot_bits:
                continue
            indices = [index[bit.bit_length()-1] for bit in set_bits(term)]
            meter.reserve(3+limbs)
            triples.append(sum(1 << i for i in indices))
            a,b,c = (forms[i] for i in indices)
            # The terms with one or two distinct indices in a*b*c are the
            # linear intersection and the three symmetric quadratic edge sets.
            linear ^= a & b & c
            add_product(edges,a & b,c,meter,limbs)
            add_product(edges,a & c,b,meter,limbs)
            add_product(edges,b & c,a,meter,limbs)
        meter.visit('retain_core_background', n*(1+limbs)+len(triples)+3)
        background = Quadratic(tuple(edges)) if any(edges) else None
        return CubicCore(n,forms,tuple(triples),background,linear)


def descriptions(table,k,meter):
    with closing(anf.descriptions(table,k,meter)) as options:
        for omitted,center,law,slope,offset in options:
            yield omitted,center,factor(law,meter),slope,offset


def recover(scopes,arity,meter):
    return anf.single.recover_count_rule(scopes,arity,meter,descriptions)
