"""Reproduce the marked slice inverse, its algebraic certificate and input costs."""
from argparse import ArgumentParser
from collections import Counter
import json
from math import comb
from pathlib import Path
from random import Random
from resource import RUSAGE_SELF, getrusage
import sys
from time import perf_counter

from .cnf_cubic_block_counts import _plane_supports, _relations, _response_spaces
from .cnf_cubic_complete_grid import grid_incidence
from .cnf_cubic_cross_components import Work, component_charts
from .cnf_cubic_marked_decoder import MarkedDecoder, marked_letters, recover_marked_slice, zero_slice
from .cnf_cubic_pair_signs import pair_incidence
from .cnf_cubic_plane_covers import cover_choices
from .cnf_cubic_point_classes import signed_neighbors
from .cnf_cubic_tile_algebra import trace_polynomial
from .cnf_cubic_tile_words import tile_word_plan
from .cnf_palette_cyclic_minor import binary_basis, coordinates
from .measure_cnf_cubic_cross_components import geometry
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_cross_walk
from .measure_cnf_cubic_pair_signs import pair_fixture
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_tile_substitutions import substitute
from .measure_cnf_cubic_tile_words import determinant, matrix, multiply


def grid_from_blocks(blocks):
    rows = [v for factors, _ in blocks for v in factors]
    pivots = binary_basis(rows)
    spaces = _response_spaces(rows, [7 << (3*j) for j in range(len(blocks))], pivots)
    choices = cover_choices(len(blocks), _plane_supports(spaces))
    r, c, basis, missing = grid_incidence(spaces, choices, len(rows)-len(pivots), allow_holes=True)
    target = sum(value << (3*j) for j, (_, value) in enumerate(blocks))
    phase = sum(((rel & target).bit_count() & 1) << j for j, rel in enumerate(_relations(rows, pivots)))
    return r, c, coordinates(phase, basis), missing


def raw_profile_case(letters, sign, seed, transpose, inverted, verify_slice):
    """Acquire a signed cycle from shuffled raw blocks, then check a supplied slice inverse."""
    seam = int(sign < 0)
    bits = tuple(base ^ tile for tile in letters for base in (0, seam, 1, 1-seam))
    n = len(bits)
    half = n//2
    edges = geometry(half, 'long cycle')
    phase = phase_mask(bits)
    names = Random(seed).sample(range(n), n)
    renamed = {tuple(sorted((names[i], names[j]))) for i, j in edges}
    mapped = sum(((phase >> i) & 1) << label for i, label in enumerate(names))
    start = perf_counter()
    fixture = pair_fixture(n, renamed, inverted, mapped, 0, seed, transpose)
    encoded = perf_counter()
    grid = grid_from_blocks(fixture.blocks)
    k, point_phase, pairs, pair_phase = pair_incidence(*grid)
    neighbors = signed_neighbors(k, pairs, pair_phase)
    (background, chart), = [(bg, c) for bg, c in component_charts(neighbors, point_phase) if c]
    acquired = perf_counter()
    plan = tile_word_plan(chart[2][0][0][1], background, 0, Work(None))
    coefficients = {}
    seen = 0
    for (picked, one, two), weight in plan.profiles_and_weights():
        a, remainder = divmod(one+2*two-2*picked, half-1)
        assert not remainder
        if two == comb(a, 2):
            coefficients[a, picked-a] = weight
        seen += 1
    built = perf_counter()
    work = Work(None)
    verify_slice(coefficients, work)
    assert coefficients == zero_slice(letters, sign, Work(None))
    recovered = perf_counter()
    expected = physical_cross_walk(half, half, edges, phase, invert=inverted)[0]
    assert ((1 << fixture.width)-plan.bias())//2 == expected
    return dict(sites=n, sign=sign, seed=seed, transpose=transpose, inverted=inverted,
                blocks=len(fixture.blocks), variables=fixture.width, profiles_scanned=seen,
                process_peak_rss_bytes=getrusage(RUSAGE_SELF).ru_maxrss*(1 if sys.platform == 'darwin' else 1024),
                slice_entries=len(coefficients), decoder_steps=work.steps, count_sha256=digest(expected),
                seconds=dict(encode=encoded-start, acquire=acquired-encoded, compile_and_slice=built-acquired,
                             recover=recovered-built, independently_count=perf_counter()-recovered))


def raw_case(suffix, sign, seed, transpose, inverted):
    def verify_slice(coefficients, work):
        answer = recover_marked_slice(coefficients, work)
        assert answer is not None and (answer.sign, answer.suffix) == (sign, suffix)
    return dict(raw_profile_case(marked_letters(suffix), sign, seed, transpose, inverted, verify_slice),
                suffix=suffix)


def certificate():
    x, y = substitute((0,), 2), substitute((1,), 2)
    mark = marked_letters(())
    def poly(letters):
        return trace_polynomial(letters, Work(None))[0]
    def times(f, g):
        out = Counter()
        for (i, j), a in f.items():
            for (k, l), b in g.items():
                out[i+k, j+l] += a*b
        return out
    p = poly(x)
    rows = [poly(mark+word) for word in ((), x, y, x+y)]
    residual = Counter(rows[3])
    residual.subtract(times(p, rows[1]))
    residual.subtract(times(p, rows[2]))
    residual.update(times(times(p, p), rows[0]))
    residual.subtract(times({(4, 0): 1}, rows[0]))
    assert not any(residual.values())
    decoder = MarkedDecoder(0, Work(None))
    matrix_rows = [[probe.formal(row, n, 97, Work(None)) for row, n in zip(rows, (4, 8, 8, 12))]
                   for probe in decoder.probes]
    minor = determinant([row[:3] for row in matrix_rows]) % 97
    assert minor == 29
    return dict(coefficient_keys_checked=len(residual), nonzero_residual=0, field=97,
                macro_trace='17/4', macro_determinant=1, macro_mixed=3, rows=matrix_rows, minor=minor)


def probe_basis(decoder):
    polynomial = trace_polynomial(marked_letters((0, 1)), Work(None))[0]
    return [row+[probe.formal(polynomial, 12, decoder.modulus, Work(None))]
            for row, probe in zip(decoder.rows, decoder.probes)]


def append_macro(coords, bit, p, k, m):
    # Right-multiply in I,X,Y,XY at determinant one and mixed trace three.
    a, b, c, e = coords
    if bit:
        return -c % m, -e % m, (a+p*c) % m, (b+p*e) % m
    return (k*c-b-p*e) % m, (a+p*(b+c)+3*e) % m, (p*c+e) % m, -c % m


def source_measurements(suffix, decoder):
    m = decoder.modulus
    p = 17*pow(4, -1, m) % m
    k = (3-p*p) % m
    coords = (1, 0, 0, 0)
    for bit in suffix:
        coords = append_macro(coords, bit, p, k, m)
    return [sum(v*w for v, w in zip(row, coords)) % m for row in probe_basis(decoder)]


def exhaustive_inverse(size):
    work = Work(None)
    decoder = MarkedDecoder(size, work)
    m = decoder.modulus
    p = 17*pow(4, -1, m) % m
    k = (3-p*p) % m
    rows = probe_basis(decoder)

    def visit(prefix, coords):
        if len(prefix) == size:
            values = [sum(v*w for v, w in zip(row, coords)) % m for row in rows]
            assert decoder.decode(values) == prefix
            return 1
        return sum(visit(prefix+(bit,), append_macro(coords, bit, p, k, m)) for bit in (0, 1))

    words = visit((), (1, 0, 0, 0))
    assert words == 1 << size
    return dict(length=size, words_recovered=words, modulus_bits=m.bit_length())


def inverse_panel():
    rows = []
    rng = Random(534)
    for size in (0, 1, 2, 8, 32, 128, 512, 2048):
        for style in ('mixed', 'repeated'):
            suffix = tuple(rng.randrange(2) for _ in range(size)) if style == 'mixed' else (1,)*size
            work = Work(None)
            begin = perf_counter()
            decoder = MarkedDecoder(size, work)
            calibration = work.steps
            values = source_measurements(suffix, decoder)
            start = perf_counter()
            assert decoder.decode(values) == suffix
            rows.append(dict(length=size, style=style, modulus_bits=decoder.modulus.bit_length(),
                             calibration_steps=calibration, inverse_steps=work.steps-calibration,
                             source_and_setup_seconds=start-begin, inverse_seconds=perf_counter()-start))
    return rows


def slices():
    rows = []
    rng = Random(5230)
    for length in (0, 1, 3, 7, 15, 31):
        suffix = tuple(rng.randrange(2) for _ in range(length))
        letters = marked_letters(suffix)
        for sign in (-1, 1):
            source_work, recovery_work = Work(None), Work(None)
            coefficients = zero_slice(letters, sign, source_work)
            decoder = MarkedDecoder(length, Work(None))
            values = [p.slice(coefficients, len(letters), sign, decoder.modulus, Work(None))
                      for p in decoder.probes]
            assert values == source_measurements(suffix, decoder)
            actual = recover_marked_slice(coefficients, recovery_work)
            assert (actual.sign, actual.suffix) == (sign, suffix)
            rows.append(dict(length=length, sign=sign, sites=4*len(letters), entries=len(coefficients),
                             max_coefficient_bits=max(abs(v).bit_length() for v in coefficients.values()),
                             generate_steps=source_work.steps, largest_transfer_table=source_work.peak_table,
                             recognize_and_check_steps=recovery_work.steps))
    return rows


def budget_comparison():
    # Give both algorithms the same residues and calibration. The baseline also gets
    # the fourth calibration column free. It shares every prefix and short-circuits mismatches.
    cap = 4096
    rows = []
    for size in (2, 4, 8, 12, 16, 32):
        work = Work(None)
        decoder = MarkedDecoder(size, work)
        m = decoder.modulus
        p = 17*pow(4, -1, m) % m
        k = (3-p*p) % m
        suffix = (1,)*size
        wanted = source_measurements(suffix, decoder)
        calibration = work.steps
        assert decoder.decode(wanted) == suffix
        basis = probe_basis(decoder)
        stack = [(0, (1, 0, 0, 0))]
        spent = leaves = 0
        matched = False
        while stack:
            depth, coords = stack.pop()
            if depth == size:
                leaves += 1
                hits = 0
                for target, row in zip(wanted, basis):
                    if spent+9 > cap:
                        break
                    spent += 9  # four multiplications, three additions, reduction and comparison
                    if sum(v*w for v, w in zip(row, coords)) % m != target:
                        break
                    hits += 1
                if hits == 3:
                    matched = True
                    break
                if cap-spent < 9:
                    break
            else:
                if spent+18 > cap:
                    break
                # Multiplication by Y and X takes at least 18 arithmetic operations together.
                # This favorable charge omits stack management and comparisons at internal nodes.
                spent += 18
                for bit in (1, 0):
                    stack.append((depth+1, append_macro(coords, bit, p, k, m)))
        rows.append(dict(length=size, shared_calibration=calibration, inverse_steps=work.steps-calibration,
                         inverse_fits=work.steps-calibration<=cap, prefix_trial_steps=spent,
                         trial_leaves_reached=leaves, prefix_trial_fits=matched))
    return dict(cap_after_common_calibration_and_measurement=cap, target='all ones, lexicographically last', rows=rows)


def scalar_census(depth, size, point):
    # A collision modulo the prime could conceal distinct integer traces.
    prime = 2**61-1
    clean = substitute((0,), depth)
    def transfer(word):
        return tuple(v % prime for v in matrix(tuple(site ^ bit for bit in word for site in (2, 0, 3, 1)), point))
    generators = [transfer(clean), transfer(tuple(1-v for v in clean))]
    start = transfer((1,)+clean[1:])
    seen = set()
    def visit(prefix, remaining):
        if not remaining:
            seen.add((prefix[0]+prefix[3]) % prime)
            return
        for generator in generators:
            visit(tuple(v % prime for v in multiply(prefix, generator)), remaining-1)
    visit(start, size)
    expected = ((1 << size)+(1 << (size//2) if size%2 == 0 else 0))//2 if depth == 1 else 1 << size
    assert len(seen) == expected
    return dict(depth=depth, free_letters=size, point=point, prime=prime, distinct=len(seen))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = [raw_case(*case) for case in (((), 1, 783, False, False), ((), -1, 982, True, True),
                                        ((1,), -1, 535, True, True))]
    result = dict(certificate=certificate(), inverse=inverse_panel(), exhaustive_inverse=exhaustive_inverse(18),
                  signed_slices=slices(),
                  same_budget=budget_comparison(), raw=raw,
                  scalar_census=[scalar_census(k, 18, point) for k in (1, 2, 3) for point in ((2, 3, 2), (3, 2, 3))])
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
