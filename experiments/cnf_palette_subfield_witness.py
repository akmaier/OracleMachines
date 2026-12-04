"""Decode physical trace targets whose orbit coefficients lie in a supplied odd subfield."""
from . import cnf_palette_block_relations as block
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic


def pack(values,width):
    size = (width+7)//8
    return b''.join(v.to_bytes(size,'little') for v in values)


class SubfieldChart:
    """Normal-coordinate words of period d represent coefficients in GF(2^d)."""
    def __init__(self,exterior,period):
        s = exterior.layout.s
        if s%2==0 or s%3==0 or period<1 or s%period:
            raise ValueError('expected an odd width with full cubic orbits and a divisor period')
        self.s,self.period,self.exterior = s,period,exterior
        self.layout = cyclic.OrbitLayout(s,include_clean=True)

    def coordinates(self,target):
        """Route canonical trace monomials to full and nonclean orbit coordinates."""
        layout = self.layout
        residual = [0]*len(layout.orbits)
        for (a,b),v in target.items():
            if not (0<a<b<self.s and 0<=v<1<<self.period):
                raise ValueError('invalid trace term')
            i,h = layout.at[a][b]
            if h or layout.orbits[i][:2]!=(a,b):
                raise ValueError('expected a canonical orbit')
            residual[i] = v
        rhs = [v for v,orbit in zip(residual,layout.orbits) if not orbit[3]]
        return residual,rhs

    def solve_many(self,targets,binary_executable,field_executable,seed,*,recurrences=None):
        """Decode supplied trace targets, sharing one specialization at a time.

        A cache entry maps a factor to (packed lag coefficients, certified SHA-256)
        for this exact library, seed and border ordering. Every solve is checked.
        """
        targets = list(targets)
        if not targets:
            return []
        rhs = [self.coordinates(t)[1] for t in targets]
        words = [[0]*len(self.exterior.products) for _ in targets]
        for f in cyclic.rotation_factors(self.period):
            if f==3:
                solutions = (a for a,_ in binary_component(self.exterior,rhs,binary_executable))
            else:
                border = block.FactorBorder(self.exterior,f,field_executable,seed)
                if recurrences is not None and f in recurrences:
                    border.restore(*recurrences[f])
                elif not border.certify()['full']:
                    raise minor.MinorMiss(f'inconclusive border recurrence for factor {f:#x}')
                solutions = factor_solutions(border,rhs)
            for w,component in zip(words,solutions,strict=True):
                add_component(w,component,f,self.period)
        return [self.finish(t,w) for t,w in zip(targets,words)]

    def finish(self,target,words):
        """Restore named slopes, spare and quadratic selector from CRT coefficients."""
        residual,_ = self.coordinates(target)
        layout = self.layout
        slopes = [[0]*self.s for _ in range(len(self.exterior.supports)+1)]
        quadratic = {}
        for (slot,axis),v in zip(self.exterior.products,words,strict=True):
            if v<0 or v.bit_length()>self.period:
                raise ValueError('invalid normal coefficient')
            if not v:
                continue
            j = axis.bit_length()-1
            slopes[slot][j] = v
            for a in self.exterior.supports[slot]:
                if a==j:
                    # t X_j(t)^2 = t X_{j+1}(t); j <= s-2 for exterior columns.
                    quadratic[j+1] = quadratic.get(j+1,0)^v
                else:
                    i,h = layout.at[a][j]
                    residual[i] ^= minor.rotate(v,h%self.period,self.period)
        for j in layout.indices:
            term = layout.at[1][j]
            if term is not None:
                i,h = term
                slopes[-1][j] = minor.rotate(residual[i],(-h)%self.period,self.period)
                residual[i] = 0
        if any(residual):
            raise AssertionError('CRT slopes and spare failed cubic reconstruction')
        return slopes,{j:v for j,v in quadratic.items() if v}


def binary_component(exterior,targets,executable):
    """Solve the binary projection, rebuilding the binary border for each target."""
    columns = list(exterior.columns())
    rows = block.transpose(columns,len(exterior.layout.orbits))
    for rhs in targets:
        if len(rhs)!=len(rows) or any(v<0 for v in rhs):
            raise ValueError('invalid binary projection target')
        packed = bytearray((len(rhs)+7)//8)
        for i,v in enumerate(rhs):
            packed[i//8] |= (v.bit_count()%2) << (i%8)
        solved = block.border_solve(rows,columns,executable,
                                   target=int.from_bytes(packed,'little'),kernel_limit=0)
        if solved['solution'] is None:
            raise minor.MinorMiss('target misses the constant residue')
        cost = {k:solved[k] for k in ('rank','native_payload_words','panel_xor_words')}
        yield unpack_bits(solved['solution'],len(columns)),cost


def unpack_bits(word,n):
    raw = word.to_bytes((n+7)//8,'little')
    return [(raw[i//8]>>(i%8))&1 for i in range(n)]


def factor_solutions(border,targets):
    """Send all targets through one prepared and certified residue-field border."""
    powers = [1]
    for _ in range(1,border.degree):
        powers.append(border.mul(powers[-1],border.root))
    back = minor.binary_basis(powers)
    for rhs in targets:
        reduced = [minor.evaluate(cyclic.remainder(v,border.factor),powers) for v in rhs]
        if any(reduced):
            answer = border.solve(reduced)
            yield [minor.coordinates(v,back) for v in answer]
        else:
            yield [0]*border.columns


def add_component(words,component,factor,period):
    """CRT reconstruction with byte tables for the binary-linear projector."""
    projector = cyclic.primary_projector(period,factor)
    modulus = (1<<period)|1
    powers = [cyclic.remainder(projector<<i,modulus) for i in range(factor.bit_length()-1)]
    tables = linear_tables(powers)
    for i,v in zip(range(len(words)),component,strict=True):
        words[i] ^= linear_image(v,tables)


def linear_tables(columns):
    tables = []
    for i in range(0,len(columns),8):
        table = [0]
        for v in columns[i:i+8]:
            table += [a^v for a in table]
        tables.append(table)
    return tables


def linear_image(v,tables):
    out = 0
    for table in tables:
        out ^= table[v&255]
        v >>= 8
    if v:
        raise ValueError('input exceeds the linear map domain')
    return out


def normal_coordinates(generator,period,mul):
    """Recover normal-coordinate words using only the supplied physical law and generator."""
    basis = cyclic.conjugate_values(generator,period,mul)
    pivots = minor.binary_basis(basis)
    if len(pivots)!=period or mul(basis[-1],basis[-1])!=generator:
        raise ValueError('generator does not span the specified period')
    def convert(target):
        try:
            return {k:minor.coordinates(v,pivots) for k,v in target.items()}
        except KeyError as exc:
            raise ValueError('target coefficient lies outside the supplied subfield') from exc
    return convert


class OrbitTemplates:
    """Recognize combinations of Frobenius shifts using one private unit per template."""
    def __init__(self,period,templates):
        if period<1:
            raise ValueError('expected a positive coefficient period')
        self.period = period
        self.modulus = (1<<period)|1
        self.templates = [{k:v for k,v in t.items() if v} for t in templates]
        occurrences = {}
        for template in self.templates:
            for k,v in template.items():
                if v<0 or v.bit_length()>period:
                    raise ValueError('invalid template coefficient')
                occurrences[k] = occurrences.get(k,0)+1
        self.anchors = []
        for template in self.templates:
            for k,v in template.items():
                if occurrences[k]==1 and cyclic.gcd(v,self.modulus)==1:
                    self.anchors.append((k,cyclic.inverse(v,self.modulus)))
                    break
            else:
                raise ValueError('template lacks a private invertible coefficient')

    def target(self,weights):
        target = {}
        for weight,template in zip(weights,self.templates,strict=True):
            if weight<0 or weight.bit_length()>self.period:
                raise ValueError('invalid template weight')
            for k,v in template.items():
                target[k] = target.get(k,0)^minor.multiply(weight,v,self.modulus)
        return {k:v for k,v in target.items() if v}

    def recognize(self,target):
        if any(v<0 or v.bit_length()>self.period for v in target.values()):
            raise ValueError('invalid target coefficient')
        weights = [minor.multiply(target.get(k,0),inv,self.modulus) for k,inv in self.anchors]
        return weights if self.target(weights)=={k:v for k,v in target.items() if v} else None

    def compose(self,weights,witnesses):
        """Apply the recovered group-ring multipliers directly to saved slope words."""
        if len(weights)!=len(self.templates):
            raise ValueError('expected one weight per template')
        maps = []
        for w in weights:
            if w<0 or w.bit_length()>self.period:
                raise ValueError('invalid template weight')
            maps.append(linear_tables([minor.rotate(w,i,self.period) for i in range(self.period)]))
        if len(witnesses)!=len(maps):
            raise ValueError('expected one witness per template')
        result = []
        for column in zip(*witnesses,strict=True):
            v = 0
            for word,table in zip(column,maps):
                v ^= linear_image(word,table)
            result.append(v)
        return result


def trace_polynomial(s,period,supports,slopes,quadratic):
    """Expand actual trace products, carry repeated powers, and coalesce conjugate monomials."""
    coefficients = {}
    def add(indices,v):
        powers = set()
        for i in indices:
            while i in powers:
                powers.remove(i)
                i = (i+1)%s
            powers.add(i)
        canonical,h = min((tuple(sorted((i-k)%s for i in powers)),k) for k in powers)
        coefficient = minor.rotate(v,(-h)%period,period)
        coefficients[canonical] = coefficients.get(canonical,0)^coefficient
    for support,row in zip([*supports,(1,)],slopes,strict=True):
        if len(row)!=s:
            raise ValueError('incorrect physical slope width')
        for j,v in enumerate(row):
            if v:
                for a in support:
                    add((0,a,j),v)
    for j,v in quadratic.items():
        add((0,j),v)
    return {k:v for k,v in coefficients.items() if v}
