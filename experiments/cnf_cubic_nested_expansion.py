"""Expand a closed nested tile trace directly in the physical shore variables."""
from collections import Counter
from dataclasses import dataclass

from .cnf_cubic_cross_components import _nonzero
from .cnf_cubic_marked_cycles import FoldStats
from .cnf_cubic_shore_orbits import ShoreOrbitPlan, _finish_orbits
from .cnf_cubic_tile_words import _seeds


class PhysicalExpansion:
    def __init__(self, tiles, sign, work):
        self.tiles = tiles
        self.work = work
        self.radix = 1 << (8*tiles).bit_length()
        high = self.radix//2
        axes = self.radix**3+self.radix**2
        self.bounds = (high-1-tiles)*axes
        self.overflow = high*axes
        self.xy, p, q = _seeds(self.radix,sign)
        self.p = {key:v for key,v in p if ((key+self.bounds) & self.overflow) == 0}
        self.q = {key:v for key,v in q if ((key+self.bounds) & self.overflow) == 0}
        self.probes = self.products = self.calls = 0
        work.charge(30+len(p)+len(q))

    def multiply(self, left, right):
        self.calls += 1
        self.work.charge(2)
        if not left or not right:
            return {}
        if len(left) < len(right):
            left, right = right, left
        out = Counter()
        for delta, weight in right.items():
            self.work.charge(1+3*len(left))
            self.probes += len(left)
            for key, value in left.items():
                target = key+delta
                if (target+self.bounds) & self.overflow:
                    continue
                self.work.charge(2)
                self.products += 1
                out[target] += weight*value
        return _nonzero(out,self.work)

    def add_det(self, table, power, weight):
        self.work.charge(2)
        if 2*power > self.tiles:
            return
        start = 2*power*self.xy
        for k in range(4*power+1):
            self.work.charge(6)
            table[start+k] = table.get(start+k,0)+weight
            weight = -weight*(4*power-k)//(k+1)

    def seeds(self, depth, need_mixed):
        p, q = self.p, self.q
        for level in range(depth):
            if level+1 == depth and not need_mixed:
                return q, None
            self.work.charge(len(q))
            diff = q.copy()
            self.add_det(diff,1 << level,-2)
            joined = self.multiply(self.multiply(_nonzero(diff,self.work),p),p)
            self.add_det(joined,2 << level,2)
            p, q = q, _nonzero(joined,self.work)
        return p,q

    def evaluate(self, terms, root_size, depth):
        max_j = max(j for i,j in terms)
        self.work.charge(2*len(terms))
        p,q = self.seeds(depth,max_j > 0)
        # A single parent letter closes directly on the already compiled seed.
        if root_size == 1:
            return p
        result = {}
        for j in range(max_j,-1,-1):
            if result:
                result = self.multiply(result,q)
            row = {}
            for i in range(root_size//2-j+1):
                self.work.charge(2)
                if row:
                    row = self.multiply(self.multiply(row,p),p)
                coefficient = terms.get((i,j),0)
                if coefficient:
                    self.add_det(row,i << depth,coefficient)
            self.work.charge(2*len(row))
            for key,value in row.items():
                result[key] = result.get(key,0)+value
            result = _nonzero(result,self.work)
        return self.multiply(result,p) if root_size % 2 else result


@dataclass(frozen=True)
class SubstitutionSeedPlan(ShoreOrbitPlan):
    route = 'substitution_seed_weights'
    substitution_depth: int
    calls: int
    probes: int
    products: int


def substitution_seed_plan(depth, sign, background, common, work):
    """Close one recovered substitution block, up to cyclic rotation and letter exchange."""
    search = work.steps
    tiles = 1 << depth
    compiler = PhysicalExpansion(tiles,sign,work)
    table = compiler.evaluate({(0,0): 1},1,depth)
    plan = _finish_orbits(table,4*tiles,compiler.radix,(-1)**tiles,(-1)**tiles,background,common,
                          work,FoldStats(),search,True)
    return SubstitutionSeedPlan(**vars(plan),substitution_depth=depth,calls=compiler.calls,
                                probes=compiler.probes,products=compiler.products)
