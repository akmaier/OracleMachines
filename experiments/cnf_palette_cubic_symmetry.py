"""Generate nearest cubic error sets by translations and verified linear symmetries."""
from collections import Counter, deque
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_cubic_minimizers as minima
from .cnf_palette_cubic_core import set_bits

indexed = minima.core.anf.indexed


def translate(table, shift, axes, meter):
    chunks = ((1 << len(axes))+63)//64
    for bit in set_bits(shift):
        meter.visit('translate_cubic_error', 6+5*chunks)
        upper = axes[bit.bit_length()-1]
        table = ((table & upper) >> bit) | ((table << bit) & upper)
    return table


def parity_tables(axes, meter):
    chunks = ((1 << len(axes))+63)//64
    values = [0]
    for axis in axes:
        meter.visit('tabulate_core_parities', len(values)*(3+chunks))
        values += [v ^ axis for v in values]
    return values


@dataclass(frozen=True)
class TranslationSection:
    pairs: tuple
    # Inverse of the pivot-coefficient map, one shift for each syndrome bit.
    inverse: tuple

    @classmethod
    def from_law(cls,law,meter):
        rank = len(law.forms)
        pairs = list(combinations(range(rank),2))
        index = {(1 << i) | (1 << j):p for p,(i,j) in enumerate(pairs)}
        rows = [0]*rank
        limbs = (len(pairs)+63)//64
        meter.visit('build_translation_section', len(pairs)*6+len(law.triples)*(12+6*limbs))
        for term in law.triples:
            for bit in set_bits(term):
                rows[bit.bit_length()-1] ^= 1 << index[term ^ bit]
        # Use the same leading-bit convention as the translation transversal.
        echelon = {}
        for i,row in enumerate(rows):
            witness = 1 << i
            while row:
                meter.visit('invert_translation_section', 6+3*limbs)
                pivot = row.bit_length()-1
                if pivot not in echelon:
                    echelon[pivot] = row,witness
                    break
                other,shift = echelon[pivot]
                row ^= other
                witness ^= shift
        if len(echelon)!=rank:
            raise ValueError('the cubic core must be essential')
        pivots = sorted(echelon)
        inverse = []
        for i,p in enumerate(pivots):
            row,witness = echelon[p]
            for j in range(i):
                meter.visit('invert_translation_section', 5+limbs)
                if row & (1 << pivots[j]):
                    witness ^= inverse[j]
            inverse.append(witness)
        return cls(tuple(pairs[p] for p in pivots),tuple(inverse))

    def shift(self, error, meter):
        chunks = ((1 << len(self.pairs))+63)//64
        result = 0
        for (i,j),inverse in zip(self.pairs,self.inverse):
            meter.visit('normalize_core_error', 10+3*chunks)
            a,b = 1 << i,1 << j
            # The homogeneous cubic vanishes at points of weight at most two.
            coefficient = error ^ (error >> a) ^ (error >> b) ^ (error >> (a | b))
            if coefficient & 1:
                result ^= inverse
        return result


def fourier_max(error, weight, masks, meter):
    """An affine-invariant lower bound on the number of distinct error orbits."""
    chunks = (len(masks)+63)//64
    meter.visit('separate_error_orbits', len(masks)*(6+2*chunks))
    return max((abs(weight-2*(error & masks[i]).bit_count()) for i in range(1,len(masks))),default=0)


def walsh(error,rank,meter):
    """Signed Fourier coefficients of the support indicator."""
    n = 1 << rank
    words = (n+63)//64
    meter.visit('compute_error_spectrum', n*(3+words) + rank*(n//2)*7)
    values = [(error >> x) & 1 for x in range(n)]
    for i in range(rank):
        bit = 1 << i
        for start in range(0,n,2*bit):
            for x in range(start,start+bit):
                a,b = values[x],values[x+bit]
                values[x],values[x+bit] = a+b,a-b
    return values


def transporter(source,target,rank,meter):
    """Find an affine pushforward between truth supports, or exhaust all possible dual bases."""
    n = 1 << rank
    with indexed.workspace(meter):
        meter.reserve((rank+12)*n*4+10*rank+20)
        left,right = walsh(source,rank,meter),walsh(target,rank,meter)
        if left[0]!=right[0]:
            return None
        meter.visit('partition_dual_vectors', 12*n)
        frequencies = Counter(abs(right[v]) for v in range(1,n))
        buckets = {}
        for v in range(1,n):
            buckets.setdefault(abs(left[v]),[]).append(v)
        if any(len(buckets.get(k,()))!=v for k,v in frequencies.items()):
            return None
        # Rare magnitudes constrain the earliest basis vectors. Complete
        # magnitudes and signs on each successive span certify the transporter.
        span = [0]
        used = {0}
        bands = []
        basis = []
        for _ in range(rank):
            meter.visit('choose_fourier_basis', 10*n+5*len(span))
            v = min((z for z in range(1,n) if z not in used),
                    key=lambda z:(frequencies[abs(right[z])],right[z]==0,z))
            basis.append(v)
            band = [x ^ v for x in span]
            bands.append(band)
            used.update(band)
            span.extend(band)
        def extend(i,images,signs):
            if i==rank:
                return images,signs
            v = basis[i]
            image_set = set(images)
            meter.visit('extend_fourier_basis', 4*len(images)+3)
            for w in buckets[abs(right[v])]:
                meter.visit('match_fourier_basis', 7)
                if w in image_set:
                    continue
                phases = (0,1) if left[w]==0 else (int(left[w]!=right[v]),)
                for phase in phases:
                    for z,b,t in zip(bands[i],images,signs):
                        meter.visit('match_fourier_coefficient', 7)
                        expected = left[b ^ w]
                        if right[z] != (-expected if t ^ phase else expected):
                            break
                    else:
                        meter.visit('extend_fourier_basis', 7*len(images)+3)
                        found = extend(i+1,images+[b ^ w for b in images],
                                       signs+[t ^ phase for t in signs])
                        if found is not None:
                            return found
            return None
        found = extend(0,[0],[0])
        if found is None:
            return None
        images,signs = found
        positions = {x:i for i,x in enumerate(span)}
        dual = [images[positions[1 << j]] for j in range(rank)]
        offset = sum(signs[positions[1 << j]] << j for j in range(rank))
        meter.visit('recover_physical_transporter', 5*n+8*rank*rank)
        # For f(x) = e(M^{-1}(x+t)), its spectrum at b is (-1)^{b.t} W_e(M^t b).
        packed = sum(((column >> j) & 1) << (j*rank+i)
                     for i,column in enumerate(dual) for j in range(rank))
        return packed,offset


def point_images(matrix,rank,meter):
    n = 1 << rank
    meter.visit('tabulate_linear_action', n*(5+(rank*rank+63)//64))
    images = [0]
    for j in range(rank):
        column = (matrix >> (j*rank)) & (n-1)
        images += [x ^ column for x in images]
    return images


def pushforward(error,images,meter):
    chunks = (len(images)+63)//64
    meter.visit('move_error_support', error.bit_count()*(7+4*chunks)+3)
    result = 0
    for bit in set_bits(error):
        result |= 1 << images[bit.bit_length()-1]
    return result


def quadratic_delta(law,images,axes,meter,*,other=None):
    """ANF of G + G after pushforward. Verify the admitted map and induced correction."""
    rank = len(law.forms)
    n = 1 << rank
    chunks = (n+63)//64
    meter.visit('certify_cubic_action', 8*n+len(law.triples)*(12+4*chunks)+rank*(3+4*chunks))
    if len(set(images))!=n:
        raise ValueError('singular cubic action')
    truth = 0
    for term in law.triples:
        a,b,c = (axes[bit.bit_length()-1] for bit in set_bits(term))
        truth ^= a & b & c
    moved = pushforward(truth,images,meter)
    if other is not None:
        meter.visit('check_transported_tensor',len(other.triples)*(12+4*chunks))
        truth = 0
        for term in other.triples:
            a,b,c = (axes[bit.bit_length()-1] for bit in set_bits(term))
            truth ^= a & b & c
    delta = truth ^ moved
    for i,axis in enumerate(axes):
        delta ^= (delta << (1 << i)) & axis
    if any((bit.bit_length()-1).bit_count()>2 for bit in set_bits(delta)):
        raise ValueError('action changes the cubic tensor')
    return delta


@dataclass(frozen=True)
class OrbitCover:
    law: minima.core.CubicCore
    distance: int
    roots: tuple
    actions: tuple
    sizes: tuple

    @property
    def words(self):
        r = len(self.law.forms)
        chunks = ((1 << r)+63)//64
        return self.law.words+9+len(self.roots)*(chunks+3)+len(self.actions)*(1+(r*r+63)//64)

    def seeds(self,root_index,meter):
        """Generate one complete orbit modulo translations, without a stored route index."""
        if not 0<=root_index<len(self.roots):
            raise ValueError('invalid cubic prototype')
        first = self.roots[root_index]
        if self.sizes[root_index]==1:
            meter.visit('return_single_error_seed',3)
            yield first
            return
        rank = len(self.law.forms)
        n = 1 << rank
        chunks = (n+63)//64
        with indexed.workspace(meter):
            meter.reserve((len(self.actions)+3)*n+10*rank*rank+(rank+8)*(chunks+3))
            axes = minima.truth_axes(rank,meter)
            section = TranslationSection.from_law(self.law,meter)
            maps = [point_images(m,rank,meter) for m in self.actions]
            seen = {first}
            todo = deque([first])
            while todo:
                error = todo.popleft()
                yield error
                for images in maps:
                    moved = pushforward(error,images,meter)
                    target = translate(moved,section.shift(moved,meter),axes,meter)
                    meter.visit('regenerate_cubic_orbit', 6+chunks)
                    if target not in seen:
                        meter.reserve(chunks+6)
                        seen.add(target)
                        todo.append(target)
            if len(seen)!=self.sizes[root_index]:
                raise AssertionError('incomplete cubic orbit')


@dataclass(frozen=True)
class SymmetricMinimizers:
    cover: OrbitCover
    # Negative entries name roots. Others pack parent, generator and translation.
    routes: tuple
    spectral_classes: int
    rejected_transporters: int

    @property
    def words(self):
        rank = len(self.cover.law.forms)
        bits = len(self.cover.actions).bit_length()
        return self.cover.words+4+len(self.routes)*max(1,(len(self.routes).bit_length()+bits+rank+63)//64)

    def edge(self,index):
        code = self.routes[index]
        rank = len(self.cover.law.forms)
        bits = len(self.cover.actions).bit_length()
        return code >> (rank+bits), (code >> rank) & ((1 << bits)-1), code & ((1 << rank)-1)

    def error(self,index,meter):
        if not 0<=index<len(self.routes):
            raise ValueError('invalid translation seed index')
        rank = len(self.cover.law.forms)
        n = 1 << rank
        with indexed.workspace(meter):
            meter.reserve(2*n+(rank+8)*((n+63)//64+2))
            steps = []
            while self.routes[index]>=0:
                meter.visit('read_cubic_orbit_path',9)
                meter.reserve(4)
                parent,action,shift = self.edge(index)
                steps.append((action,shift))
                index = parent
            value = self.cover.roots[-1-self.routes[index]]
            if steps:
                axes = minima.truth_axes(rank,meter)
                for action,shift in reversed(steps):
                    images = point_images(self.cover.actions[action],rank,meter)
                    value = translate(pushforward(value,images,meter),shift,axes,meter)
            return value

    def lift(self,seed_index,shift,meter):
        error = self.error(seed_index,meter)
        with indexed.workspace(meter):
            meter.reserve(3+((1 << len(self.cover.law.forms))+63)//64)
            return minima.lift_error(self.cover.law,error,shift,meter)

    def flatten(self,meter):
        """Compose each generator path for one-step access to a named seed."""
        r = len(self.cover.law.forms)
        n = 1 << r
        width = r*r+r
        words = max(1,(width+len(self.cover.roots).bit_length()+63)//64)
        with indexed.workspace(meter):
            meter.reserve(len(self.routes)*(words+4)+(len(self.cover.actions)+2)*n)
            images = [point_images(m,r,meter) for m in self.cover.actions]
            identity = sum(1 << (i*r+i) for i in range(r))
            codes = [None]*len(self.routes)
            for index in range(len(codes)):
                path = []
                pos = index
                while codes[pos] is None and self.routes[pos]>=0:
                    meter.visit('trace_affine_path',8)
                    path.append(pos)
                    pos,_,_ = self.edge(pos)
                if codes[pos] is None:
                    root = -1-self.routes[pos]
                    codes[pos] = (root << width) | (identity << r)
                for child in reversed(path):
                    parent,action,shift = self.edge(child)
                    code = codes[parent]
                    action_images = images[action]
                    meter.visit('compose_affine_path', (r+2)*(7+3*words))
                    matrix = sum(action_images[(code >> ((i+1)*r)) & (n-1)] << (i*r)
                                 for i in range(r))
                    offset = action_images[code & (n-1)] ^ shift
                    codes[child] = ((code >> width) << width) | (matrix << r) | offset
            meter.visit('retain_affine_index',len(codes)*(3+words)+r+3)
            return AffineIndex(self.cover.law,self.cover.roots,tuple(codes))


@dataclass(frozen=True)
class AffineIndex:
    law: minima.core.CubicCore
    roots: tuple
    codes: tuple

    @property
    def words(self):
        r = len(self.law.forms)
        code_words = max(1,(r*r+r+len(self.roots).bit_length()+63)//64)
        return self.law.words+7+len(self.roots)*(2+((1<<r)+63)//64)+len(self.codes)*code_words

    def lift(self,index,shift,meter):
        r = len(self.law.forms)
        n = 1 << r
        if not 0<=index<len(self.codes) or not 0<=shift<n:
            raise ValueError('invalid quadratic seed or translation')
        code = self.codes[index]
        root = code >> (r*r+r)
        matrix = (code >> r) & ((1 << (r*r))-1)
        meter.visit('read_affine_index', 8+3*((r*r+r+63)//64))
        with indexed.workspace(meter):
            meter.reserve(n+8+3*((n+63)//64))
            images = point_images(matrix,r,meter)
            moved = pushforward(self.roots[root],images,meter)
            return minima.lift_error(self.law,moved,shift ^ (code & (n-1)),meter)


def compress(nearest,meter):
    """Classify nearest errors under the full affine symmetry of the cubic top part."""
    law = nearest.law
    seeds = nearest.seeds
    rank = len(law.forms)
    n = 1 << rank
    chunks = (n+63)//64
    with indexed.workspace(meter):
        if len(seeds)==1:
            meter.visit('single_cubic_prototype',4)
            cover = OrbitCover(law,nearest.distance,seeds,(),(1,))
            return SymmetricMinimizers(cover,(-1,),1,0)
        meter.reserve((2*n+2*rank+12)*(chunks+3)+len(seeds)*(chunks+19)+10*rank*rank)
        axes = minima.truth_axes(rank,meter)
        masks = parity_tables(axes,meter)
        weight = seeds[0].bit_count()
        signatures = [fourier_max(e,weight,masks,meter) for e in seeds]
        section = TranslationSection.from_law(law,meter)
        lookup = {value:i for i,value in enumerate(seeds)}
        parent = list(range(len(seeds)))
        def find(i):
            while parent[i]!=i:
                meter.visit('join_cubic_orbits',5)
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        actions = []
        transitions = []
        rejected = []
        while True:
            # One failed transporter separates every member of these two components.
            excluded = {tuple(sorted((find(a),find(b)))) for a,b in rejected}
            leaders = [i for i in range(len(seeds)) if find(i)==i]
            pair = None
            for i,j in combinations(leaders,2):
                meter.visit('choose_orbit_transport',6)
                if signatures[i]==signatures[j] and (i,j) not in excluded:
                    pair = (i,j)
                    break
            if pair is None:
                break
            i,j = pair
            found = transporter(seeds[i],seeds[j],rank,meter)
            if found is None:
                meter.reserve(5)
                rejected.append(pair)
                continue
            matrix,offset = found
            images = point_images(matrix,rank,meter)
            quadratic_delta(law,images,axes,meter)
            if translate(pushforward(seeds[i],images,meter),offset,axes,meter)!=seeds[j]:
                raise AssertionError('incorrect affine transporter')
            meter.reserve(10+4*len(seeds))
            actions.append(matrix)
            edges = []
            for v,seed in enumerate(seeds):
                moved = pushforward(seed,images,meter)
                shift = section.shift(moved,meter)
                target = lookup[translate(moved,shift,axes,meter)]
                meter.visit('join_cubic_orbits',10+chunks)
                edges.append((target,shift))
                a,b = find(v),find(target)
                if a!=b:
                    parent[max(a,b)] = min(a,b)
            transitions.append(edges)
        roots = []
        sizes = []
        routes = [None]*len(seeds)
        bits = len(actions).bit_length()
        for start,value in enumerate(seeds):
            if routes[start] is not None:
                continue
            roots.append(value)
            routes[start] = -len(roots)
            todo = deque([start])
            size = 0
            while todo:
                i = todo.popleft()
                size += 1
                for j,edges in enumerate(transitions):
                    meter.visit('route_cubic_orbit',9)
                    target,shift = edges[i]
                    if routes[target] is None:
                        routes[target] = (((i << bits) | j) << rank) | shift
                        todo.append(target)
            sizes.append(size)
        cover = OrbitCover(law,nearest.distance,tuple(roots),tuple(actions),tuple(sizes))
        return SymmetricMinimizers(cover,tuple(routes),len(set(signatures)),len(rejected))
