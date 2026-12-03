"""Find all best quadratic backgrounds by sharing an affine spectrum between two slices."""
from itertools import combinations

from . import cnf_palette_cubic_slice_cover as slices

core = slices.core
symmetry = slices.phase.symmetry
minima = slices.minima


def pair_coefficients(values, pairs):
    return sum((values[0]^values[a]^values[b]^values[a|b]) << i for i,(a,b) in enumerate(pairs))


def choose_slices(truth, rank, pairs, meter):
    """Prefer a hyperplane whose cubic restriction has full essential rank."""
    n = len(truth)
    best = None
    for normal in sorted(range(1,n),key=lambda v:(v.bit_count(),v)):
        bit = normal & -normal
        basis = [v ^ (bit if v & normal else 0) for v in (1<<i for i in range(rank)) if v!=bit]
        points = slices.linear_images(basis)
        low = [truth[x] for x in points]
        high = [truth[x^bit] for x in points]
        pivots = {}
        for i in range(rank-1):
            values = [v ^ low[x^(1<<i)] for x,v in enumerate(low)]
            core.insert_row(pivots,pair_coefficients(values,pairs),meter,(len(pairs)+63)//64)
        meter.visit('inspect_cubic_hyperplane',n*(8+3*rank)+len(pairs)*rank*8)
        if best is None or len(pivots)>len(best[-1]):
            best = (normal,points,bit,low,high,pivots)
        if len(pivots)==rank-1:
            break
    return best


def nearest(law, meter):
    rank = len(law.forms)
    if rank<3:
        return minima.nearest(law,meter),dict(method='direct')
    n = 1 << rank
    half = n//2
    limbs = (half+63)//64
    with slices.workspace(meter):
        meter.reserve(n*(25+rank)+rank**3+128)
        truth = [sum((x&t)==t for t in law.triples)%2 for x in range(n)]
        meter.visit('read_cubic_table',n*(6+4*len(law.triples)))
        axes = [1<<i for i in range(rank-1)]
        pairs = list(combinations(axes,2))
        normal,points,bit,low,high,pivots = choose_slices(truth,rank,pairs,meter)
        difference = pair_coefficients([a^b for a,b in zip(low,high)],pairs)
        for pivot in sorted(pivots,reverse=True):
            if difference & (1<<pivot):
                difference ^= pivots[pivot]
        free = [i for i in range(len(pairs)) if i not in pivots]
        shift = sum(((difference>>k)&1)<<i for i,k in enumerate(free))
        size = 1<<len(free)
        meter.reserve(size*(3+limbs)+half*(limbs+5))
        def table(values):
            return sum(value<<x for x,value in enumerate(values))
        low_bits,high_bits = table(low),table(high)
        half_axes = minima.truth_axes(rank-1,meter)
        chars = symmetry.parity_tables(half_axes,meter)
        changes = [table(int((x & a)!=0 and (x & b)!=0) for x in range(half))
                   for a,b in (pairs[i] for i in free)]
        twists = slices.linear_images(changes)
        meter.visit('tabulate_slice_transversal',size*(3+limbs)+half*len(free)*8)
        # Each peak uses one packed XOR, popcount, signed score and maximum per slope.
        meter.visit('maximize_slice_characters',size*(5+half*(6+2*limbs)))
        peaks = [max(abs(half-2*(low_bits^q^a).bit_count()) for a in chars) for q in twists]
        meter.visit('combine_shared_slice_peaks',size*8)
        best = max(v+peaks[i^shift] for i,v in enumerate(peaks))
        section = symmetry.TranslationSection.from_law(law,meter)
        full_axes = minima.truth_axes(rank,meter)
        mask = (1<<half)-1
        seeds = set()
        checked = 0

        def attaining_errors(base, peak):
            meter.visit('recover_optimal_slice_slopes',half*(8+2*limbs))
            errors = []
            for character in chars:
                error = base ^ character
                score = half-2*error.bit_count()
                if abs(score)==peak:
                    errors.append(error if score>0 else error^mask)
            return errors

        for i,v in enumerate(peaks):
            j = i^shift
            if j<i or v+peaks[j]!=best:
                continue
            checked += 1
            halves = []
            for values,peak,offset in ((low_bits,v,0),(high_bits,peaks[j],bit)):
                errors = attaining_errors(values^twists[i],peak)
                meter.visit('restore_slice_coordinates',len(errors)*half*(6+2*limbs))
                halves.append([sum(((error>>k)&1) << (x^offset) for k,x in enumerate(points))
                               for error in errors])
            for a in halves[0]:
                for b in halves[1]:
                    err = a|b
                    key = symmetry.translate(err,section.shift(err,meter),full_axes,meter)
                    if key not in seeds:
                        meter.reserve(2*limbs+5)
                        seeds.add(key)
        meter.reserve(len(seeds)+4)
        meter.visit('order_slice_seeds',len(seeds)*(4+len(seeds).bit_length()*2*limbs))
        distance = ((n-best)//2) << (law.arity-1-rank)
        return minima.NearestQuadratics(law,distance,tuple(sorted(seeds)),0),dict(
            normal=normal,slice_rank=len(pivots),shared_spectra=size,shift=shift,
            attaining_pairs=checked,correlation=best)
