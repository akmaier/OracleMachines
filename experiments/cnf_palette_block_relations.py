"""Find and localize extra relations among unit cubic marks at the constant residue."""
from itertools import combinations

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic


def bits(word):
    while word:
        bit = word & -word
        yield bit.bit_length()-1
        word ^= bit


class ExteriorColumns:
    """Independent formal products in U wedge E, before cyclic orbit equations."""
    def __init__(self,s,supports,layout=None):
        supports = tuple(tuple(row) for row in supports)
        self.layout = layout if layout is not None else cyclic.OrbitLayout(s)
        if self.layout.s != s or self.layout.include_clean:
            raise ValueError('expected a matching nonclean layout')
        self.layout.validate_supports(supports)
        axes = set(self.layout.indices)
        self.supports = [tuple(sorted(set(row) & axes)) for row in supports]
        self.marks = [sum(1 << d for d in row) for row in self.supports]
        k = len(self.marks)
        pivots = minor.binary_basis(self.marks)
        if len(pivots) != k:
            raise ValueError('expected independent marks modulo the clean directions')

        # Use private coordinates for a sparse triangular basis when available.
        occurrences = {}
        for row in self.supports:
            for d in row:
                occurrences[d] = occurrences.get(d,0)+1
        private = [next((d for d in row if occurrences[d] == 1),None) for row in self.supports]
        if any(d is None for d in private):
            # The first i marks restrict invertibly to their first i pivots.
            # This also produces actual unit-slope columns after dense rebasing.
            leading = {}
            for v in self.marks:
                for d,row in leading.items():
                    if (v >> d)&1:
                        v ^= row
                p = v.bit_length()-1
                leading[p] = v
            private = list(leading)
        excluded = set(private)
        internal = [1 << d for d in private]
        self.free = [d for d in self.layout.indices if d not in excluded]
        self.basis = minor.binary_basis(self.marks+[1 << d for d in self.free])
        self.products = [(i,1 << d) for i in range(k) for d in self.free]
        self.products.extend((i,internal[j]) for i,j in combinations(range(k),2))

    def columns(self):
        for i,slope in self.products:
            targets = set()
            for j in bits(slope):
                for d in self.supports[i]:
                    term = self.layout.at[d][j]
                    if term is not None:
                        targets.symmetric_difference_update((term[0],))
            yield tuple(sorted(targets))

    def slopes(self,relation):
        slopes = [0]*len(self.marks)
        for col in bits(relation):
            slot,mask = self.products[col]
            slopes[slot] ^= mask
        return slopes


def transpose(columns,row_count):
    rows = [[] for _ in range(row_count)]
    for x,column in enumerate(columns):
        for r in column:
            rows[r].append(x)
    return rows


def peel(rows,columns):
    """Express singleton variables in terms of earlier pivots and inactive variables."""
    degree = list(map(len,rows))
    buckets = [[] for _ in range(max(degree,default=0)+1)]
    for i,d in enumerate(degree):
        buckets[d].append(i)
    state = bytearray(len(columns))
    pivots, inactive, residual = [], [], []
    while True:
        for d,bucket in enumerate(buckets):
            while bucket and degree[bucket[-1]] != d:
                bucket.pop()
            if bucket:
                break
        else:
            break
        r = bucket.pop()
        if d == 0:
            residual.append(r)
            degree[r] = -1
            continue
        live = [x for x in rows[r] if not state[x]]
        if d == 1:
            x, = live
            pivots.append((r,x))
            degree[r] = -1
        else:
            # Inactivating a variable next to degree-two rows creates free pivots.
            def score(x):
                neighbors = columns[x]
                return (sum(degree[i]==2 for i in neighbors),sum(degree[i]==3 for i in neighbors),
                        sum(degree[i]>0 for i in neighbors))
            x = max(live,key=score)
            inactive.append(x)
        state[x] = 1
        for i in columns[x]:
            if degree[i]>0:
                degree[i] -= 1
                buckets[degree[i]].append(i)
    inactive.extend(x for x,v in enumerate(state) if not v)
    return pivots,inactive,residual


def build_native(directory,compiler='c++'):
    from pathlib import Path
    import subprocess
    executable = Path(directory)/'binary-border'
    source = Path(__file__).with_name('cnf_palette_binary_border.cpp')
    subprocess.run([compiler,'-O3','-std=c++17',str(source),'-o',str(executable)],check=True)
    return executable


def border_solve(rows,columns,executable,*,target=0,kernel_limit=8,budget=256 << 20):
    """Return exact rank, bounded kernel output and a verified solution for compatible RHS."""
    import subprocess
    from tempfile import TemporaryFile
    if target < 0 or target.bit_length()>len(rows) or kernel_limit<0 or budget<0:
        raise ValueError('invalid binary border target or budget')
    pivots,inactive,residual = peel(rows,columns)
    labels = {x:i for i,x in enumerate(inactive)}
    flags = target.to_bytes((len(rows)+7)//8,'little')
    def target_bit(r):
        return flags[r//8] >> (r%8) & 1
    with TemporaryFile(mode='w+') as stream:
        print(len(inactive),len(pivots),len(residual),kernel_limit,budget,file=stream)
        def equation(r,x=None):
            indices = [labels[c] for c in rows[r] if c != x]
            print(target_bit(r),len(indices),*indices,file=stream)
        for r,x in pivots:
            equation(r,x)
            labels[x] = len(labels)
        for r in residual:
            equation(r)
        stream.seek(0)
        run = subprocess.run([str(executable)],stdin=stream,stdout=subprocess.PIPE,text=True,check=True)
    lines = iter(run.stdout.splitlines())
    rank,emitted,compatible,payload,xors = map(int,next(lines).split())
    if not 0 <= rank <= min(len(residual),len(inactive)) or emitted != min(kernel_limit,len(inactive)-rank):
        raise AssertionError('invalid binary border rank header')
    def lift(rhs):
        words = list(map(int,next(lines).split()))
        if len(words) != len(inactive)//64+1 or any(w<0 or w.bit_length()>64 for w in words):
            raise AssertionError('invalid packed border result')
        values = bytearray(len(columns))
        for i,x in enumerate(inactive):
            values[x] = words[i//64] >> (i%64) & 1
        for r,x in pivots:
            values[x] = (sum(values[j] for j in rows[r]) ^ (target_bit(r) if rhs else 0)) & 1
        packed = bytearray((len(columns)+7)//8)
        for x,v in enumerate(values):
            packed[x//8] |= v << (x%8)
        for r,row in enumerate(rows):
            if sum(values[j] for j in row)%2 != (target_bit(r) if rhs else 0):
                raise AssertionError('binary border result failed original equations')
        return int.from_bytes(packed,'little')
    kernel = [lift(False) for _ in range(emitted)]
    if len(minor.binary_basis(kernel)) != len(kernel):
        raise AssertionError('dependent kernel output')
    answer = lift(True) if compatible else None
    if next(lines,None) is not None:
        raise AssertionError('unexpected binary border output')
    return dict(rank=rank+len(pivots),nullity=len(inactive)-rank,kernel=kernel,solution=answer,
                border_rows=len(residual),border_columns=len(inactive),triangular=len(pivots),
                native_payload_words=payload,panel_xor_words=xors)


def orbit_image(exterior,slopes):
    """Independently evaluate all triple coefficients from the original named slopes."""
    s = exterior.layout.s
    marks, right = [0]*s,[0]*s
    for i,(support,slope) in enumerate(zip(exterior.supports,slopes,strict=True)):
        for j in support:
            marks[j] |= 1 << i
        for j in bits(slope):
            right[j] |= 1 << i
    out = bytearray((len(exterior.layout.orbits)+7)//8)
    for n,(p,q,_,_) in enumerate(exterior.layout.orbits):
        value = 0
        for j,k in ((p,q),(q-p,s-p),(s-q,s+p-q)):
            value ^= (marks[j]&right[k]) ^ (marks[k]&right[j])
        out[n//8] |= (value.bit_count()%2) << (n%8)
    return int.from_bytes(out,'little')


def quotient_images(k,subspace):
    pivots = minor.binary_basis(subspace)
    free = [j for j in range(k) if j not in pivots]
    lifts = [1 << j for j in free]
    images = []
    for j in range(k):
        vector = 1 << j
        for p in sorted(pivots,reverse=True):
            if vector & (1 << p):
                vector ^= pivots[p][0]
        images.append(sum(((vector >> f)&1) << i for i,f in enumerate(free)))
    return images,lifts


def projection(matrix,images,size):
    """Push an alternating bivector forward along a quotient of the mark space."""
    result = [0]*size
    for i,row in enumerate(matrix):
        image = 0
        for j in bits(row):
            image ^= images[j]
        for j in bits(images[i]):
            result[j] ^= image
    return result


def alternating_factors(matrix):
    """Return one vector from each hyperbolic pair, enough to cover the bivector."""
    matrix = list(matrix)
    factors = []
    for p,row in enumerate(matrix):
        if not row:
            continue
        q = (row & -row).bit_length()-1
        x,y = matrix[q],row
        factors.append(x)
        for i in bits(x):
            matrix[i] ^= y
        for i in bits(y):
            matrix[i] ^= x
    return factors


def coordinate_cover(matrix,active):
    """Minimum vertex cover of the internal products left on optional named marks."""
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def cover(mask):
        vertices = list(bits(mask))
        if not vertices:
            return 0
        v = max(vertices,key=lambda j:(matrix[j]&mask).bit_count())
        neighbors = matrix[v]&mask
        if not neighbors:
            return 0
        picked = (1 << v) | cover(mask ^ (1 << v))
        others = neighbors | cover(mask & ~neighbors & ~(1 << v))
        return min((picked,others),key=int.bit_count)
    return cover(active)


def relation_support(exterior,slopes):
    """Minimum named and freely rebased marks supporting one nonzero formal relation."""
    k = len(exterior.marks)
    coordinates = [minor.coordinates(slope,exterior.basis) for slope in slopes]
    mixed = [v >> k for v in coordinates]
    columns = [sum(((v >> j)&1) << i for i,v in enumerate(mixed)) for j in range(len(exterior.free))]
    mandatory = [row for row,_ in minor.binary_basis(columns).values()]
    internal = [0]*k
    for i,v in enumerate(coordinates):
        for j in bits(v & ((1 << k)-1)):
            internal[i] ^= 1 << j
            internal[j] ^= 1 << i
    images,lifts = quotient_images(k,mandatory)
    paired = alternating_factors(projection(internal,images,len(lifts)))
    rebased = mandatory+[sum(lifts[i] for i in bits(v)) for v in paired]
    forced = sum(1 << i for i,v in enumerate(mixed) if v)
    named = forced | coordinate_cover(internal,((1 << k)-1)^forced)
    # Check that both returned choices really annihilate the exterior relation
    # after projection. The rank and vertex cover arguments prove minimality.
    for spanning in (rebased,[1 << j for j in bits(named)]):
        images,lifts = quotient_images(k,spanning)
        if any(cyclic.apply_polynomial(v,images) for v in mandatory):
            raise AssertionError('suggested mark span omits a mixed direction')
        if any(projection(internal,images,len(lifts))):
            raise AssertionError('suggested mark span omits an internal pair')
    return dict(mixed_rank=len(mandatory),internal_pairs=len(paired),rebased=rebased,named_mask=named)


def residue_rows(exterior):
    """The same formal exterior basis with all shifts restored for nonbinary factors."""
    return minor.minor_rows(exterior.layout,exterior.supports,selected_columns(exterior))


def selected_columns(exterior):
    return [i*(exterior.layout.s-3)+slope.bit_length()-3 for i,slope in exterior.products]


def gf4_rank(rows):
    """Rank of bit-plane rows a + w*b for w*w=w+1."""
    pivots = {}
    for a,b in rows:
        while a|b:
            p = (a|b).bit_length()-1
            coefficient = ((a >> p)&1) | (((b >> p)&1) << 1)
            if p not in pivots:
                if coefficient == 2:  # divide by w
                    a,b = a^b,a
                elif coefficient == 3:
                    a,b = b,a^b
                pivots[p] = a,b
                break
            c,d = pivots[p]
            if coefficient == 2:
                c,d = d,c^d
            elif coefficient == 3:
                c,d = c^d,c
            a,b = a^c,b^d
    return len(pivots)


def double_root_kernel(exterior,rows,kernel,dual,solve):
    """All physical relation generators at (z+1)^2, as low and high binary planes."""
    if exterior.layout.s%4 != 2:
        raise ValueError('expected constant-root multiplicity two')
    derivatives = []
    for word in kernel:
        derivatives.append(sum((sum((word >> j)&1 for j,t in row if t%2)%2) << i
                               for i,row in enumerate(rows)))
    basis = [(0,r) for r in kernel]
    # The zero constant terms are precisely epsilon times the residue kernel.
    # Lift a basis of the residue combinations whose derivative is in the image.
    compatible = {}
    for j,diff in enumerate(derivatives):
        obstruction = sum(((diff&y).bit_count()%2) << i for i,y in enumerate(dual))
        tag = 1 << j
        while obstruction:
            p = obstruction.bit_length()-1
            if p not in compatible:
                compatible[p] = obstruction,tag
                break
            value,t = compatible[p]
            obstruction ^= value
            tag ^= t
        else:
            lo = cyclic.apply_polynomial(tag,kernel)
            correction = cyclic.apply_polynomial(tag,derivatives)
            hi = solve(correction)
            if hi is None:
                raise AssertionError('compatible derivative failed to lift')
            basis.append((lo,hi))
    return basis


class FactorBorder:
    """One specialization of the exterior equations, reusable across target solves."""
    def __init__(self, exterior, factor, executable, seed):
        from functools import lru_cache
        from io import StringIO
        from random import Random

        self.s = exterior.layout.s
        self.degree = factor.bit_length()-1
        if not 1 <= self.degree <= 63:
            raise ValueError('the native border supports degrees one through 63')
        self.size = 1 << self.degree
        self.modulus,self.root = minor.residue_field(self.s,factor)
        self.factor,self.executable,self.seed = factor,executable,seed
        powers = [1]
        for _ in range(1,self.s):
            powers.append(minor.multiply(powers[-1],self.root,self.modulus))
        self.rows = []
        for terms in residue_rows(exterior):
            row = {}
            for j,t in terms:
                row[j] = row.get(j,0)^powers[t]
            self.rows.append({j:v for j,v in row.items() if v})
        self.columns = len(exterior.products)
        self.pivots,self.inactive,self.residual = peel(self.rows,transpose(self.rows,self.columns))
        self.n = len(self.inactive)
        if self.n != len(self.residual):
            raise ValueError('expected a square exterior minor')
        rng = Random(seed)
        self.perm = list(range(self.n))
        rng.shuffle(self.perm)
        self.scales,self.initial,self.dual = [],[],[]
        for _ in self.perm:
            self.scales.append(rng.randrange(1,self.size))
            self.initial.append(rng.randrange(self.size))
            self.dual.append(rng.randrange(self.size))

        pivot_values = {self.rows[r][x] for r,x in self.pivots}
        self.inverse_pivots = {c:cyclic.inverse(c,self.modulus) for c in pivot_values}
        @lru_cache(maxsize=16384)
        def normalize(c,pivot):
            return self.mul(c,self.inverse_pivots[pivot])
        labels = {x:i for i,x in enumerate(self.inactive)}
        self.tape_terms = 0
        stream = StringIO()
        for r,x in self.pivots:
            pivot = self.rows[r][x]
            terms = [(labels[j],normalize(c,pivot)) for j,c in self.rows[r].items() if j!=x]
            print(len(terms),*(f'{a} {b}' for a,b in terms),file=stream)
            self.tape_terms += len(terms)
            labels[x] = len(labels)
        for r in self.residual:
            row = self.rows[r]
            print(len(row),*(f'{labels[j]} {c}' for j,c in row.items()),file=stream)
            self.tape_terms += len(row)
        self.tape = stream.getvalue().encode()
        self.recurrence = None

    def mul(self,a,b):
        return minor.multiply(a,b,self.modulus)

    def _run(self,state,*,solve=False):
        import subprocess
        from tempfile import TemporaryFile
        mode = (2 if self.degree<=4 else 3) + 2*solve
        with TemporaryFile() as stream:
            stream.write(f'{self.n} {self.s} {self.degree} {self.modulus^self.size} {mode}\n'.encode())
            stream.write(f'{len(self.pivots)}\n'.encode())
            for i,scale,v,d in zip(self.perm,self.scales,state,self.dual,strict=True):
                stream.write(f'{i} {scale} {v} {d}\n'.encode())
            stream.write(self.tape)
            if solve:
                stream.writelines(f'{v}\n'.encode() for v in self.recurrence[1:])
            stream.seek(0)
            return subprocess.run([str(self.executable)],stdin=stream,stdout=subprocess.PIPE,
                                  check=True).stdout.splitlines()

    def _dot(self,r,values):
        total = 0
        for j,c in self.rows[r].items():
            total ^= self.mul(c,values[j])
        return total

    def _lift(self,inactive,rhs):
        original = [0]*self.columns
        for x,v in zip(self.inactive,inactive,strict=True):
            original[x] = v
        for r,x in self.pivots:
            v = self._dot(r,original)
            if rhs is not None:
                v ^= rhs[r]
            original[x] = self.mul(v,self.inverse_pivots[self.rows[r][x]])
        return original

    def _residual(self,original,rhs):
        state = [0]*self.n
        for i,r in enumerate(self.residual):
            v = self._dot(r,original)
            if rhs is not None:
                v ^= rhs[r]
            state[self.perm[i]] = self.mul(self.scales[i],v)
        return state

    def certify(self):
        from hashlib import sha256
        if not self.n:
            self.recurrence = [1]
            return dict(factor=hex(self.factor),border=0,triangular=len(self.pivots),full=True,
                        complexity=0,rank_lower_bound=len(self.pivots),tape_terms=0,seed=self.seed)
        header,*lines = self._run(self.initial)
        dimension,complexity = map(int,header.split())
        values = [int(hi)<<64 | int(lo) for hi,lo in (line.split() for line in lines)]
        recurrence,samples = values[:-2],values[-2:]
        if (dimension!=self.n or not 0<=complexity<=self.n or len(recurrence)!=complexity+1 or
                recurrence[0]!=1 or (complexity==self.n and not recurrence[-1]) or
                any(v<0 or v>=self.size for v in values)):
            raise AssertionError('invalid field border certificate')
        # Recompute the first two samples in unnormalized original coordinates.
        state = self.initial
        for expected in samples:
            state = self._residual(self._lift(state,None),None)
            value = 0
            for dual,v in zip(self.dual,state):
                value ^= self.mul(dual,v)
            if value != expected:
                raise AssertionError('shifted sample failed its original-coordinate field check')
        self.recurrence = recurrence if complexity==self.n else None
        return dict(factor=hex(self.factor),field=hex(self.modulus),root=hex(self.root),border=self.n,
                    triangular=len(self.pivots),full=complexity==self.n,complexity=complexity,
                    rank_lower_bound=len(self.pivots)+complexity,tape_terms=self.tape_terms,seed=self.seed,
                    recurrence_sha256=sha256(b''.join(v.to_bytes((self.degree+7)//8,'little')
                                                       for v in recurrence)).hexdigest(),
                    first_samples=[hex(v) for v in samples])

    def restore(self,data,expected_digest):
        """Restore lag coefficients from a previously certified identical specialization."""
        from hashlib import sha256
        width = (self.degree+7)//8
        if len(data)!=(self.n+1)*width or sha256(data).hexdigest()!=expected_digest:
            raise ValueError('recurrence does not match the saved certificate')
        recurrence = [int.from_bytes(data[i:i+width],'little') for i in range(0,len(data),width)]
        if recurrence[0]!=1 or not recurrence[-1] or any(v>=self.size for v in recurrence):
            raise ValueError('noncanonical cached recurrence')
        self.recurrence = recurrence

    def solve(self,rhs):
        """Reduce an affine RHS, invert the homogeneous border, then lift and check."""
        if self.recurrence is None:
            raise minor.MinorMiss('a full border recurrence is required')
        if len(rhs)!=len(self.rows) or any(v<0 or v>=self.size for v in rhs):
            raise ValueError('noncanonical residue target')
        inactive = [0]*self.n
        reduced = self._residual(self._lift(inactive,rhs),rhs)
        if any(reduced):
            lines = self._run(reduced,solve=True)
            inactive = [int(hi)<<64 | int(lo) for hi,lo in (line.split() for line in lines)]
            if len(inactive)!=self.n or any(v<0 or v>=self.size for v in inactive):
                raise AssertionError('invalid border inverse')
        result = self._lift(inactive,rhs)
        if any(self._dot(i,result)!=v for i,v in enumerate(rhs)):
            raise AssertionError('lift failed the original field equations')
        return result


def factor_border_probe(exterior,factor,executable,seed):
    """Shifted Krylov lower bound on the implicit residue-field border."""
    return FactorBorder(exterior,factor,executable,seed).certify()
