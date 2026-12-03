"""Measure eight-slice alignment, exact fit counts and growing donor families."""
from argparse import ArgumentParser
from contextlib import closing
from pathlib import Path
import json

from . import cnf_palette_cubic_three_selectors as three
from . import measure_cnf_palette_cubic_pencils as prior

pencils = prior.pencils
core = prior.core
meter = prior.meter
LimitReached = prior.study.previous.LimitReached
DIRECTORY = prior.DIRECTORY / 'cnf-palette-three-selectors'


# For each base width, the listed B columns realize ranks 2 through width
# of AB+BA. All seven nonzero binary combinations of I,A,B are checked below.
MODULI = {4:19, 5:37, 6:67, 7:131}
B_COLUMNS = {
    4:((4,8,3,1), (12,5,2,1), (8,12,9,7)),
    5:((4,18,16,5,10), (7,29,16,6,31), (27,5,6,25,9), (4,18,19,21,9)),
    6:((4,3,16,43,8,13), (4,8,28,44,5,10), (47,35,26,32,9,45),
       (24,52,40,57,12,30), (26,23,34,60,44,42)),
    7:((124,112,104,88,56,3,126), (16,8,28,32,88,15,18), (121,125,16,85,72,3,6),
       (84,77,14,40,12,1,7), (36,119,55,127,24,35,38), (102,74,86,11,61,45,100)),
}


def spectrum_terms(m, target, *, balanced=False):
    """Compose fixed four- to seven-pair blocks on the same three selector bits."""
    if m < 4 or not 0 <= target <= m or (balanced and target):
        raise ValueError('invalid base dimensions or rank')
    sizes = [4]*(m//4-1) + [4+m%4]
    terms = []
    offset = 0
    for b in sizes:
        level = min(b,target)
        target -= level
        modulus = MODULI[b]
        matrices = [tuple(1 << i for i in range(b)), prior.multiplication_columns(b,1,modulus),
                    prior.multiplication_columns(b,2,modulus) if level < 2 else B_COLUMNS[b][level-2]]
        for h, matrix in enumerate(matrices):
            for j, column in enumerate(matrix):
                for bit in core.set_bits(column):
                    terms.append((bit << offset) | (1 << (m+offset+j)) | (1 << (2*m+h)))
        if level == 1:
            terms.extend(((3 << offset) | (4 << (2*m)), (2 << offset) | (6 << (2*m))))
        if balanced and offset == 0:
            terms.append((1 << offset) | (3 << (2*m)))
        offset += b
    return tuple(terms)


def named_polynomial(k, terms):
    return core.anf.Polynomial(k + 1, tuple(sorted(terms)))


def scan(slices, run, counter):
    """Use the same rank certificate and fit checks, trying mixed slopes in numeric order."""
    d = slices.data_bits
    for index in range(1 << (3*d)):
        counter[0] += 1
        masks = tuple((index >> (d*j)) & ((1 << d)-1) for j in range(3))
        run.visit('advance_three_slope_scan', 7+5*((3*d+63)//64))
        q = slices.try_lift(0, masks, run)
        if q is not None:
            return q
    raise AssertionError('no alignment found on certified input')


def case(m, terms, k, mode, seed, *, table=False, compare=True):
    r = 2*m+3
    if mode == 'named':
        if k != r:
            raise ValueError('named fixture needs the full set of axes')
        poly, affine = named_polynomial(k, terms), 0
        groups, noise = [[1 << i for i in range(k)]], []
    else:
        poly, affine, groups, noise = prior.study.fixture(k, terms, r, 1, seed, mode)
    constant = seed % 2
    if table:
        truth = prior.study.physical_truth(k, terms, groups, noise)
        values = bytearray(((truth >> x) & 1) ^ constant for x in range(1 << k))
    row = dict(physical_bits=k, essential_bits=r, mixing=mode, seed=seed,
               source='truth table' if table else 'polynomial', source_terms=len(poly.terms))
    for route in (('four_probes', 'enumerate', 'all_fits') if compare else ('four_probes', 'all_fits')):
        run = meter(len(values)+4 if table else poly.words+4)
        counts = [0]
        record = {}
        stage = 'acquire'
        try:
            if table:
                with closing(core.descriptions(values, k, run)) as options:
                    _, _, law, source_slope, source_offset = next(options)
            else:
                law = core.factor(poly, run)
                source_slope, source_offset = affine, constant
            run.reserve(law.words)
            record['acquisition_work'] = mark = run.work
            stage = 'recover_coordinates'
            slices = pencils.recover_slices(law, 3, run, slope=source_slope, constant=source_offset)
            if slices is None:
                raise AssertionError('declined a promised three-selector instance')
            run.reserve(slices.words)
            record['recognition_work'] = run.work-mark
            record['distance'] = slices.distance
            mark = run.work
            stage = 'align'
            if route == 'four_probes':
                q, counts[0] = three.first_optimum(slices, run)
            elif route == 'enumerate':
                q = scan(slices, run, counts)
            else:
                family = three.compile_family(slices, run)
                run.reserve(family.words - slices.words)
                record.update(compile_work=run.work-mark, count=family.count, descriptor_words=family.words,
                              parity_rank=2*len(family.aligned.pairs),
                              linear_on_radical=bool(family.aligned.linear))
                mark = run.work
                q = family.lift(family.count * 3 // 5, run)
            record['lift_and_alignment_work'] = run.work-mark
            run.reserve(q.edges.words + 5)
            mark = run.work
            stage = 'check_source'
            if table:
                distance = sum(bit ^ q.value(x, run) for x, bit in enumerate(values))
                if distance != slices.distance:
                    raise AssertionError('incorrect full-table distance')
                record['physical_points_checked'] = 1 << k
            else:
                scores = prior.check_source(poly, affine, constant, q, slices.forms[-3:], run)
                if sum(scores) != slices.correlation:
                    raise AssertionError('wrong signed sum on original polynomial')
                record['physical_scores'] = scores
            record.update(check_work=run.work-mark, status='checked')
        except LimitReached as exc:
            record.update(status='budget', stage=stage, resource=exc.resource, required=exc.required)
        if route != 'all_fits':
            record['candidates_attempted'] = counts[0]
        row[route] = dict(**record, **prior.cost(run))
    return row


def native_slices(m, terms):
    """Read the three named labels directly from the monomials for a finite proof check."""
    d = 2*m
    polars, slopes, offsets = [], [], []
    for t in range(8):
        rows = [0]*d
        slope = offset = 0
        for term in terms:
            label, data = divmod(term,1 << d)
            if label & t != label:
                continue
            if data.bit_count() == 2:
                a = data & -data
                b = data ^ a
                rows[a.bit_length()-1] ^= b
                rows[b.bit_length()-1] ^= a
            elif data.bit_count() == 1:
                slope ^= data
            elif data == 0:
                offset ^= 1
            else:
                raise ValueError('nonquadratic named slice')
        polars.append(tuple(rows))
        slopes.append(slope)
        offsets.append(offset)
    zero = three.sums.minima.LiftedQuadratic(core.Quadratic((0,)*(d+4)),0,0)
    return pencils.SelectorSlices(zero,tuple(1 << i for i in range(d+3)),tuple(polars),
                                 tuple(slopes),tuple(offsets))


def check_base_equation(m, terms, equation):
    """Independently interpolate the sign parity from exact physical Walsh spectra."""
    d = 2*m
    n = 1 << d
    axes = [1 << i for i in range(d+3)]
    truth = prior.study.physical_truth(d+3,terms,[axes],[])
    mask = (1 << n)-1
    if truth & mask:
        raise AssertionError('the base must have a zero flat slice')
    spectra = []
    for t in range(1,8):
        indicator = prior.eight.paired.symmetry.walsh((truth >> (n*t)) & mask,d,meter())
        scores = [(n if i == 0 else 0)-2*v for i,v in enumerate(indicator)]
        if any(abs(v) != 1 << m for v in scores):
            raise AssertionError('base has a non-bent slice')
        spectra.append([v < 0 for v in scores])
    checks = meter()
    for i in range(-1,3*d):
        for j in range(-1,i if i >= 0 else 0):
            point = (1 << i if i >= 0 else 0) | (1 << j if j >= 0 else 0)
            a,b,c = ((point >> (d*z)) & (n-1) for z in range(3))
            weights = (a,b,a^b,c,a^c,b^c,a^b^c)
            parity = sum(v[w] for v,w in zip(spectra,weights)) % 2
            if equation.value(point,checks) != parity:
                raise AssertionError('base parity coefficient disagrees with direct Walsh transforms')


def certify_blocks():
    result = []
    for m in MODULI:
        for level in (*range(m+1), 'balanced'):
            balanced = level == 'balanced'
            e = 0 if balanced else level
            terms = spectrum_terms(m,e,balanced=balanced)
            slices = native_slices(m,terms)
            run = meter(slices.words)
            ranks = [pencils.rank(rows,run,1) for rows in slices.polars[1:]]
            eq = three.alignment_equation(slices,run)
            check_base_equation(m,terms,eq)
            bias = prior.gram_sum(eq.edges.neighbors,eq.slope,eq.constant,run)
            polar_rank = pencils.rank(eq.edges.neighbors,run,1)
            if (ranks != [2*m]*7 or polar_rank != 2*(m+e)
                    or bias != (0 if balanced else 1 << (5*m-e))):
                raise AssertionError('invalid slice spectra on a native block')
            result.append(dict(pairs=m, level=level, terms=terms, difference_ranks=ranks,
                               alignment_rank=polar_rank, alignment_bias=bias))
    return result


def type_census():
    result = []
    for m in (5, 6, 7, 8, 9, 10, 11, 12, 16, 24):
        k = 2*m+3
        counts = set()
        ranks = []
        largest_cost = 0
        for e in range(m+1):
            terms = spectrum_terms(m,e)
            pair = []
            for phase in (0, 1):
                source = named_polynomial(k, terms+((7 << (2*m),) if phase else ()))
                run = meter(source.words)
                family = three.recover(source, run)
                rank = 2*len(family.aligned.pairs)
                expected_rank = 2*(m+e)
                expected_count = 4*((1 << (6*m)) + ((-1 if phase else 1) << (6*m-expected_rank//2)))
                if rank != expected_rank or family.count != expected_count or family.aligned.linear:
                    raise AssertionError('alignment type disagrees with commutator prediction')
                counts.add(family.count)
                largest_cost = max(largest_cost, run.work)
                pair.append(family.count)
            ranks.append(dict(commutator=e, alignment_rank=rank, positive=pair[0], negative=pair[1]))
        # In a commuting block a two-selector linear-data perturbation acts
        # nontrivially on the alignment radical.
        source = named_polynomial(k, spectrum_terms(m,0,balanced=True))
        run = meter(source.words)
        balanced = three.recover(source, run)
        counts.add(balanced.count)
        if len(counts) != k or balanced.count != 4 << (6*m) or not balanced.aligned.linear:
            raise AssertionError('incomplete fixed-dimension count spectrum')
        result.append(dict(essential_bits=k, distinguished_types=len(counts), balanced=balanced.count,
                           maximum_compile_work=max(largest_cost,run.work), ranks=ranks))
    return result


def tree_counts(copies, balanced):
    """Join verified native blocks sharing the same three labels."""
    leaves = [0,2,3,4]*(copies//4)
    run = meter(len(leaves)+8)
    def visit(lo, hi):
        run.visit('read_pencil_tree', 6)
        with pencils.sums.workspace(run):
            run.reserve(8)
            if hi-lo == 1:
                return 4, leaves[lo], 0
            split = (lo+hi)//2 if balanced else hi-1
            m, e, left_depth = visit(lo, split)
            n, f, right_depth = visit(split, hi)
            run.visit('join_commutator_summaries', 8+(m+n).bit_length())
            return m+n, e+f, 1+max(left_depth,right_depth)
    m, e, depth = visit(0,copies)
    run.visit('finish_count_from_rank', 12+8*((6*m+63)//64))
    run.reserve(8+4*((6*m+63)//64))
    count = 4*((1 << (6*m)) + (1 << (5*m-e)))
    return dict(copies=copies, essential_bits=2*m+3, depth=depth, joins=copies-1,
                selector_labels=8, commutator=e, optimal_count_bits=count.bit_length(), **prior.cost(run))


def small_alignment_audit():
    """Exhaust mixed slopes with a flat slice on six data bits; check all signs directly."""
    m, d = 3, 6
    terms = prior.terms_for(m, 3, 11)
    rows = []
    for tag, extra in (('bilinear', ()), ('selector cubic', (7 << d,)),
                       ('selector pair times data', ((3 << d) | 1,))):
        source = terms + extra
        polars, slopes, constants, spectra = [], [], [], []
        for t in range(8):
            truth = [sum((((t << d) | x) & monomial) == monomial for monomial in source) % 2
                     for x in range(1 << d)]
            signs = [sum((-1)**(v ^ core.parity(b & x)) for x, v in enumerate(truth)) < 0
                     for b in range(1 << d)]
            spectra.append(signs)
            constants.append(truth[0])
            linear = sum((truth[1 << j] ^ truth[0]) << j for j in range(d))
            slopes.append(linear)
            polar = [0]*d
            for i in range(d):
                for j in range(i):
                    pair = (1 << i) | (1 << j)
                    if truth[pair] ^ truth[0] ^ core.parity(pair & linear):
                        polar[i] |= 1 << j
                        polar[j] |= 1 << i
            polars.append(tuple(polar))
        count = 0
        # The zero slice is identically zero for these three fixtures.
        for a in range(1 << d):
            for b in range(1 << d):
                base = spectra[1][a] ^ spectra[2][b] ^ spectra[3][a ^ b]
                for c in range(1 << d):
                    parity = base ^ spectra[4][c] ^ spectra[5][a ^ c] ^ spectra[6][b ^ c] ^ spectra[7][a ^ b ^ c]
                    count += not parity
        background = pencils.sums.minima.LiftedQuadratic(core.Quadratic((0,)*(d+4)), 0, 0)
        slices = pencils.SelectorSlices(background,tuple(1 << i for i in range(d+3)),
                                       tuple(polars),tuple(slopes),tuple(constants))
        run = meter()
        family = three.compile_family(slices, run)
        if count != family.aligned.count:
            raise AssertionError('exhaustive signed spectra disagree with the alignment equation')
        rows.append(dict(family=tag, mixed_slopes=1 << (3*d), aligned_at_zero=count,
                         exact_equation_cost=prior.cost(run)))
    return rows


def independent_input(mode):
    # A two-selector type and a three-selector pencil, with the division withheld.
    terms = prior.eight.FAMILIES[24] + tuple(t << 8 for t in prior.terms_for(6,3,67))
    poly, affine, _, _ = prior.study.fixture(23,terms,23,1,95408,mode)
    run = meter(poly.words+4)
    family = pencils.recover_independent(poly,run,slope=affine)
    if family is None:
        return dict(mixing=mode,status='declined',route=prior.cost(run))
    run.reserve(family.words)
    compiled = run.work
    fit = family.lift(family.count//3,run)
    run.reserve(fit.edges.words+5)
    score = prior.check_independent(poly,affine,0,fit,[s for s,_ in family.blocks],run)
    if score != family.correlation or score != 88*4544 or family.count != 16384*279172874240:
        raise AssertionError('incorrect joint physical fit')
    return dict(mixing=mode,status='checked',correlation=score,count=family.count,compile_work=compiled,
                descriptor_words=family.words,combined=prior.cost(run))


def controls():
    m = 6
    terms = prior.terms_for(m, 3, 67)
    rows = []
    for name, bad in [('singular difference', prior.terms_for(m, 3, 65)), ('data triple', terms+(7,))]:
        for seed in (95162, 95163):
            source, slope, _, _ = prior.study.fixture(15, bad, 15, 1, seed, 'linear')
            run = meter(source.words)
            law = core.factor(source, run)
            run.reserve(law.words)
            if pencils.recover_slices(law, 3, run, slope=slope) is not None:
                raise AssertionError('control unexpectedly has a full-rank three-selector pencil')
            rows.append(dict(control=name, core_bits=len(law.forms), seed=seed, status='declined',
                             **prior.cost(run)))
    return rows


def measure():
    cases = []
    for m, modulus in ((5, 37), (6, 67), (8, 283), (12, 4105)):
        k = 2*m+3
        terms = prior.terms_for(m, 3, modulus)
        for tag, extra, mode, seed, table in (
                ('field', (), 'linear', 95101, m==6),
                ('field', (), 'linear', 95102, False),
                ('selector cubic', (7 << (2*m),), 'named', 95103, False),
                ('selector cubic', (7 << (2*m),), 'linear', 95104, False),
                ('selector pair times data', ((3 << (2*m)) | 1,), 'permutation', 95105, False)):
            cases.append(dict(family=tag, **case(m, terms+extra, k, mode, seed, table=table)))
    terms = prior.terms_for(6, 3, 67)
    cases.append(dict(family='unused directions', **case(6, terms, 18, 'linear', 95106)))
    for copies in (2, 4, 6, 8, 10):
        m = 4*copies
        terms = spectrum_terms(m,4*(copies//2))
        cases.append(dict(family='mixed four-bit blocks', **case(m, terms, 2*m+3, 'linear', 95110+copies,
                                                                 compare=False)))
    return dict(controls=controls(), bases=certify_blocks(), fixed_dimension_types=type_census(), cases=cases,
                small_alignment_audit=small_alignment_audit(),
                independent_inputs=[independent_input(mode) for mode in ('permutation','linear')],
                supplied_trees=[tree_counts(n,balanced) for n in (8,64,256) for balanced in (True,False)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(measure(), indent=2, sort_keys=True)+'\n')
