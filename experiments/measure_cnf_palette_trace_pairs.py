"""Reproduce the two-product census and compare exact recognition on shared field inputs."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import chain, combinations, permutations
import json
from multiprocessing import get_context
from pathlib import Path
from math import prod
from random import Random
import resource
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

from . import cnf_palette_binary_trace as binary
from . import cnf_palette_trace_pairs as pairs
from . import cnf_palette_subfield_witness as witness
from . import measure_cnf_palette_trace_factors as single
from . import measure_cnf_palette_wide_witness as wide
from .measure_cnf_palette_binary_trace import coefficient_hash
from .measure_cnf_palette_cubic_profiles import CountProducts, recoding


class MeasuredChart(binary.BinaryTraceChart):
    """Count the coefficient multiplications performed by the ordinary expansion path."""
    coefficient_products = 0

    def _factor_terms(self, axes, duals, tables, work, merge_pairs):
        before = work['coefficient_products']
        yield from super()._factor_terms(axes, duals, tables, work, merge_pairs)
        self.coefficient_products += work['coefficient_products'] - before


def wide_chart(archive):
    generator = int(archive['normal_generator'], 16)
    _, mul, basis = single.verify.normal_chart(785, 785, generator=generator)
    return MeasuredChart(785, basis[0], CountProducts(mul))


def affine_trace(chart, rows, b):
    # Indicator of the specified syndrome, via distributivity in the Boolean ring.
    terms = []
    constant = 0
    for degree in range(len(rows) + 1):
        for subset in combinations(range(len(rows)), degree):
            if any((b >> i) & 1 for i in range(len(rows)) if i not in subset):
                continue
            if subset:
                terms.extend(chart.product_trace([rows[i] for i in subset]).items())
            else:
                constant ^= 1
    return binary.combine(terms), constant


def syndrome(rows, x):
    return sum(((m & x).bit_count() % 2) << j for j, m in enumerate(rows))


def bit_at(recipe, x):
    return sum(syndrome(rows, x) == b for rows, b in recipe) % 2


def ambient_tables(chart, trace, constant):
    """Independent exact baseline. Evaluate every original label, then use Walsh support."""
    s = chart.s
    physical = [(key, witness.linear_image(v, chart.to_physical)) for key, v in trace.items()]
    bits = []
    for x in range(1 << s):
        powers = [x]
        for j in range(1, s):
            powers.append(chart.mul(powers[-1], powers[-1]))
        value = 0
        for key, v in physical:
            for i in key:
                v = chart.mul(v, powers[i])
            value ^= v
        bits.append(constant ^ (binary.minor.coordinates(value, chart.pivots).bit_count() % 2))
    walsh = [1 - 2 * b for b in bits]
    step = 1
    while step < len(walsh):
        for start in range(0, len(walsh), 2 * step):
            for j in range(start, start + step):
                a, b = walsh[j], walsh[j + step]
                walsh[j], walsh[j + step] = a + b, a - b
        step *= 2
    basis = binary.minor.binary_basis(i for i, w in enumerate(walsh) if w)
    masks = tuple(v for v, _ in basis.values())
    if len(masks) > 6:
        return None, bits
    table = 0
    for x, bit in enumerate(bits):
        table |= bit << syndrome(masks, x)
    flats = pairs._affine_flats(len(masks))
    admitted = table == 0 or table in flats or any(table ^ v in flats for v in flats)
    return admitted, bits


def census():
    simple = pairs.simple_tops(6)
    multiplicities = bytearray(1 << 20)
    for a, b in combinations(simple, 2):
        multiplicities[a ^ b] += 1
    frequencies = Counter(multiplicities)
    def gaussian(s, d):
        return prod((1 << s) - (1 << i) for i in range(d)) // prod((1 << d) - (1 << i) for i in range(d))
    def contraction_ranks(triples):
        counts = Counter()
        for direction in range(1, 64):
            rows = [0] * 6
            for triple in triples:
                for i, j, k in permutations(triple):
                    if direction & (1 << i):
                        rows[j] ^= 1 << k
            counts[len(binary.minor.binary_basis(rows))] += 1
        return dict(counts)
    profiles = dict(disjoint=contraction_ranks([(0, 1, 2), (3, 4, 5)]),
                    excluded=contraction_ranks([(0, 1, 3), (0, 2, 4), (1, 2, 5)]))
    width = 785
    distinct = 1 + gaussian(width, 3) + 868 * gaussian(width, 5) + 357120 * gaussian(width, 6)
    return dict(binary_cubic_tops=len(multiplicities), single=len(simple),
                wide_top_index_bits=(distinct - 1).bit_length(), contraction_ranks=profiles,
                zero_or_one_or_two=1 + sum(bool(n) for n in multiplicities),
                unordered_distinct_pairs_by_multiplicity=dict(sorted(frequencies.items())),
                affine_flats=len(pairs._affine_flats(6)))


def checked_queries(fit, recipe, rng):
    # Intersections of the two planted affine flats give an independent inclusion-exclusion count.
    s = fit.width
    queries = [(0, 0), ((1 << s) - 1, 0)]
    for _ in range(30):
        fixed = rng.getrandbits(s)
        queries.append((fixed, fixed & rng.getrandbits(s)))
    for fixed, values in queries:
        def count(rows, rhs):
            columns = binary.minor.binary_basis(syndrome(rows, 1 << j) for j in range(s) if not fixed & (1 << j))
            try:
                binary.minor.coordinates(rhs ^ syndrome(rows, values), columns)
            except KeyError:
                return 0
            return 1 << (s - fixed.bit_count() - len(columns))
        (a, u), (b, v) = recipe
        expected = count(a, u) + count(b, v) - 2 * count((*a, *b), u | (v << len(a)))
        actual, label = fit.completion(fixed, values)
        if actual != expected or (label is None) != (actual == 0):
            raise AssertionError('partial count differs from planted flat intersections')
        if label is not None and (label & fixed != values or not bit_at(recipe, label)):
            raise AssertionError('lift disagrees with the original input')
    return len(queries)


def control(s, shared):
    chart = single.chart_for(s)
    rng = Random(64731 + 19 * s + shared)
    rows = []
    while len(rows) < 6 - shared:
        m = rng.getrandbits(s)
        if len(binary.minor.binary_basis((*rows, m))) > len(rows):
            rows.append(m)
    recipe = [(tuple(rows[:3]), 7), (tuple(rows[:shared] + rows[3:]), 6)]
    encodings = [affine_trace(chart, *p) for p in recipe]
    trace = single.joined(binary.combine(chain.from_iterable(v.items() for v, _ in encodings)), 31)
    constant = encodings[0][1] ^ encodings[1][1]
    # Transport the supplied multiplication law and all original-label validation masks.
    forward, backward = recoding(s, 65011 + s)
    inv = [backward(1 << j) for j in range(s)]
    ftab, btab = witness.linear_tables([forward(1 << j) for j in range(s)]), witness.linear_tables(inv)
    def mul(x, y):
        p = chart.mul(witness.linear_image(x, btab), witness.linear_image(y, btab))
        return witness.linear_image(p, ftab)
    transported = binary.BinaryTraceChart(s, forward(chart.basis[0]), CountProducts(mul))
    recipe = [(tuple(sum(((m & col).bit_count() % 2) << j for j, col in enumerate(inv)) for m in masks), b)
              for masks, b in recipe]
    before = transported.mul.calls
    fit = transported.factor_pair(trace, constant)
    work = transported.mul.calls - before
    if fit is None or fit.cubic_support != (6, 5, 3, 0)[shared]:
        raise AssertionError('failed to recover the hidden top')
    labels = range(1 << s) if s <= 9 else [rng.getrandbits(s) for _ in range(64)]
    if any(bit_at(recipe, x) != bit_at(fit.products, x) for x in labels):
        raise AssertionError('returned affine products fail on transported labels')
    count = checked_queries(fit, recipe, rng)
    before = transported.mul.calls
    one = transported.factor_cubic(trace, constant)
    single_work = transported.mul.calls - before
    ambient = None
    if s <= 9:
        before = transported.mul.calls
        matched, bits = ambient_tables(transported, trace, constant)
        if not matched or bits != [bit_at(recipe, x) for x in range(1 << s)]:
            raise AssertionError('ambient truth-table baseline disagrees')
        ambient = transported.mul.calls - before
    return dict(width=s, shared=shared, sha256=coefficient_hash(trace, s), constant=constant,
                coordinate_shears=3 * s, chain_depth=30, balanced_depth=5, top_dimension=fit.cubic_support,
                function_dimension=len(fit.masks), proposal_words=fit.cubic_proposal_words,
                labels=len(labels), partial_counts=count, field_products=work,
                one_top_fits=one is not None, one_top_products=single_work, ambient_products=ambient)


def wide_trial(route):
    s = 785
    archive = json.loads(single.ARCHIVE.read_text())
    chart = wide_chart(archive)
    setup = chart.mul.calls
    raw, _, _ = chart.convert([sum(1 << j for j in archive['axes'])])
    if coefficient_hash(raw, s) != archive['trace_sha256']:
        raise AssertionError('source differs from the archived monomial')
    trace = {k: v ^ binary.minor.rotate(v, 1, s) for k, v in raw.items()}
    trace = {k: v for k, v in trace.items() if v}
    del raw
    record = dict(sha256=coefficient_hash(trace, s), table_entries=len(trace),
                  cubic_entries=sum(len(k) == 3 for k in trace))
    first = tuple(1 << j for j in archive['axes'])
    duals = [binary.minor.rotate(chart.dual(m), 1, s) for m in first]
    # Preserve the three individual rotated equations for the independent model checks.
    second = tuple(pairs.single.physical_basis(chart, (d,))[0] for d in duals)
    recipe = [(first, 7), (second, 7)]
    before = chart.mul.calls
    coefficient_before = chart.coefficient_products
    start = perf_counter()
    if route == 'pair':
        fit = chart.factor_pair(trace)
        if fit is None or fit.cubic_support != 6:
            raise AssertionError('missed the disjoint pair')
        record.update(proposal_words=fit.cubic_proposal_words, top_dimension=fit.cubic_support,
                      function_dimension=len(fit.masks), products=[(list(map(hex, rows)), b) for rows, b in fit.products])
    elif route == 'single':
        if chart.factor_cubic(trace) is not None:
            raise AssertionError('false single-product fit')
        record['one_top_fits'] = False
    elif route == 'border':
        # Reuse an archived witness with the specific two-term rotation recipe as advice.
        # The checked input to finish() contains the observed target, including all lower terms.
        fixed, _ = wide.setup(s, s)
        target, low = binary.split_trace(trace, s)
        with ZipFile(single.ARCHIVE.parent / 'width-785.zip') as source:
            data = source.read('coordinates.bin')
        stride = (s + 7) // 8
        source_bytes = len(data)
        original = (int.from_bytes(data[i:i + stride], 'little') for i in range(0, source_bytes, stride))
        words = [v ^ binary.minor.rotate(v, 1, s) for v in original]
        del data
        digest = sha256()
        for v in words:
            digest.update(v.to_bytes(stride, 'little'))
        slopes, selector = fixed.finish(target, words)
        selector = binary.combine(chain(selector.items(), low.items()))
        supports = fixed.exterior.supports
        coordinate_words = len(words)
        del words, target, fixed
        wide.setup.cache_clear()
        if witness.trace_polynomial(s, s, supports, slopes, selector) != trace:
            raise AssertionError('advised border witness disagrees with the paired input')
        record.update(archived_advice_bytes=source_bytes, cold_source_applications=archive['border']['applications'],
                      new_border_applications=0, coordinate_words=coordinate_words,
                      witness_sha256=digest.hexdigest())
    else:
        raise ValueError('unknown measurement route')
    elapsed = perf_counter() - start
    record['recognition_field_products'] = chart.mul.calls - before
    record['shared_chart_field_products'] = setup
    record['recognition_coefficient_products'] = chart.coefficient_products - coefficient_before
    record['coefficient_table_byte_lookups'] = record['recognition_coefficient_products'] * ((s + 7) // 8)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
    if route == 'pair':
        rng = Random(66017)
        if any(bit_at(fit.products, x) != bit_at(recipe, x) for x in (rng.getrandbits(s) for _ in range(128))):
            raise AssertionError('wide factor witness disagrees with physical labels')
        record['partial_counts'] = checked_queries(fit, recipe, rng)
        record['models'] = str(fit.completion()[0])
    return record, dict(seconds=elapsed, process_peak_bytes=peak, rss_budget_bytes=256 << 20,
                        within_budget=peak <= 256 << 20)


def binary_trial(route):
    s = 785
    rows = [(17, 241, 689), (29, 280, 713)]
    terms = [sum(1 << j for j in triple) for triple in rows]
    start = perf_counter()
    if route == 'physical_anf':
        fit = pairs.factor_binary_pair(s, terms)
        field_work = coefficient_work = 0
    else:
        chart = wide_chart(json.loads(single.ARCHIVE.read_text()))
        trace, c, _ = chart.convert(terms)
        fit = chart.factor_pair(trace, c)
        field_work = chart.mul.calls
        coefficient_work = chart.coefficient_products
    elapsed = perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
    if fit is None or fit.cubic_support != 6:
        raise AssertionError('failed on original binary monomials')
    source = [(tuple(1 << i for i in triple), 7) for triple in rows]
    checks = checked_queries(fit, source, Random(64447))
    return (dict(width=s, input_terms=list(map(hex, terms)), partial_counts=checks,
                 function_dimension=len(fit.masks), models=str(fit.completion()[0]), metered_field_products=field_work, coefficient_products=coefficient_work),
            dict(seconds=elapsed, process_peak_bytes=peak, rss_budget_bytes=256 << 20, within_budget=peak <= 256 << 20))


def measure():
    results = dict(census=census(), controls=[control(s, shared) for s in (6, 7, 9, 12, 22, 82, 191)
                                              for shared in (0, 1, 2, 3)], wide={})
    timings = {}
    for route in ('pair', 'single', 'border'):
        with ProcessPoolExecutor(max_workers=1, mp_context=get_context('spawn')) as pool:
            result, times = pool.submit(wide_trial, route).result()
        results['wide'][route] = result
        timings[route] = times
    results['binary_input'] = {}
    for route in ('physical_anf', 'convert_then_recognize'):
        with ProcessPoolExecutor(max_workers=1, mp_context=get_context('spawn')) as pool:
            result, times = pool.submit(binary_trial, route).result()
        results['binary_input'][route] = result
        timings[route] = times
    return results, timings


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--timings', type=Path)
    args = parser.parse_args()
    for path, data in zip((args.output, args.timings), measure()):
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=path.parent) as temp:
                tmp = Path(temp) / 'record.json'
                tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')
                tmp.replace(path)
