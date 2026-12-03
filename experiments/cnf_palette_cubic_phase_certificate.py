"""Check an integer Walsh expansion that certifies strict block separation for any partner."""
from itertools import combinations

from . import cnf_palette_cubic_sums as sums

symmetry = sums.symmetry
core = sums.core


def quadratic_coordinates(law,meter):
    r = len(law.forms)
    axes = sums.minima.truth_axes(r,meter)
    section = symmetry.TranslationSection.from_law(law,meter)
    pairs = [p for p in combinations(range(r),2) if p not in section.pairs]
    cubic = 0
    for term in law.triples:
        a,b,c = (axes[i.bit_length()-1] for i in core.set_bits(term))
        cubic ^= a & b & c
    meter.visit('tabulate_quadratic_coordinates',r*r*(6+r)+12*len(law.triples))
    return axes,section,pairs,cubic


def representative_truth(code,cubic,pairs,axes,meter):
    meter.visit('read_quadratic_coordinates',len(pairs)*7)
    for i,(a,b) in enumerate(pairs):
        if code & (1<<i):
            cubic ^= axes[a] & axes[b]
    return cubic


def quotient_orbits(law,generators,meter):
    """Cover every quadratic part modulo affine terms and translations of the input."""
    axes,section,pairs,cubic = quadratic_coordinates(law,meter)
    r = len(axes)
    n = 1<<r
    width = len(pairs)
    size = 1<<width
    half = width//2
    low_mask = (1<<half)-1
    with sums.workspace(meter):
        meter.reserve(2*size+len(generators)*((1<<half)+(1<<(width-half))+16)+8*n+64)
        actions = []
        for matrix in generators:
            if not 0<=matrix<1<<(r*r):
                raise ValueError('invalid linear generator')
            images = symmetry.point_images(matrix,r,meter)
            symmetry.quadratic_delta(law,images,axes,meter)
            def coordinates(table):
                moved = symmetry.pushforward(table,images,meter)
                moved = symmetry.translate(moved,section.shift(moved,meter),axes,meter)
                meter.visit('read_quotient_image',len(pairs)*(8+3*((n+63)//64)))
                return sum(((moved ^ (moved>>(1<<i)) ^ (moved>>(1<<j))
                             ^ (moved>>((1<<i)|(1<<j)))) & 1)<<p for p,(i,j) in enumerate(pairs))
            # Input translations change the pair coefficients by a linear map in the shift
            # independent of the current quadratic part. Section projection is linear there.
            offset = coordinates(cubic)
            cols = [coordinates(cubic ^ (axes[i]&axes[j])) ^ offset for i,j in pairs]
            def lookup(columns,start):
                result = [start]
                for c in columns:
                    meter.visit('tabulate_quotient_actions',len(result)*5)
                    result += [v^c for v in result]
                return result
            actions.append((lookup(cols[:half],offset),lookup(cols[half:],0)))
        labels = [-1]*size
        counts = {}
        for serial in range(size):
            start = serial ^ (serial>>1)
            meter.visit('inspect_quadratic_quotient',5)
            if labels[start]>=0:
                continue
            labels[start] = start
            todo = [start]
            count = 0
            while todo:
                u = todo.pop()
                count += 1
                for lo,hi in actions:
                    v = lo[u&low_mask] ^ hi[u>>half]
                    meter.visit('cover_quadratic_quotient',10)
                    if labels[v]<0:
                        labels[v] = start
                        todo.append(v)
            counts[start] = count
        return counts,labels


def compile_donor(law,certificate,meter):
    """Verify the integer proof and extract all nearest seeds from its tight classes."""
    r = len(law.forms)
    n = 1<<r
    if certificate['rank']!=r or set(certificate['triples'])!=set(law.triples):
        raise ValueError('wrong certificate tensor')
    # Atom bits encode linear coefficients, then pairs in lexicographic order, then the sign.
    terms = [1<<i for i in range(r)]+[(1<<i)|(1<<j) for i,j in combinations(range(r),2)]
    sign_bit = 1<<len(terms)
    bound = certificate['bias_sum']
    if not 0<bound<=n:
        raise ValueError('invalid claimed bias sum')
    with sums.workspace(meter):
        meter.reserve(n*(8+2*r)+len(terms)*5+3*len(certificate['representatives']))
        counts,labels = quotient_orbits(law,certificate['generators'],meter)
        meter.reserve(len(labels)+len(counts)*8)
        axes,_,pairs,cubic = quadratic_coordinates(law,meter)
        masks = [sum(int((x&t)==t)<<i for i,t in enumerate(terms)) for x in range(n)]
        meter.visit('tabulate_dual_phase_features',n*len(terms)*6)
        checked = {}
        for row in certificate['representatives']:
            code = row['representative']
            if code not in counts or code in checked:
                raise ValueError('unexpected quadratic representative')
            truth = representative_truth(code,cubic,pairs,axes,meter)
            support_walsh = symmetry.walsh(truth,r,meter)
            target = [n-2*support_walsh[0]]+[-2*v for v in support_walsh[1:]]
            denominator = int(row['denominator'])
            atoms = [(a,int(w)) for a,w in row['atoms']]
            total = sum(w for _,w in atoms)
            if denominator<=0 or total>bound*denominator or any(
                    not 0<=a<2*sign_bit or w<=0 for a,w in atoms):
                raise ValueError('invalid signed quadratic mixture')
            # A common constant phase and r independent affine differences survive
            # as a nonconstant affine difference under every nonzero cross map.
            protected = {a%(sign_bit) for a,_ in atoms}
            if not {0,*(1<<j for j in range(r))}<=protected:
                raise ValueError('missing affine strictness witnesses')
            limbs = max(1,(max(total,denominator*n).bit_length()+63)//64)
            with sums.workspace(meter):
                meter.reserve(len(atoms)*(limbs+5)+4*limbs+8)
                meter.visit('verify_integer_walsh_expansion',n*len(atoms)*(9+2*limbs))
                for mask,want in zip(masks,target):
                    value = sum(-w if core.parity(a&mask)^bool(a&sign_bit) else w for a,w in atoms)
                    if value!=want*denominator:
                        raise ValueError('incorrect Walsh expansion')
            checked[code] = dict(classes=counts[code],atoms=len(atoms),denominator_bits=denominator.bit_length(),
                                 mass_hits_bound=total==bound*denominator)
        if set(checked)!=set(counts):
            raise ValueError('incomplete cover of quadratic parts')
        masks = symmetry.parity_tables(axes,meter)
        whole = (1<<n)-1
        seeds = []
        for code,label in enumerate(labels):
            meter.visit('select_tight_quadratic_classes',4)
            if checked[label]['mass_hits_bound']:
                truth = representative_truth(code,cubic,pairs,axes,meter)
                for linear in masks:
                    meter.visit('extract_optimal_affine_parts',8+3*((n+63)//64))
                    error = truth ^ linear
                    correlation = n-2*error.bit_count()
                    if abs(correlation)==bound:
                        meter.reserve(3+((n+63)//64))
                        seeds.append(error if correlation>0 else whole^error)
        if not seeds:
            raise ValueError('the claimed bound is unattained')
        distance = ((n-bound)//2) << (law.arity-1-r)
        nearest = sums.minima.NearestQuadratics(law,distance,tuple(seeds),0)
        return nearest,dict(local_bias_sum=bound,representatives=checked,quadratic_classes=len(labels))
