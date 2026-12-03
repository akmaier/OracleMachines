"""Audit the two-selector recognition rule, its lifts and the five-block frontier."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from itertools import combinations, product
from math import comb
from pathlib import Path
import json

from . import cnf_palette_cubic_pencils as pencils
from . import measure_cnf_palette_cubic_eight as eight

study = eight.prior.study
core = pencils.core
cost = study.cost
meter = study.meter
DIRECTORY = Path(__file__).parent / 'results'


def multiplication_columns(m, power, modulus):
    """Multiply each basis element by X^power modulo a monic degree-m polynomial."""
    columns = []
    for j in range(m):
        v = 1 << (j + power)
        while v.bit_length() > m:
            v ^= modulus << (v.bit_length() - m - 1)
        columns.append(v)
    return columns


def terms_for(m, selectors, modulus):
    terms = []
    for h in range(selectors):
        for j, column in enumerate(multiplication_columns(m, h, modulus)):
            for bit in core.set_bits(column):
                terms.append(bit | (1 << (m + j)) | (1 << (2*m + h)))
    return tuple(terms)


def gram_sum(rows, slope, offset, run):
    """Independent signed sum by orthogonalizing a basis; the input quadratic stays fixed."""
    dimension = len(rows)
    limbs = (dimension + 63) // 64
    form = core.Quadratic(tuple(rows))
    basis = [(1 << i, row) for i, row in enumerate(rows)]
    def linear_value(v):
        return form.edge_parity(v, run) ^ core.parity(slope & v)
    pairs = 0
    radical = []
    while basis:
        a, pa = basis.pop()
        run.visit('find_orthogonal_partner', (len(basis) + 1) * (4 + limbs))
        pivot = next((i for i, (b, _) in enumerate(basis) if core.parity(pa & b)), None)
        if pivot is None:
            radical.append(a)
            continue
        b, pb = basis.pop(pivot)
        offset ^= linear_value(a) & linear_value(b)
        pairs += 1
        for i, (v, pv) in enumerate(basis):
            first, second = core.parity(v & pb), core.parity(v & pa)
            basis[i] = (v ^ (a if first else 0) ^ (b if second else 0),
                        pv ^ (pa if first else 0) ^ (pb if second else 0))
        run.visit('orthogonalize_check_basis', (len(basis) + 1) * (12 + 6*limbs))
    return 0 if any(linear_value(v) for v in radical) else (-1 if offset else 1) << (dimension-pairs)


def check_source(poly, affine, constant, fit, selectors, run):
    """Substitute the selector pivots directly into the source ANF and proposed fit."""
    k = poly.arity - 1
    if (fit.edges.arity != poly.arity or len(selectors) not in (2, 3, 4, 6)
            or any(v <= 0 or v.bit_length() > k for v in selectors)):
        raise ValueError('incompatible physical fit or selector coordinates')
    width = len(selectors)
    d = k - width
    labels = 1 << width
    limbs = (k + 63) // 64
    images = [sum(bool(f & (1 << i)) << j for j, f in enumerate(selectors)) for i in range(k)]
    with pencils.sums.workspace(run):
        # Stream the original terms. A cubic coefficient needs only one bit in
        # a packed row for its two smaller indices, even if it later cancels.
        # Sixty-four slices can require more rows than the old quadratic allowance.
        extra_rows = max(0, labels*d - 2*k*k)
        run.reserve((comb(d, 2) + 2*k*k + extra_rows + 15*k + 48) * (3 + limbs))
        run.visit('read_original_and_lift', (len(poly.terms) + k*k + 10) * (6 + limbs))
        section = {0:0}
        pivots = []
        for i, image in enumerate(images):
            if image not in section:
                pivots.append(i)
                section.update({v ^ image: p ^ (1 << i) for v, p in section.items()})
        if len(pivots) != width:
            raise ValueError('dependent physical selectors')
        free = [j for j in range(k) if j not in pivots]
        directions = [(1 << j) ^ section[images[j]] for j in free]
        directions += [section[1 << j] for j in range(width)]
        factors = [tuple(1 << j for j, u in enumerate(directions) if u & (1 << i)) for i in range(k)]
        def terms():
            yield from poly.terms
            for i, row in enumerate(fit.edges.neighbors):
                for b in core.set_bits(row & ((1 << i) - 1)):
                    yield (1 << i) | b
            yield from core.set_bits(affine ^ fit.slope)
            if constant ^ fit.constant:
                yield 0

        # Expand once with the selector monomial as the index, then specialize.
        cubics = [0] * comb(d, 2)
        rows = [[0] * d for _ in range(labels)]
        slopes = [0] * labels
        offsets = [0] * labels
        mask = (1 << d) - 1
        for term in terms():
            if term.bit_count() > 3:
                raise ValueError('unsupported source degree')
            run.visit('read_physical_monomial', 4 + 3*term.bit_count()*(2+limbs))
            for choice in product(*(factors[b.bit_length()-1] for b in core.set_bits(term))):
                v = 0
                for bit in choice:
                    v |= bit
                run.visit('expand_physical_slice', 14 + (len(choice) + 2)*(3+limbs))
                t, u = v >> d, v & mask
                degree = u.bit_count()
                if degree == 3:
                    a = u & -u
                    remaining = u ^ a
                    b = remaining & -remaining
                    j = b.bit_length() - 1
                    cubics[j*(j-1)//2 + a.bit_length()-1] ^= remaining ^ b
                elif degree == 2:
                    a = u & -u
                    b = u ^ a
                    rows[t][a.bit_length()-1] ^= b
                    rows[t][b.bit_length()-1] ^= a
                elif u:
                    slopes[t] ^= u
                else:
                    offsets[t] ^= 1
        run.visit('read_physical_slice', (len(cubics) + k*k) * (4+limbs))
        if any(cubics):
            raise ValueError('source is not quadratic on the declared slice')
        scores = []
        for t in range(labels):
            polar = list(rows[0])
            linear, offset = slopes[0], offsets[0]
            for j in range(1, labels):
                if t & j == j:
                    polar = pencils.xor_rows(polar, rows[j], run, limbs)
                    linear ^= slopes[j]
                    offset ^= offsets[j]
            scores.append(gram_sum(polar, linear, offset, run))
        return scores


def restore_affine(q, slope, constant):
    return pencils.sums.minima.LiftedQuadratic(q.edges, q.slope ^ slope, q.constant ^ constant)


def case(m, k, mode, seed, *, table=False, native=False):
    terms = eight.FAMILIES[24] if native else terms_for(m, 2, (1 << m) | 3)
    r = 2*m + 2
    poly, affine, groups, noise = study.fixture(k, terms, r, 1, seed, mode)
    constant = seed % 2
    packed = study.physical_truth(k, terms, groups, noise) if table else None
    values = bytearray(((packed >> x) & 1) ^ constant for x in range(1 << k)) if table else None
    def acquire(run):
        if table:
            with closing(core.descriptions(values, k, run)) as options:
                _, _, law, source_slope, source_constant = next(options)
        else:
            law, source_slope, source_constant = core.factor(poly, run), affine, constant
        run.reserve(law.words)
        return law, source_slope, source_constant

    row = dict(essential_bits=r, physical_bits=k, mixing=mode, seed=seed,
               input='truth table' if table else 'polynomial', source_terms=len(poly.terms),
               type_24_representative=native)
    for name in ('two_selectors', 'paired_slices'):
        run = meter((len(values) + 4) if table else (poly.words + 4))
        stage = 'acquire'
        record = {}
        try:
            law, slope, offset = acquire(run)
            mark = record['acquisition_work'] = run.work
            stage = 'recognize_and_fit'
            result = (pencils.recover(law, run, slope=slope, constant=offset) if name == 'two_selectors'
                      else eight.paired.nearest(law, run)[0])
            if result is None:
                raise AssertionError('failed to recover a planted pencil')
            run.reserve(result.words)
            record.update(fit_work=run.work-mark, distance=result.distance, count=result.count,
                          descriptor_words=result.words)
            mark = run.work
            stage = 'lift'
            index = result.count * 3 // 5
            q = (result.lift(index, run) if name == 'two_selectors'
                 else restore_affine(result.lift(0, 0, run), slope, offset))
            run.reserve(q.edges.words + 4)
            run.visit('restore_physical_affine', 8 + (k+63)//64)
            record['lift_work'] = run.work-mark
            stage = 'verify_original'
            mark = run.work
            if table:
                actual = sum(b ^ q.value(x, run) for x, b in enumerate(values))
                if actual != result.distance:
                    raise AssertionError('physical truth table disagrees with proposed fit')
                record['physical_points_checked'] = len(values)
            else:
                # The generic route reaches this check only on small inputs.
                if name == 'two_selectors':
                    scores = check_source(poly, affine, constant, q, result.forms[-2:], run)
                    if sum(scores) != (1 << k) - 2*result.distance:
                        raise AssertionError('physical slice correlations disagree with fit')
                    record['physical_slice_sums'] = scores
                else:
                    actual = sum(poly.value(x, run) ^ core.parity(affine & x) ^ constant ^ q.value(x, run)
                                 for x in range(1 << k))
                    if actual != result.distance:
                        raise AssertionError('generic fit disagrees with source polynomial')
            record.update(check_work=run.work-mark, status='checked')
        except study.previous.LimitReached as exc:
            record.update(status='budget', stage=stage, resource=exc.resource, required=exc.required)
        row[name] = dict(**record, **cost(run))
    return row


def exhaustive_type24():
    """Compare every generated fit to the independent shared-slice optimum orbit cover."""
    law = eight.prior.find.law_for(eight.FAMILIES[24])
    p = pencils.recover(law, meter())
    nearest, _ = eight.paired.nearest(law, meter())
    axes = eight.paired.minima.truth_axes(8, meter())
    target = set()
    for seed in nearest.seeds:
        run = meter()
        target.update(eight.paired.symmetry.translate(seed, v, axes, run) for v in range(256))
    full = (1 << 256) - 1
    physical = study.physical_truth(8, law.triples, [list(law.forms)], [])
    for i in range(p.count):
        q = p.lift(i, meter())
        truth = full if q.constant else 0
        for a in core.set_bits(q.slope):
            truth ^= axes[a.bit_length()-1]
        for j, row in enumerate(q.edges.neighbors):
            for a in core.set_bits(row & ((1 << j)-1)):
                truth ^= axes[j] & axes[a.bit_length()-1]
        target.remove(physical ^ truth)
    if target or p.count != nearest.count:
        raise AssertionError('named fit families disagree')
    return dict(named_fits=p.count, checked_truth_points_per_fit=256,
                translation_seeds=len(nearest.seeds), distance=nearest.distance,
                selectors=list(p.forms[-2:]), data_bits=p.data_bits)


def audit_slices():
    """Exhaust the possible data spaces and independently score every data twist."""
    terms = eight.FAMILIES[24]
    truth = [sum((x&t) == t for t in terms) % 2 for x in range(256)]
    spaces = []
    examined = 0
    missed_line = missed_independent = 0
    for basis in eight.prior.find.data_spaces(8, 6):
        examined += 1
        members = set(eight.paired.slices.linear_images(basis))
        missed_line += members.isdisjoint((1, 2, 3))
        missed_independent += members.isdisjoint((1, 2, 4))
        if all(not (truth[a] ^ truth[b] ^ truth[c] ^ truth[a^b] ^ truth[a^c]
                    ^ truth[b^c] ^ truth[a^b^c] ^ truth[0]) for a, b, c in combinations(basis, 3)):
            spaces.append(basis)
    if len(spaces) != 1:
        raise AssertionError('data space is not unique')
    slices = eight.paired.slices
    polars, _ = slices.cut_data(truth, 8, spaces[0], (), meter())
    chars = eight.audit.characters(6)
    codes = slices.linear_images([chars[a] & chars[b] for a, b in combinations((1<<i for i in range(6)), 2)])
    caps = [max(abs(64 - 2*(table ^ c).bit_count()) for c in chars) for table in codes]
    histogram = Counter(sum(caps[p ^ change] for change in polars) for p in range(len(caps)))
    if histogram[88] != 4 or max(histogram) != 88:
        raise AssertionError('unexpected slice bounds')
    return dict(data_spaces_examined=examined, quadratic_data_spaces=spaces, slice_polar_codes=polars,
                spaces_missing_three_queries=dict(line=missed_line, independent=missed_independent),
                data_twist_score_caps=dict(sorted(histogram.items())), data_twists=len(caps))


def check_independent(poly, affine, constant, fit, supports, run):
    """Check all physical error coefficients crossing blocks, then sum each local truth table."""
    k = poly.arity - 1
    limbs = (k + 63)//64
    size = len(poly.terms) + comb(k, 2) + k
    with pencils.sums.workspace(run):
        run.reserve((size + 2*k + 32) * (limbs + 6))
        run.visit('index_product_error', (size + 4) * (8 + 4*limbs))
        terms = set()
        for term in poly.terms:
            terms.symmetric_difference_update((term,))
        for i, row in enumerate(fit.edges.neighbors):
            terms.symmetric_difference_update((1 << i) | b for b in core.set_bits(row & ((1 << i)-1)))
        terms.symmetric_difference_update(core.set_bits(affine ^ fit.slope))
        groups = [[] for _ in supports]
        covered = 0
        for support in supports:
            if covered & support or support <= 0 or support.bit_length() > k:
                raise ValueError('invalid physical partition')
            covered |= support
        for term in terms:
            run.visit('check_product_error_support', len(supports)*(4 + limbs))
            for support, local in zip(supports, groups):
                if term & support == term:
                    local.append(term)
                    break
            else:
                raise ValueError('source error contains a nonlocal term')
        score = (-1 if constant ^ fit.constant else 1) << (k - covered.bit_count())
        for support, terms in zip(supports, groups):
            points = 1 << support.bit_count()
            with pencils.sums.workspace(run):
                run.reserve(points*(1+limbs)+4)
                run.visit('evaluate_local_source_error', points*(6 + len(terms)*(3+2*limbs)))
                table = eight.paired.slices.linear_images(core.set_bits(support))
                score *= sum((-1)**sum((x&t) == t for t in terms) for x in table)
        return score


def five_copies(mode, seed, donor):
    terms = tuple(t << (8*j) for j in range(5) for t in eight.FAMILIES[24])
    poly, affine, _, _ = study.fixture(40, terms, 40, 1, seed, mode)
    run = meter(poly.words + 4)
    fitted = pencils.recover_independent(poly, run, slope=affine)
    if fitted is None:
        result = dict(status='declined', route=cost(run))
    else:
        run.reserve(fitted.words)
        route = run.work
        q = fitted.lift(fitted.count * 3 // 5, run)
        run.reserve(q.edges.words + 4)
        solved = run.work
        score = check_independent(poly, affine, 0, q, [v for v, _ in fitted.blocks], run)
        if (score, fitted.correlation, fitted.count) != (88**5, 88**5, 16384**5):
            raise AssertionError('five-block lift failed the physical polynomial')
        result = dict(status='checked', combined=cost(run), recognize_work=route,
                      lift_work=solved-route, verify_work=run.work-solved,
                      descriptor_words=fitted.words, correlation=score, count=fitted.count,
                      distance=((1 << 40)-score)//2)
    baseline = eight.prior.mixed_product([24]*5, 40, mode, seed, {24:donor}, families=eight.FAMILIES)
    return dict(seed=seed, mixing=mode, physical_bits=40, source_terms=len(poly.terms),
                component_pencils=result, catalog_centroid=baseline)


def measure():
    previous = json.loads((DIRECTORY / 'cnf-palette-cubic-eight/build.json').read_text())
    accepted = []
    for kind, terms in eight.FAMILIES.items():
        fit = pencils.recover(eight.prior.find.law_for(terms), meter())
        if fit is not None:
            accepted.append(kind)
    if accepted != [24]:
        raise AssertionError('unexpected eight-bit selector partition')
    frontier = previous['five_blocks']
    unresolved = [v for v in frontier['unresolved'] if 24 not in v]
    if len(unresolved) != 15:
        raise AssertionError('unexpected five-block frontier')
    family = []
    # With m=2s each field example has minimum selector codimension exactly s.
    for s in range(1, 7):
        m = 2*s
        modulus = next(p for p in eight.census.irreducibles(m) if p.bit_length() == m+1)
        columns = [multiplication_columns(m, j, modulus) for j in range(s)]
        ranks = Counter()
        run = meter()
        run.reserve((s+4)*m*4 + 32)
        for t in range(1, 1 << s):
            matrix = [pencils.sums.combine(c, t, run, 1) for c in zip(*columns)]
            ranks[pencils.rank(matrix, run, 1)] += 1
        if ranks != {m:(1 << s)-1}:
            raise AssertionError('singular multiplication map')
        family.append(dict(selectors=s, physical_bits=2*m+s, modulus=modulus,
                           full_rank_differences=ranks[m], rank_check=cost(run),
                           zero_fit_correlation=(1 << (2*m))+(((1 << s)-1) << m)))
    succinct = []
    # The cyclotomic moduli are checked for irreducibility by the solver.
    # Neither a field table nor the list of selector labels is an input.
    for s in (1, 3, 9, 27, 81):
        m = 2*s
        k = 2*m + s
        modulus = (1 << m) | (1 << s) | 1
        terms = terms_for(m, s, modulus)
        poly = core.anf.Polynomial(k + 1, terms + (3,))
        run = meter(poly.words + 8)
        out = pencils.certify_field(poly, s, modulus, run, slope=1, constant=1)
        if out is None:
            raise AssertionError('named field certificate rejected its source')
        score, fit = out
        if (fit.edges.neighbors != (2, 1) + (0,) * (k-1) or fit.slope != 1 or fit.constant != 1
                or score != (1 << (2*m)) + (((1 << s)-1) << m)):
            raise AssertionError('unexpected named field optimum')
        succinct.append(dict(selectors=s, named_bits=k, cubic_terms=len(terms), modulus=modulus,
                             implicit_labels=1 << s, correlation=score, checked=cost(run)))
    catalog_run = meter()
    donor, _ = eight.paired.nearest(eight.prior.find.law_for(eight.FAMILIES[24]), catalog_run)
    return dict(eight_bit_accepted=accepted, exact=exhaustive_type24(), slice_audit=audit_slices(),
                five_copy_inputs=[five_copies('permutation', 94921, donor),
                                  five_copies('linear', 94922, donor)],
                catalog_donor_fit=cost(catalog_run),
                five_blocks=dict(certified=frontier['multisets']-len(unresolved),
                                 newly_certified=len(frontier['unresolved'])-len(unresolved),
                                 unresolved=unresolved),
                supplied_field_family=family, named_field_certificate=succinct,
                hidden=[case(3, 8, 'linear', 94901, table=True, native=True),
                        case(3, 11, 'linear', 94902, table=True, native=True),
                        case(5, 12, 'linear', 94903), case(8, 18, 'linear', 94904),
                        case(12, 26, 'linear', 94905), case(16, 34, 'linear', 94906),
                        case(16, 34, 'permutation', 94907),
                        case(24, 50, 'linear', 94908), case(32, 66, 'linear', 94909),
                        case(32, 66, 'permutation', 94910),
                        case(40, 82, 'linear', 94911)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(measure(), indent=2, sort_keys=True) + '\n')
