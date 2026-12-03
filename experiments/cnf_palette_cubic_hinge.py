"""Recognize a cubic with one linear selector and generate its nearest quadratics."""
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_cubic_minimizers as minima

core = minima.core
workspace = core.anf.indexed.workspace


@dataclass(frozen=True)
class Hinge:
    selector: int
    pairs: tuple
    background: minima.LiftedQuadratic

    @property
    def count(self):
        return 1 << (1+2*len(self.pairs))

    @property
    def distance(self):
        k = self.background.edges.arity-1
        return (1 << (k-2)) - (1 << (k-2-len(self.pairs)))

    @property
    def words(self):
        limbs = (self.background.edges.arity+63)//64
        return self.background.edges.words + (2*len(self.pairs)+3)*(limbs+2)+8

    def lift(self, index, meter):
        """Return the named quadratic for one side and one translation of the paired bits."""
        if not 0 <= index < self.count:
            raise ValueError('invalid hinge explanation index')
        side = index & 1
        shift = index >> 1
        edges = self.background.edges
        limbs = (edges.arity+63)//64
        with workspace(meter):
            meter.reserve((2*edges.arity+12)*(limbs+2))
            rows = list(edges.neighbors)
            slope = self.background.slope
            constant = self.background.constant
            linear = offset = 0
            meter.visit('copy_hinge_background',edges.arity*(2+limbs))
            for left,right in self.pairs:
                meter.visit('translate_hinge_pair',12+5*limbs)
                if side:
                    slope ^= core.add_product(rows,left,right,meter,limbs)
                if shift & 1:
                    linear ^= right
                if shift & 2:
                    linear ^= left
                offset ^= int((shift & 3)==3)
                shift >>= 2
            slope ^= core.add_product(rows,self.selector,linear,meter,limbs)
            if offset:
                slope ^= self.selector
            if side:
                slope ^= linear
                constant ^= offset
            return minima.LiftedQuadratic(core.Quadratic(tuple(rows)),slope,constant)


def selector_slice(selector,columns,bits,meter,limbs):
    """Contract at a selector pivot, then verify every pair column of the exterior product."""
    pivot = selector & -selector
    rows = [columns.get(pivot|bit,0) for bit in bits]
    meter.visit('contract_selector_slice',len(bits)*(5+2*limbs))
    for i,j in combinations(range(len(bits)),2):
        meter.visit('check_selector_identity',15+7*limbs)
        column = selector if rows[i] & bits[j] else 0
        if selector & bits[i]:
            column ^= rows[j]
        if selector & bits[j]:
            column ^= rows[i]
        if column != columns.get(bits[i]|bits[j],0):
            return None
    return rows


def recover(polynomial, meter, *, slope=0, constant=0):
    """Factor a named Boolean ANF as a quadratic plus L times a sum of independent pairs."""
    k = polynomial.arity-1
    if k<0 or slope<0 or slope.bit_length()>k or constant not in (0,1):
        raise ValueError('invalid physical affine binding')
    limbs = (polynomial.arity+63)//64
    with workspace(meter):
        meter.reserve((10*k+24)*(limbs+3))
        bits = [1<<i for i in range(k)]
        background = [0]*(k+1)
        columns = {}
        for term in polynomial.terms:
            meter.visit('read_selector_polynomial',8+4*limbs)
            if term <= 0 or term.bit_length()>k or term.bit_count()<2:
                raise ValueError('expected nonlinear supports on the independent bits')
            if term.bit_count()>3:
                return None
            factors = tuple(core.set_bits(term))
            if len(factors)==2:
                a,b = factors
                background[a.bit_length()-1] ^= b
                background[b.bit_length()-1] ^= a
            else:
                for bit in factors:
                    pair = term ^ bit
                    meter.visit('build_hinge_pair_columns',9+4*limbs)
                    if pair not in columns:
                        meter.reserve(7+2*limbs)
                    columns[pair] = columns.get(pair,0) ^ bit
        # Any nonzero triple supplies three coordinates that determine all of L.
        meter.visit('find_selector_anchor',(len(columns)+1)*(4+limbs))
        anchor = next((pair | (col & -col) for pair,col in columns.items() if col),0)
        if not anchor:
            return None
        directions = [columns[anchor^bit] for bit in core.set_bits(anchor)]
        for code in range(1,8):
            selector = 0
            for i,column in enumerate(directions):
                if code & (1<<i):
                    selector ^= column
            meter.visit('try_hinge_selector',10+4*limbs)
            rows = selector_slice(selector,columns,bits,meter,limbs)
            if rows is not None:
                break
        else:
            return None
        # L times an edge also has a quadratic term if exactly one endpoint occurs in L.
        for i,adjacent in enumerate(rows):
            meter.visit('restore_selector_overlap',6+3*limbs)
            background[i] ^= adjacent & (~selector if selector & bits[i] else selector)
        # Each pivot removes two coordinates. Boolean squares contribute to the linear residue.
        pairs = []
        residue = 0
        for i in range(k):
            meter.visit('find_hinge_pair',5+limbs)
            if rows[i]:
                j = (rows[i] & -rows[i]).bit_length()-1
                left,right = rows[j],rows[i]
                pairs.append((left,right))
                residue ^= core.add_product(rows,left,right,meter,limbs)
        slope ^= core.add_product(background,selector,residue,meter,limbs)
        quadratic = minima.LiftedQuadratic(core.Quadratic(tuple(background)),slope,constant)
        return Hinge(selector,tuple(pairs),quadratic)
