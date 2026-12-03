"""Certify a two-copy distance and recover repeated cubic blocks in hidden coordinates."""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_cubic_transport as transport

symmetry = transport.symmetry
minima = symmetry.minima
core = minima.core
workspace = symmetry.indexed.workspace


def coupling_certificate(nearest, copies, meter):
    """Certify separability while adding identical copies, stopping at an inconclusive cut."""
    if copies<1:
        raise ValueError('at least one block is required')
    law = nearest.law
    r = len(law.forms)
    n = 1 << r
    with workspace(meter):
        meter.reserve((r+6)*n*3+8*r*r+20)
        rows = transport.contraction_rows(law,meter)
        # Gray-order contraction matrices. Each direction adds one coordinate slice.
        polar = [0]*r
        ranks = Counter()
        for step in range(n):
            if step:
                i = (step & -step).bit_length()-1
                polar = [a ^ b for a,b in zip(polar,rows[i])]
            meter.visit('contract_direction',r*4+3)
            basis = {}
            for row in polar:
                core.insert_row(basis,row,meter,(r+63)//64)
            ranks[len(basis)] += 1
        max_bias = n-2*(nearest.distance >> (law.arity-1-r))
        derivative_caps = sorted((n >> (k//2) for k,count in ranks.items()
                                  for _ in range(count)),reverse=True)
        meter.visit('bound_flat_energies',n*(r+4)+5*(r+1))
        energies = [(1<<h)*sum(derivative_caps[:n >> h]) for h in range(r+1)]
        # A flat in the product projects to a flat, with parallel affine
        # fibers. Its codimension splits between projection and fiber.
        prior = energies
        steps = []
        through = 1
        for m in range(2,copies+1):
            bits = r*m
            limbs = (2*bits+63)//64
            meter.reserve((r+1)*(5+3*limbs)+8)
            meter.visit('compare_coupling_ranks',(r+1)*(9+4*limbs**2))
            threshold = max_bias**(2*m)
            # At ranks one and two, signs on at most four fibers are quadratic.
            unresolved = [h for h in range(3,r+1) if prior[h]*energies[h]>=(1<<h)*threshold]
            steps.append(dict(copies=m,remaining_energy_bounds=prior,unresolved_ranks=unresolved))
            if unresolved:
                break
            through = m
            meter.visit('bound_product_flats',(r+1)**2*(5+limbs**2))
            prior = [max(energies[j]*prior[h-j] for j in range(h+1)) for h in range(r+1)]
        return dict(ranks=dict(sorted(ranks.items())),local_bias_sum=max_bias,
                    flat_energy_bounds=energies,steps=steps,certified_through=through)


def combine(columns, vector, meter, limbs):
    meter.visit('apply_binary_map',3+vector.bit_count()*(4+limbs))
    value = 0
    for bit in core.set_bits(vector):
        value ^= columns[bit.bit_length()-1]
    return value


def center(rows, meter):
    """Solve T(Px,y,z)=T(x,Py,z) for column-packed binary endomorphisms P."""
    r = len(rows)
    width = r*r
    limbs = (width+63)//64
    echelon = {}
    for i,j in combinations(range(r),2):
        for k in range(r):
            equation = (rows[j][k] << (r*i)) ^ (rows[i][k] << (r*j))
            meter.visit('assemble_centroid_equation',6+3*limbs)
            core.insert_row(echelon,equation,meter,limbs)
    pivots = sorted(echelon)
    meter.visit('order_centroid_pivots',width*(width.bit_length()+3))
    basis = []
    for free in range(width):
        if free in echelon:
            continue
        vector = 1 << free
        for p in pivots:
            meter.visit('solve_centroid_kernel',6+3*limbs)
            if core.parity(echelon[p] & vector):
                vector |= 1 << p
        basis.append(vector)
    return basis


def summands(rows,width,meter):
    """Simultaneously split by a basis of idempotents of the center."""
    r = len(rows)
    limbs = (r+63)//64
    maps = center(rows,meter)
    if len(maps)!=r//width:
        return None
    blocks = [tuple(1<<j for j in range(r))]
    mask = (1<<r)-1
    for packed in maps:
        meter.visit('decode_centroid_map',r*(4+(r*r+63)//64))
        columns = [(packed >> (r*j)) & mask for j in range(r)]
        if any(combine(columns,c,meter,limbs)!=c for c in columns):
            return None
        refined = []
        for block in blocks:
            image, kernel = {},{}
            for x in block:
                y = combine(columns,x,meter,limbs)
                core.insert_row(image,y,meter,limbs)
                core.insert_row(kernel,x^y,meter,limbs)
            for part in (image,kernel):
                if part:
                    refined.append(tuple(part.values()))
        blocks = refined
    return blocks if all(len(b)==width for b in blocks) else None


def local_terms(rows,block,meter):
    terms = []
    limbs = (len(rows)+63)//64
    for i,j in combinations(range(len(block)),2):
        contraction = 0
        for a in core.set_bits(block[i]):
            contraction ^= combine(rows[a.bit_length()-1],block[j],meter,limbs)
        for k in range(j+1,len(block)):
            meter.visit('read_summand_tensor',5+limbs)
            if core.parity(contraction & block[k]):
                terms.append((1<<i)|(1<<j)|(1<<k))
    return tuple(terms)


def dual_forms(columns,forms,meter,limbs):
    """Return coordinates in the supplied basis, composed with the physical forms."""
    r = len(columns)
    equations = [columns[j] | (1 << (r+j)) for j in range(r)]
    for i in range(r):
        key = 1<<i
        pivot = next((p for p in range(i,r) if equations[p]&key),None)
        if pivot is None:
            raise ValueError('singular decomposition')
        equations[i],equations[pivot] = equations[pivot],equations[i]
        meter.visit('invert_summand_basis',r*(6+(2*r+63)//64))
        for j in range(r):
            if j!=i and equations[j]&key:
                equations[j] ^= equations[i]
    # Row i now says e_i is the specified combination of basis columns.
    dual = []
    for j in range(r):
        meter.visit('transpose_summand_basis',r*(4+(2*r+63)//64))
        selector = sum(((v>>(r+j))&1)<<i for i,v in enumerate(equations))
        dual.append(combine(forms,selector,meter,limbs))
    return tuple(dual)


@dataclass(frozen=True)
class RecoveredBlocks:
    law: core.CubicCore
    donor: minima.NearestQuadratics
    forms: tuple
    block_donors: tuple = ()

    @property
    def donors(self):
        """One donor per block. A repeated donor is stored once."""
        return self.block_donors or (self.donor,)*len(self.forms)

    @property
    def words(self):
        limbs = (self.law.arity+63)//64
        donor_words = sum(d.words for d in {id(d):d for d in self.donors}.values())
        return self.law.words+donor_words+len(self.block_donors)+6+sum(2+len(block)*(1+limbs) for block in self.forms)

    def lift(self, choices, meter):
        """One named quadratic from one donor seed and translation per block."""
        r = len(self.donor.law.forms)
        donors = self.donors
        if len(choices)!=len(self.forms) or any(not 0<=i<len(donor.seeds) or not 0<=a<1<<r
                                               for donor,(i,a) in zip(donors,choices)):
            raise ValueError('invalid block minimizer choices')
        k = self.law.arity-1
        limbs = (k+64)//64
        with workspace(meter):
            meter.reserve((k+4)*(5+limbs)+4*len(choices))
            def value(x):
                v = self.law.value(x,meter)
                for donor,forms,(index,shift) in zip(donors,self.forms,choices):
                    meter.visit('lift_summand_error',7+((1<<r)+63)//64+r*(4+limbs))
                    z = sum(core.parity(f & x)<<i for i,f in enumerate(forms))
                    v ^= (donor.seeds[index] >> (z ^ shift)) & 1
                return v
            constant = value(0)
            linear = [value(1<<i)^constant for i in range(k)]
            slope = sum(v<<i for i,v in enumerate(linear))
            edges = [0]*(k+1)
            for i,j in combinations(range(k),2):
                meter.visit('interpolate_physical_quadratic',6+2*limbs)
                if value((1<<i)|(1<<j)) ^ constant ^ linear[i] ^ linear[j]:
                    edges[i] |= 1<<j
                    edges[j] |= 1<<i
            return minima.LiftedQuadratic(core.Quadratic(tuple(edges)),slope,constant)


def recover(law,donor,meter):
    """Recognize sums of copies of a core with scalar center, modulo a quadratic."""
    return recover_catalog(law,(donor,),meter)


def contraction_profile(law,meter):
    """Histogram of radical dimensions in the alternating contraction pencil."""
    r = len(law.forms)
    limbs = (r+63)//64
    with workspace(meter):
        meter.reserve((r+4)**2*(limbs+3))
        rows = transport.contraction_rows(law,meter)
        polar = [0]*r
        counts = [0]*(r+1)
        for step in range(1<<r):
            if step:
                i = (step & -step).bit_length()-1
                polar = [a^b for a,b in zip(polar,rows[i])]
            meter.visit('index_component_profile',4+r*(3+limbs))
            basis = {}
            for row in polar:
                core.insert_row(basis,row,meter,limbs)
            counts[r-len(basis)] += 1
        return tuple(counts)


def index_donors(catalog,meter):
    index = {}
    for donor in catalog:
        profile = contraction_profile(donor.law,meter)
        meter.reserve(len(profile)+7)
        index.setdefault(profile,[]).append(donor)
    return index


def recover_catalog(law,catalog,meter,*,index=None):
    """Recover independent scalar-center components from a catalog of equal-width donors."""
    if not catalog:
        return None
    r = len(law.forms)
    width = len(catalog[0].law.forms)
    if any(len(d.law.forms)!=width for d in catalog):
        raise ValueError('catalog requires one essential width')
    if width==0 or r==0 or r%width:
        return None
    limbs = (law.arity+63)//64
    with workspace(meter):
        # Linear equations stream into at most r^2 retained pivots.
        meter.reserve((r*r+6)*(10+3*((r*r+63)//64))+(r+8)**2*(6+limbs))
        rows = transport.contraction_rows(law,meter)
        blocks = summands(rows,width,meter)
        if blocks is None:
            return None
        columns = []
        matches = []
        for block in blocks:
            terms = local_terms(rows,block,meter)
            local = core.CubicCore(width+1,tuple(1<<i for i in range(width)),terms,None,0)
            candidates = catalog if index is None else index.get(contraction_profile(local,meter),())
            for donor in candidates:
                if len(catalog)>1:
                    meter.visit('inspect_component_donor',4)
                matrix = transport.tensor_map(donor.law,local,meter)
                if matrix is not None:
                    matches.append(donor)
                    break
            else:
                return None
            # Compose the target block section with the donor-to-target isomorphism.
            for j in range(width):
                column = (matrix >> (width*j)) & ((1<<width)-1)
                columns.append(combine(block,column,meter,limbs))
        forms = dual_forms(columns,law.forms,meter,limbs)
        bindings = tuple(forms[j:j+width] for j in range(0,r,width))
        shared = all(d is matches[0] for d in matches)
        return RecoveredBlocks(law,matches[0],bindings,() if shared else tuple(matches))
