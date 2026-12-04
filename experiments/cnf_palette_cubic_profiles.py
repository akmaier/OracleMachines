"""Generate universal cubic profiles and reuse the exact linear map for a supplied field chart."""
from itertools import combinations
from math import comb


def cubic_rank_bound(s,k):
    """Upper bound on binary cubic dimension, excluding the free lower degrees."""
    if s<4 or k<0:
        raise ValueError('expected at least four selectors and a nonnegative mark count')
    independent = min(k,s-3)
    repeated = independent*(independent-1)//2
    return min(comb(s,3),s*(s-3+independent*(s-4)-repeated))


def mark_lower_bound(s):
    """Fewest marks consistent with the clean, diagonal and repeated cross terms."""
    if s<4:
        raise ValueError('at least four selectors are required')
    return next(k for k in range(s-2) if cubic_rank_bound(s,k)==comb(s,3))


def pure_powers(s):
    """Minimum pure Frobenius marks, in addition to the free distance one."""
    if s<4:
        raise ValueError('at least four selectors are required')
    if s in (4,8):
        return () if s==4 else (2,)
    if s%2==0:
        return tuple(range(2,s//2+1,2))
    # Lift the largest symmetric sum-free middle interval from a cyclic quotient.
    m = max((d for d in range(1,s+1) if s%d==0),key=lambda d:(s//d)*((d+1)//6))
    radius = (m+1)//6
    first = (m+1)//2-radius
    return tuple(d for d in range(2,s//2+1) if not first<=d%m<m-first+1)


def orbit_partition(s,powers):
    """One representative (0,a,b) per Frobenius orbit and all its binary dimensions."""
    powers = tuple(powers)
    if s<4 or any(d<0 or d>=s for d in powers):
        raise ValueError('invalid selector width or Frobenius power')
    edges = {1}|{min(d,s-d) for d in powers}
    result = []
    for a,b in combinations(range(1,s),2):
        if (a,b)!=min((a,b),(b-a,s-a),(s-b,s+a-b)):
            continue
        gaps = (a,b-a,s-b)
        covered = any(min(g,s-g) in edges for g in gaps)
        period = s//3 if a*3==s and b==2*a else s
        result.append((a,b,period,covered))
    return result


def field_unit(s,mul):
    """Recover the multiplicative identity even in relabeled binary coordinates."""
    rows = {}
    for j in range(s):
        bit = 1 << j
        v,tag = mul(1,bit),bit
        while v and v.bit_length()-1 in rows:
            a,b = rows[v.bit_length()-1]
            v,tag = v^a,tag^b
        if not v:
            raise ValueError('multiplication by a nonzero basis vector must be invertible')
        rows[v.bit_length()-1] = v,tag
    v,unit = 1,0
    while v:
        a,b = rows[v.bit_length()-1]
        v,unit = v^a,unit^b
    return unit


def frobenius_basis(s,mul):
    bases = [tuple(1 << j for j in range(s))]
    for _ in range(1,s):
        bases.append(tuple(mul(c,c) for c in bases[-1]))
    return bases


def identify_powers(profiles,bases,unit,mul):
    """Recover scalar and exponent from basis images. Return None for a genuinely mixed map."""
    s = len(bases)
    out = []
    for row in profiles:
        if len(row)!=s or any(v<0 or v.bit_length()>s for v in row):
            raise ValueError('invalid binary-linear profile')
        c = 0
        for j in range(s):
            if (unit >> j)&1:
                c ^= row[j]
        if not c:
            out.append((0,0) if not any(row) else None)
            continue
        power = next((d for d,b in enumerate(bases) if all(mul(c,x)==y for x,y in zip(b,row))),None)
        out.append(None if power is None else (c,power))
    return out


def trace_gram(axes,mul,unit):
    s = len(axes)
    trace_mask = 0
    for j,x in enumerate(axes):
        tr = x
        for _ in range(1,s):
            x = mul(x,x)
            tr ^= x
        if tr not in (0,unit):
            raise ValueError('invalid binary-field trace')
        if tr:
            trace_mask |= 1 << j
    gram = [sum(((trace_mask&mul(x,y)).bit_count()%2)*y for y in axes) for x in axes]
    return trace_mask,gram


class CubicChart:
    """Factor the cubic equations once. Quadratic, linear and constant terms are free."""
    def __init__(self,profiles,s,mul,*,unit=None):
        profiles = tuple(tuple(row) for row in profiles)
        if s<4 or any(len(row)!=s or any(c<0 or c.bit_length()>s for c in row) for row in profiles):
            raise ValueError('invalid cubic profiles')
        self.s = s
        self.profiles = profiles
        axes = [1 << i for i in range(s)]
        unit = field_unit(s,mul) if unit is None else unit
        _,self.gram = trace_gram(axes,mul,unit)
        def dual(x):
            result = 0
            while x:
                bit = x & -x
                result ^= self.gram[bit.bit_length()-1]
                x ^= bit
            return result
        # The spare contributes t * t² * S. In the non-quadratic equations
        # it has exactly the same shape as each of the supplied marks.
        factors = self.profiles+(tuple(mul(x,x) for x in axes),)
        self.columns = len(factors)*s*s
        self.low = {0:0}
        pairs = tuple(combinations(range(s),2))
        polars = []
        for k,profile in enumerate(factors):
            diagonal = [dual(mul(x,c)) for x,c in zip(axes,profile)]
            for i,v in enumerate(diagonal):
                self.low[axes[i]] = self.low.get(axes[i],0) | (v << ((k*s+i)*s))
            polar = {}
            for a,b in pairs:
                p = dual(mul(axes[a],profile[b])^mul(axes[b],profile[a]))
                polar[a,b] = p
                m = axes[a]|axes[b]
                self.low[m] = (self.low.get(m,0) | ((diagonal[b]^p) << ((k*s+a)*s)) |
                               ((diagonal[a]^p) << ((k*s+b)*s)))
            polars.append(polar)

        pivots = {}
        self.checks = []
        self.cubics = {}
        self.row_xors = 0
        for i,(a,b,c) in enumerate(combinations(range(s),3)):
            self.cubics[axes[a]|axes[b]|axes[c]] = i
            row = 0
            for k,polar in enumerate(polars):
                row |= ((polar[a,b] << ((k*s+c)*s)) | (polar[a,c] << ((k*s+b)*s)) |
                        (polar[b,c] << ((k*s+a)*s)))
            tag = 1 << i
            while row:
                pivot = row.bit_length()-1
                if pivot not in pivots:
                    pivots[pivot] = row,tag
                    break
                x,y = pivots[pivot]
                row,tag = row^x,tag^y
                self.row_xors += 1
            else:
                self.checks.append(tag)
        self.pivots = sorted(pivots.items())
        self.codimension = len(self.checks)
        self.rank = len(self.low)+len(self.pivots)

    def coordinates(self,target_terms):
        cubic,low = 0,set()
        for term in target_terms:
            if term in self.low:
                low.symmetric_difference_update((term,))
            elif term in self.cubics:
                cubic ^= 1 << self.cubics[term]
            else:
                raise ValueError('expected cubic ANF in the supplied selector coordinates')
        return cubic,low

    def syndrome(self,cubic):
        return sum(((cubic&check).bit_count()%2) << j for j,check in enumerate(self.checks))

    def solve(self,target_terms):
        cubic,selector = self.coordinates(target_terms)
        if self.syndrome(cubic):
            return None
        slopes = 0
        for pivot,(row,tag) in self.pivots:
            slopes |= (((row&slopes).bit_count()^(tag&cubic).bit_count())&1) << pivot
        for m,row in self.low.items():
            if (row&slopes).bit_count()%2:
                selector.symmetric_difference_update((m,))
        s = self.s
        mask = (1 << s)-1
        right = [[(slopes >> ((k*s+j)*s)) & mask for j in range(s)] for k in range(len(self.profiles)+1)]
        return dict(selector_terms=sorted(selector),right_slopes=right)

    def excluded_monomial(self):
        if self.checks:
            check = self.checks[0]
            return next(m for m,i in self.cubics.items() if (check >> i)&1)
        return None


def inverse_field(x,s,mul,unit):
    """Raise a nonzero field element to 2^s - 2."""
    y = unit
    for _ in range(s-1):
        y = mul(mul(y,y),x)
    return mul(y,y)


def reciprocal_profiles(s,k,offset,mul,unit):
    if offset<=0 or (offset+k*s-1).bit_length()>s:
        raise ValueError('reciprocal indices must be distinct nonzero field coordinates')
    return [tuple(inverse_field(offset+i*s+j,s,mul,unit) for j in range(s)) for i in range(k)]


def universal_chart(s,mul,*,observe=None):
    """Try reciprocal profiles at the lower bound, then use a proved cover for this width."""
    k = mark_lower_bound(s)
    unit = field_unit(s,mul)
    for offset in (1,2,4):
        chart = CubicChart(reciprocal_profiles(s,k,offset,mul,unit),s,mul,unit=unit)
        if observe is not None:
            observe(offset,chart)
        if not chart.checks:
            return chart,('reciprocal',offset)
        del chart
    if s%2==0:
        from .cnf_palette_binomial_profiles import subfield_chart
        return subfield_chart(s,mul),('subfield',0)
    bases = frobenius_basis(s,mul)
    powers = pure_powers(s)
    chart = PowerChart([bases[d] for d in powers],bases,[(unit,d) for d in powers],unit,mul)
    return chart,('frobenius',0)


def trace_duals(gram):
    """Inverse of the symmetric binary trace pairing matrix, in physical field coordinates."""
    s = len(gram)
    rows = [v | (1 << (s+i)) for i,v in enumerate(gram)]
    for j in range(s):
        bit = 1 << j
        i = next(i for i in range(j,s) if rows[i]&bit)
        rows[j],rows[i] = rows[i],rows[j]
        for i in range(s):
            if i!=j and rows[i]&bit:
                rows[i] ^= rows[j]
    return [v >> s for v in rows]


def cubic_spectrum(terms,s,mul,conjugates,routes):
    """Contract an ANF's alternating cubic tensor with one trace-dual column first."""
    n = [[0]*s for _ in range(s)]
    dual = conjugates[0]
    low = set()
    for term in terms:
        if term<0 or term.bit_length()>s or term.bit_count()>3:
            raise ValueError('expected cubic ANF in the supplied selector coordinates')
        if term.bit_count()<3:
            low.symmetric_difference_update((term,))
            continue
        first = term & -term
        rest = term ^ first
        second = rest & -rest
        a,b,c = first.bit_length()-1,second.bit_length()-1,(rest^second).bit_length()-1
        for x,y,z in ((a,b,c),(b,c,a),(c,a,b)):
            n[x][y] ^= dual[z]
            n[y][x] ^= dual[z]
    row_cache = {}
    coeffs = []
    for d,j,_,_ in routes:
        if d not in row_cache:
            vec = conjugates[d]
            row = [0]*s
            for i,entries in enumerate(n):
                for h,v in enumerate(entries):
                    if v:
                        row[h] ^= mul(vec[i],v)
            row_cache[d] = row
        value = 0
        for x,y in zip(row_cache[d],conjugates[j]):
            if x:
                value ^= mul(x,y)
        coeffs.append(value)
    return coeffs,low


def match_selector(low,axes,factors,rows,trace_mask,mul):
    # Match the free selector on all weight-zero, one and two inputs.
    singles = []
    for i,x in enumerate(axes):
        v = 0
        for left,right in zip(factors,rows):
            v ^= mul(left[i],right[i])
        single = (mul(x,v)&trace_mask).bit_count()%2
        singles.append(single)
        if single:
            low.symmetric_difference_update((x,))
        for j in range(i):
            t = x|(1 << j)
            v = 0
            for left,right in zip(factors,rows):
                v ^= mul(left[i]^left[j],right[i]^right[j])
            if ((mul(t,v)&trace_mask).bit_count()^single^singles[j])&1:
                low.symmetric_difference_update((t,))
    return sorted(low)


class PowerChart:
    """Direct trace-orbit decoder for scaled Frobenius profiles in an arbitrary binary basis."""
    @classmethod
    def recognize(cls,profiles,s,mul,*,unit=None,bases=None):
        if s<4:
            raise ValueError('at least four selectors are required')
        profiles = tuple(tuple(row) for row in profiles)
        unit = field_unit(s,mul) if unit is None else unit
        bases = frobenius_basis(s,mul) if bases is None else bases
        specs = identify_powers(profiles,bases,unit,mul)
        if any(spec is None for spec in specs):
            return None
        return cls(profiles,bases,specs,unit,mul)

    def __init__(self,profiles,bases,specs,unit,mul):
        self.bases = bases
        self.s = s = len(bases)
        self.mul = mul
        self.specs = tuple(specs)
        self.profiles = tuple(tuple(row) for row in profiles)
        self.factors = self.profiles+(bases[1],)
        self.trace_mask,gram = trace_gram(bases[0],mul,unit)
        dual = trace_duals(gram)
        self.conjugates = [dual]
        for _ in range(1,s):
            self.conjugates.append([mul(v,v) for v in self.conjugates[-1]])
        owners = {1:(len(specs),unit)}
        for slot,(c,d) in enumerate(specs):
            if not d or d in owners:
                continue
            owners[d] = slot,inverse_field(c,s,mul,unit)
        self.routes = []
        self.codimension = 0
        for a,b,period,covered in orbit_partition(s,owners):
            if not covered:
                self.routes.append((a,b,period,None))
                self.codimension += period
                continue
            rotations = ((a,b),(b-a,s-a),(s-b,s+a-b))
            d,j = next((d,j) for x,y in rotations for d,j in ((x,y),(y,x)) if d in owners)
            self.routes.append((d,j,period,owners[d]))
        self.rank = sum(comb(s,k) for k in range(4))-self.codimension

    def spectrum(self,terms):
        return cubic_spectrum(terms,self.s,self.mul,self.conjugates,self.routes)

    def solve(self,terms):
        spectrum,low = self.spectrum(terms)
        s,mul = self.s,self.mul
        rows = [[0]*s for _ in self.factors]
        for coefficient,(_,j,_,owner) in zip(spectrum,self.routes):
            if not coefficient:
                continue
            if owner is None:
                return None
            slot,inverse = owner
            c = mul(inverse,coefficient)
            for i,x in enumerate(self.bases[j]):
                rows[slot][i] ^= mul(c,x)
        selector = match_selector(low,self.bases[0],self.factors,rows,self.trace_mask,mul)
        return dict(selector_terms=selector,right_slopes=rows)


def prepare_chart(profiles,s,mul,*,cyclic_executable=None):
    """Choose a decoder for the supplied maps in their original binary coordinates."""
    if s<4:
        raise ValueError('at least four selectors are required')
    profiles = tuple(tuple(row) for row in profiles)
    unit = field_unit(s,mul)
    bases = frobenius_basis(s,mul)
    pure = PowerChart.recognize(profiles,s,mul,unit=unit,bases=bases)
    if pure is not None:
        return pure
    from .cnf_palette_binomial_profiles import BinomialChart
    sparse = BinomialChart.recognize(profiles,s,mul,unit=unit,bases=bases,cyclic_fallback=True,
                                     cyclic_executable=cyclic_executable)
    return sparse if sparse is not None else CubicChart(profiles,s,mul,unit=unit)


def obstruction_matrix(s, check):
    """Contract a physical binary cubic parity check with the field coordinate vector."""
    if s < 4 or check < 0 or check.bit_length() > comb(s, 3):
        raise ValueError('invalid cubic parity check')
    matrix = [[0] * s for _ in range(s)]
    for bit, (a, b, c) in enumerate(combinations(range(s), 3)):
        if (check >> bit) & 1:
            matrix[b][c] ^= 1 << a
            matrix[a][c] ^= 1 << b
            matrix[a][b] ^= 1 << c
    for i in range(s):
        for j in range(i):
            matrix[i][j] = matrix[j][i]
    return matrix


def obstruction_response(matrix, profile, mul):
    """All entries vanish exactly when this mark preserves the given parity check."""
    if len(profile) != len(matrix):
        raise ValueError('the matrix and profile must have the same width')
    result = []
    for row in matrix:
        value = 0
        for a, b in zip(row, profile):
            if a and b:
                value ^= mul(a, b)
        result.append(value)
    return result
