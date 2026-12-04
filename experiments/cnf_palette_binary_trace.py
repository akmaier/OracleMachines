"""Convert coordinate ANF through degree three to full-field trace coefficients."""
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_subfield_witness as witness


def combine(terms):
    combined = {}
    for key,value in terms:
        combined[key] = combined.get(key,0)^value
    return {key:v for key,v in combined.items() if v}


class BinaryTraceChart:
    """The multiplication law and a normal generator are supplied in physical coordinates."""

    def __init__(self,s,generator,mul):
        if s<4 or not 0<generator<1<<s:
            raise ValueError('expected a field of width at least four and a normal generator')
        self.s = s
        self.mul = mul
        self.basis = cyclic.conjugate_values(generator,s,mul)
        self.pivots = minor.binary_basis(self.basis)
        if len(self.pivots)!=s or mul(self.basis[-1],self.basis[-1])!=generator:
            raise ValueError('expected a full normal basis')
        self.to_physical = witness.linear_tables(self.basis)
        # Tr is the parity of normal coordinates. Simultaneous squaring
        # preserves the pairing, so its columns are rotations of the first.
        gram = 0
        for j,b in enumerate(self.basis):
            word = minor.coordinates(mul(generator,b),self.pivots)
            gram |= (word.bit_count()%2)<<j
        self.pairing = minor.binary_basis(minor.rotate(gram,j,s) for j in range(s))
        if len(self.pairing)!=s:
            raise ValueError('degenerate field trace pairing')

    def dual(self,mask):
        """Normal word d with Tr(d t) equal to the physical parity mask on t."""
        if mask<0 or mask.bit_length()>self.s:
            raise ValueError('invalid binary functional')
        values = sum(((mask&b).bit_count()%2)<<j for j,b in enumerate(self.basis))
        return minor.coordinates(values,self.pairing)

    def cubic_coefficient(self,duals,a,b):
        """Query one full-period canonical cubic of a product of three trace functionals."""
        s = self.s
        if not 0<a<b<s or (0,a,b)!=witness.trace_orbit(s,(0,a,b))[0] or 3*a==s and b==2*a:
            raise ValueError('expected a canonical full-period cubic orbit')
        duals = tuple(duals)
        if len(duals)!=3 or any(v<0 or v.bit_length()>s for v in duals):
            raise ValueError('expected three normal-coordinate trace functionals')
        rows = [[witness.linear_image(minor.rotate(v,p,s),self.to_physical) for v in duals]
                for p in (0,a,b)]
        # The six assignments of distinct exponents to the three factors.
        x,y,z = rows
        coefficient = 0
        for i,j,k in ((0,1,2),(1,2,0),(2,0,1)):
            cofactor = self.mul(y[j],z[k])^self.mul(y[k],z[j])
            coefficient ^= self.mul(x[i],cofactor)
        return minor.coordinates(coefficient,self.pivots)

    def _products(self,terms,table,work):
        """Expand the product of a sum of traces and one binary trace functional."""
        s = self.s
        for indices,value in terms:
            for p in range(s):
                rotated = minor.rotate(value,p,s)
                v = witness.linear_image(rotated,table)
                key,h = witness.trace_orbit(s,(0,*((i+p)%s for i in indices)))
                yield key,minor.rotate(v,(-h)%s,s)
            work['coefficient_products'] += s

    def _factor_terms(self,axes,duals,tables,work,merge_pairs):
        for axis in axes:
            if axis not in duals:
                duals[axis] = self.dual(axis)
        expanded = [((0,),duals[axes[0]])]
        for j,axis in enumerate(axes[1:],1):
            if axis not in tables:
                factor = witness.linear_image(duals[axis],self.to_physical)
                columns = [minor.coordinates(self.mul(factor,b),self.pivots) for b in self.basis]
                tables[axis] = witness.linear_tables(columns)
            expanded = self._products(expanded,tables[axis],work)
            if j==1 and len(axes)==3:
                expanded = list(combine(expanded).items()) if merge_pairs else list(expanded)
                work['intermediate_pair_terms'] += len(expanded)
        return expanded

    def product_trace(self,masks):
        """Expand a product of one to three physical binary-linear functionals."""
        masks = tuple(masks)
        if not 1<=len(masks)<=3:
            raise ValueError('expected one to three parity masks')
        work = dict(coefficient_products=0,intermediate_pair_terms=0)
        return combine(self._factor_terms(masks,{},{},work,True))

    def factor_cubic(self,trace,constant=0):
        """Recover a product of three linear forms modulo degree two, or return None."""
        from .cnf_palette_trace_factors import factor_cubic
        return factor_cubic(self,trace,constant)

    def factor_pair(self,trace,constant=0):
        """Recognize the XOR of up to two products of at most three affine parities."""
        from .cnf_palette_trace_pairs import factor_pair
        return factor_pair(self,trace,constant)

    def convert(self,terms,*,merge_pairs=True):
        """Return full trace coefficients (including lower degrees), constant, and work counts.

        Input is an XOR of physical square-free monomial masks. A repeated mask cancels.
        The direct baseline delays merging the pair terms until after the cubic expansion.
        """
        active = set()
        for term in terms:
            if term<0 or term.bit_length()>self.s or term.bit_count()>3:
                raise ValueError('expected square-free binary ANF through degree three')
            active.symmetric_difference_update((term,))
        constant = int(0 in active)
        active.discard(0)
        result = {}
        duals,tables = {},{}
        work = dict(coefficient_products=0,intermediate_pair_terms=0,multiplier_tables=0)
        for mask in sorted(active):
            axes = []
            while mask:
                bit = mask & -mask
                axes.append(bit)
                mask ^= bit
            for key,v in self._factor_terms(axes,duals,tables,work,merge_pairs):
                result[key] = result.get(key,0)^v
        work['multiplier_tables'] = len(tables)
        return {key:v for key,v in result.items() if v},constant,work


def split_trace(coefficients,s):
    """Split an ANF's trace terms into the border input and the free trace selector."""
    cubic,selector = {},{}
    for key,v in coefficients.items():
        if len(key)==3:
            _,a,b = key
            cubic[a,b] = v
        elif len(key)==2:
            selector[key[1]] = v
        elif key==(0,):
            # The selector at index zero multiplies t by X_0(t)=t.
            # Tr(c t) = Tr(c^2 t^2).
            selector[0] = minor.rotate(v,1,s)
        else:
            raise ValueError('expected canonical trace terms of degree one through three')
    return cubic,selector
