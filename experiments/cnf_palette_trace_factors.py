"""Recover the binary factor space of a cubic from three Moore minors and certify its trace table."""
from dataclasses import dataclass
from itertools import combinations
from math import gcd

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_subfield_witness as witness


def canonical_terms(trace,s):
    """Choose one absolute-trace representative on short quadratic and cubic orbits."""
    result = {}
    for key,v in trace.items():
        if not 1<=len(key)<=3 or key[0]!=0 or not 0<=v<1<<s or any(i<0 or i>=s for i in key):
            raise ValueError('invalid trace term')
        if key!=witness.trace_orbit(s,key)[0]:
            raise ValueError('expected a canonical trace monomial')
        if len(key)==2 and 2*key[1]==s:
            h = s//2
            v = (v^minor.rotate(v,h,s))&((1<<h)-1)
        elif len(key)==3 and key[1]*3==s and key[2]==2*key[1]:
            v ^= minor.rotate(v,s//3,s)^minor.rotate(v,2*s//3,s)
        if v:
            result[key] = v
    return result


def propose_duals(chart,read,*,step=1):
    """Read three consecutive-row minors. Return a candidate basis in normal coordinates.

    An empty tuple means the consecutive minor vanishes. It is compatible only
    with a zero cubic top. None means the binary root space has the wrong rank.
    A nonempty proposal still needs complete verification on untrusted input.
    """
    s = chart.s
    if not 1<=step<s or gcd(s,step)!=1:
        raise ValueError('the Frobenius step must generate all conjugates')
    def coefficient(indices):
        key,h = witness.trace_orbit(s,tuple(i*step%s for i in indices))
        return minor.rotate(read(key),h,s)
    d = coefficient((0,1,2))
    if not d:
        return ()
    # Cofactor expansion of rows 0,1,2,3; the missing-first-row
    # determinant is the Frobenius shift of the missing-last-row determinant.
    words = (minor.rotate(d,step,s),coefficient((0,2,3)),coefficient((0,1,3)),d)
    scalars = [witness.linear_image(w,chart.to_physical) for w in words]
    return linearized_kernel(chart,scalars,step)


def linearized_kernel(chart,scalars,step=1):
    """Binary kernel of a physical-coefficient Frobenius polynomial at its full possible rank loss."""
    s = chart.s
    degree = len(scalars)-1
    columns = []
    for j in range(s):
        value = 0
        for i,c in enumerate(scalars):
            value ^= chart.mul(c,chart.basis[(j+i*step)%s])
        columns.append(value)
    pivots = minor.binary_basis(columns)
    if s-len(pivots)!=degree:
        return None
    independent = {tag.bit_length()-1 for _,tag in pivots.values()}
    return tuple((1<<j)^minor.coordinates(col,pivots) for j,col in enumerate(columns) if j not in independent)


def physical_basis(chart,duals):
    # Evaluate each trace functional on every coordinate vector, then put the
    # three masks in reduced echelon form to remove the choice of root basis.
    masks = []
    for word in duals:
        dual = witness.linear_image(word,chart.to_physical)
        mask = 0
        for i in range(chart.s):
            value = minor.coordinates(chart.mul(dual,1<<i),chart.pivots)
            mask |= (value.bit_count()%2)<<i
        masks.append(mask)
    rows = {i:x for i,(x,_) in minor.binary_basis(masks).items()}
    for i in sorted(rows):
        for j in rows:
            if j>i and rows[j]&(1<<i):
                rows[j] ^= rows[i]
    return tuple(rows[i] for i in sorted(rows))


def coset_syndrome(chart,masks,low,constant):
    """Identify whether the full function is one of the eight affine coset indicators."""
    if not low and not constant:
        return 7
    pairs = {(i,j):canonical_terms(chart.product_trace((masks[i],masks[j])),chart.s)
             for i,j in combinations(range(3),2)}
    singles = [chart.dual(m) for m in masks]
    for b in range(7):
        if constant!=int(b==0):
            continue
        # Expand product_i (l_i + 1 + b_i), subtract its cubic product.
        difference = {}
        for (i,j),terms in pairs.items():
            if not (b>>(3-i-j))&1:
                for key,v in terms.items():
                    difference[key] = difference.get(key,0)^v
            if not b&((1<<i)|(1<<j)):
                difference[0,] = difference.get((0,),0)^singles[3-i-j]
        if {k:v for k,v in difference.items() if v}==low:
            return b
    return None


def _linear_combination(masks,word):
    value = 0
    for i,m in enumerate(masks):
        if word&(1<<i):
            value ^= m
    return value


@dataclass
class CubicFactorization:
    """A verified coset uses its syndrome alone. Otherwise low and constant correct the product."""
    masks: tuple
    low: dict
    constant: int
    syndrome: int | None

    def homogeneous_masks(self):
        """Return three original-label homogeneous factors if the nonzero top admits them."""
        if not self.syndrome:
            return None
        rows = [r for r in range(1,8) if (r&self.syndrome).bit_count()%2]
        basis = [rows[tag.bit_length()-1] for _,tag in minor.binary_basis(rows).values()]
        return tuple(_linear_combination(self.masks,r) for r in basis)

    def coset_completion(self,s,fixed,values):
        """Count and lift models for a verified coset under a partial assignment."""
        if self.syndrome is None:
            raise ValueError('a verified affine coset is required')
        if s<0 or fixed<0 or fixed.bit_length()>s or values<0 or values&~fixed or any(m.bit_length()>s for m in self.masks):
            raise ValueError('invalid width or partial assignment')
        rhs = self.syndrome^sum(((m&values).bit_count()%2)<<i for i,m in enumerate(self.masks))
        def columns():
            for j in range(s):
                yield 0 if fixed&(1<<j) else sum(((m>>j)&1)<<i for i,m in enumerate(self.masks))
        pivots = minor.binary_basis(columns())
        try:
            model = values^minor.coordinates(rhs,pivots)
        except KeyError:
            return 0,None
        return 1<<(s-fixed.bit_count()-len(pivots)),model

    def evaluate(self,chart,label):
        if label<0 or label.bit_length()>chart.s:
            raise ValueError('label exceeds field width')
        bits = sum(((m&label).bit_count()%2)<<i for i,m in enumerate(self.masks))
        if self.syndrome is not None:
            return int(bits==self.syndrome)
        bit = self.constant^int(bool(self.masks) and bits==7)
        if not self.low:
            return bit
        normal = minor.coordinates(label,chart.pivots)
        value = 0
        for key,c in self.low.items():
            coeff = witness.linear_image(c,chart.to_physical)
            if len(key)==2:
                power = witness.linear_image(minor.rotate(normal,key[1],chart.s),chart.to_physical)
                coeff = chart.mul(coeff,power)
            value ^= coeff
        return bit^(minor.coordinates(chart.mul(label,value),chart.pivots).bit_count()%2)


def factor_cubic(chart,trace,constant=0):
    if constant not in (0,1):
        raise ValueError('expected a binary constant')
    observed = canonical_terms(trace,chart.s)
    duals = propose_duals(chart,lambda k:observed.get(k,0))
    if duals is None:
        return None
    if not duals:
        if any(len(k)==3 for k in observed):
            return None
        return CubicFactorization((),observed,constant,None)
    masks = physical_basis(chart,duals)
    product = canonical_terms(chart.product_trace(masks),chart.s)
    for k,v in product.items():
        residual = observed.get(k,0)^v
        if residual:
            if len(k)==3:
                return None
            observed[k] = residual
        else:
            observed.pop(k,None)
    if any(len(k)==3 for k in observed):
        return None
    syndrome = coset_syndrome(chart,masks,observed,constant)
    return CubicFactorization(masks,observed if syndrome is None else {},constant,syndrome)
