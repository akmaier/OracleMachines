"""List nearest quadratic error sets once per translation orbit on a recovered cubic core."""
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_cubic_core as core


@dataclass(frozen=True)
class LiftedQuadratic:
    edges: core.Quadratic
    slope: int
    constant: int

    def value(self, point, meter):
        meter.visit('lifted_quadratic_value', 4+2*((self.edges.arity+63)//64))
        return self.edges.edge_parity(point,meter) ^ core.parity(point & self.slope) ^ self.constant


@dataclass(frozen=True)
class NearestQuadratics:
    law: core.CubicCore
    distance: int
    seeds: tuple
    gray_steps: int

    @property
    def count(self):
        return len(self.seeds) << len(self.law.forms)

    @property
    def words(self):
        chunks = ((1 << len(self.law.forms))+63)//64
        return self.law.words + len(self.seeds)*(chunks+2)+8

    def lift(self, seed_index, shift, meter):
        """Return one quadratic in the physical high-bit variables."""
        if not 0 <= seed_index < len(self.seeds):
            raise ValueError('invalid quadratic seed or translation')
        return lift_error(self.law,self.seeds[seed_index],shift,meter)


def lift_error(law,error,shift,meter):
    """Interpolate a quadratic from a translated core error and lift its coefficients."""
    forms = law.forms
    n = 1 << len(forms)
    if not 0 <= shift < n:
        raise ValueError('invalid quadratic seed or translation')
    limbs = (law.arity+63)//64
    with core.anf.indexed.workspace(meter):
        meter.reserve((law.arity+8)*(limbs+2) + len(forms)*3 + (n+63)//64)
        def value(z):
            meter.visit('read_translated_error', 5+(n+63)//64)
            return law.cubic_value(z,meter) ^ ((error >> (z ^ shift)) & 1)
        constant = value(0)
        linear = [value(1 << i) ^ constant for i in range(len(forms))]
        slope = law.linear
        rows = list(law.background.neighbors) if law.background else [0]*law.arity
        meter.visit('copy_quadratic_lift', len(rows)*(limbs+2)+len(forms)*(limbs+3))
        for i,form in enumerate(forms):
            if linear[i]:
                slope ^= form
            for j in range(i):
                pair = (1 << i) | (1 << j)
                if value(pair) ^ constant ^ linear[i] ^ linear[j]:
                    slope ^= core.add_product(rows,form,forms[j],meter,limbs)
        return LiftedQuadratic(core.Quadratic(tuple(rows)),slope,constant)


def truth_axes(rank,meter):
    n = 1 << rank
    axes = []
    for i in range(rank):
        step = 1 << i
        width = 2*step
        meter.visit('build_core_truth_axis', 5+3*((width+63)//64))
        mask = ((1 << step)-1) << step
        while width < n:
            width *= 2
            meter.visit('build_core_truth_axis', 4+3*((width+63)//64))
            mask |= mask << (width//2)
        axes.append(mask)
    return axes


def nearest(law,meter):
    """Enumerate one pair-coefficient coset representative and both affine signs."""
    rank = len(law.forms)
    n = 1 << rank
    chunks = (n+63)//64
    pair_count = rank*(rank-1)//2
    limbs = (pair_count+63)//64
    with core.anf.indexed.workspace(meter):
        meter.reserve((rank+pair_count+8)*(chunks+limbs+6))
        pairs = list(combinations(range(rank),2))
        indexes = {((1 << i) | (1 << j)):q for q,(i,j) in enumerate(pairs)}
        derivatives = [0]*rank
        axes = truth_axes(rank,meter)
        residual = 0
        for term in law.triples:
            meter.visit('contract_translation_action', 24+5*limbs+4*chunks)
            bits = tuple(core.set_bits(term))
            for bit in bits:
                derivatives[bit.bit_length()-1] ^= 1 << indexes[term ^ bit]
            a,b,c = (axes[bit.bit_length()-1] for bit in bits)
            residual ^= a & b & c
        echelon = {}
        for row in derivatives:
            core.insert_row(echelon,row,meter,limbs)
        if len(echelon)!=rank:
            raise ValueError('expected an essential cubic core')
        if rank==0:
            meter.visit('rank_zero_minimizer',6)
            return NearestQuadratics(law,0,(0,),1)
        # Leave one slope and the constant free. They independently choose
        # the two signs on the halves cut by the last essential coordinate.
        changes = list(axes[:-1])
        for q,(i,j) in enumerate(pairs):
            meter.visit('construct_translation_transversal', 6+chunks)
            if q not in echelon:
                changes.append(axes[i] & axes[j])
        candidates = 1 << len(changes)
        half = n//2
        half_words = (half+63)//64
        mask = (1 << half)-1
        meter.reserve(len(changes)*(5+2*half_words))
        meter.visit('split_core_truth', (len(changes)+2)*(5+2*chunks))
        halves = [(value & mask,value >> half) for value in changes]
        low,high = residual & mask,residual >> half
        meter.visit('search_translation_transversal', candidates*(15+4*half_words+(len(changes)+63)//64))
        best = n+1
        seeds = []
        for t in range(candidates):
            if t:
                a,b = halves[(t & -t).bit_length()-1]
                low ^= a
                high ^= b
            left = low.bit_count()
            right = high.bit_count()
            distance = min(left,half-left)+min(right,half-right)
            if distance > best:
                continue
            if distance < best:
                meter.release(len(seeds)*(chunks+2))
                seeds.clear()
                best = distance
            meter.visit('select_optimal_core_signs', 12+4*half_words)
            left_options = (low,) if left<half-left else (low ^ mask,)
            right_options = (high,) if right<half-right else (high ^ mask,)
            if 2*left==half:
                left_options = (low,low ^ mask)
            if 2*right==half:
                right_options = (high,high ^ mask)
            for a in left_options:
                for b in right_options:
                    meter.reserve(chunks+2)
                    meter.visit('retain_nearest_core_seed', 4+2*chunks)
                    seeds.append(a | (b << half))
        meter.reserve(len(seeds)+4)
        return NearestQuadratics(law,best << (law.arity-1-rank),tuple(seeds),candidates)
