"""Certify odd separator widths and compare the measured inverse with parent-band search."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from math import gcd
from pathlib import Path
from random import Random

from .cnf_cubic_balanced_repetitions import carry_candidates, carry_equation
from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_pair_mark_decoder import (
    _balanced_repetition_chart, _band_from_counts, _checked_band_counts, _five_copy_chart, _repetition_quartic,
    band_from_word, recover_pair_mark_band, recover_pair_mark_cycle, recover_pair_mark_quartic,
    reverse_complement,
)
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_from_cycle
from .measure_cnf_cubic_complementary_lags import graph_observation
from .measure_cnf_cubic_fivecopy_separators import scalar
from .measure_cnf_cubic_pair_interleavings import interleave


def separators(q):
    for half in product((0, 1), repeat=q//2):
        yield half+reverse_complement(half)


def evaluate(coefficients, x):
    value = 0
    for c in reversed(coefficients):
        value = value*x+c
    return value


def slope_polynomial(sep):
    q = len(sep)+1
    base = 1 << (4*q+12)
    work = Work(None)
    packed = carry_equation(base, 1, 0, sep, work)[1]
    coefficients = []
    for _ in range(q):
        packed, digit = divmod(packed, base)
        if 2*digit > base:
            digit -= base
            packed += 1
        coefficients.append(digit)
    assert packed == 0 and coefficients[0] == -18*(q//2) and coefficients[-1] == 18*(q//2)
    # q evaluations certify the proposed degree-(q-1) polynomial independently
    # of the choice of packing radix.
    for j in range(1, q+1):
        assert evaluate(coefficients, 4*j) == carry_equation(4*j, 1, 0, sep, work)[1]
    return coefficients


def certify_width(q):
    assert q >= 3 and q % 2 == 1
    maximum_norm = small_checks = largest_m = words = 0
    digest = sha256()
    seven = []
    for sep in separators(q):
        coeff = slope_polynomial(sep)
        norm = sum(map(abs, coeff))
        maximum_norm = max(maximum_norm, norm)
        words += 1
        if q == 7:
            seven.append(dict(separator=''.join(map(str, sep)), slope_ascending=coeff))
        D, m = 16, 2
        # Some nontrivial cyclotomic factor is coprime to the slope and has
        # degree at least two, even at composite copy counts.
        while D < 4*norm*norm:
            phi = (D**q-1)//(D-1)
            period = phi//gcd(phi, evaluate(coeff, D))
            assert period >= D//16, (sep, m, period)
            small_checks += 1
            largest_m = max(largest_m, m)
            D *= 4
            m += 1
        digest.update((str((sep, coeff, m))+'\n').encode())
    row = dict(copies=q, separators=words, maximum_coefficient_norm=maximum_norm,
               finite_period_checks=small_checks, largest_parent_checked=largest_m,
               certificate_sha256=digest.hexdigest())
    if seven:
        row['polynomials'] = seven
    return row


def exhaustive(q, maximum, outsider_max):
    work = Work(None)
    cases = orbits = outsiders = 0
    for m in range(2, maximum+1):
        by_band = {}
        for parent in product((0, 1), repeat=m-1):
            for sep in separators(q):
                w = interleave(parent, sep)
                canonical = min(w, reverse_complement(w))
                band = band_from_word(w, 1, work)
                answer = recover_pair_mark_quartic(band, scalar(w, work), work)
                assert answer.representatives == (canonical,)
                by_band.setdefault(band, set()).add(canonical)
                cases += 1
        orbits += sum(map(len, by_band.values()))
        if q*m <= outsider_max:
            for w in product((0, 1), repeat=q*m-1):
                outsiders += 1
                band = band_from_word(w, 1, work)
                if band in by_band:
                    assert min(w, reverse_complement(w)) in by_band[band]
    return dict(copies=q, largest_parent=maximum, labeled_templates=cases, observed_orbits=orbits,
                arbitrary_labeled_children=outsiders)


def trial(parent, chain, name):
    w = parent
    for sep in chain:
        w = interleave(w, sep)
    canonical = min(w, reverse_complement(w))
    acquisition, direct = Work(None), Work(None)
    band = band_from_word(w, 1, acquisition)
    value = scalar(w, acquisition)
    assert recover_pair_mark_quartic(band, value, direct).representatives == (canonical,)
    known = Work(None)
    counts = _checked_band_counts(band, known)
    supplied = _balanced_repetition_chart(counts, known, (len(chain[-1])+1,))
    assert _repetition_quartic(supplied, counts[0], value, known).representatives == (canonical,)
    diagnostic = Work(None)
    sep, skew, crossings = _balanced_repetition_chart(counts, diagnostic)
    carries, _, _ = carry_candidates(skew, crossings, value, sep, diagnostic)
    recognized = len(sep)+1
    alternatives = max(0, (carries.stop-carries.start+carries.step-1)//carries.step)
    baseline = Work(direct.steps)
    visited = 0
    try:
        counts = _checked_band_counts(band, baseline)
        assert _five_copy_chart(*counts, baseline) is None
        sep, skew, crossings = _balanced_repetition_chart(counts, baseline)
        inner = _band_from_counts(counts[0], skew, crossings)
        baseline.charge(4*len(skew))
        roots = recover_pair_mark_band(inner, baseline)
        for candidate in roots.representatives:
            visited += 1
            possible = interleave(candidate, sep)
            baseline.charge(len(possible))
            if scalar(possible, baseline) == value:
                # Grant the search the uniqueness guarantee; stop at its first hit.
                baseline.charge(3*len(possible))
                assert min(possible, reverse_complement(possible)) == canonical
                break
        else:
            raise AssertionError('missing parent')
        complete = True
    except _LimitReached:
        complete = False
    return dict(case=name, starting_pairs=len(parent)+1, final_pairs=len(w)+1, copies=[len(s)+1 for s in chain],
                separators=[''.join(map(str, s)) for s in chain], acquisition=acquisition.steps,
                inverse=direct.steps, supplied_count_inverse=known.steps, recognized_copies=recognized,
                trace_transitions=recognized-1, correlation_updates=recognized-1, admissible_carries=alternatives,
                scalar_bits=value.bit_length(), search_steps=baseline.steps,
                search_completed=complete, search_parents_visited=visited)


def build():
    root = tuple(map(int, '01111011100'))
    rng = Random(54071)
    rows = [trial(root, [sep], 'primitive collision') for sep in separators(7)]
    for m in (32, 128, 512, 2048):
        half = tuple(rng.randrange(2) for _ in range(m//2-1))
        rows.append(trial(half+(1,)+half[::-1], [(0, 1, 1, 0, 0, 1)], 'dense mirrored parent'))
    for q in (3, 7, 9, 11, 17, 23, 63, 127):
        half = tuple(rng.randrange(2) for _ in range(q//2))
        rows.append(trial(root, [half+reverse_complement(half)], 'vary copy count'))
    nested = [(0, 0, 1, 0, 1, 1), (0, 1), (1, 0, 1, 0, 1, 0), (1, 0)]
    rows.extend(trial(root, nested[:depth], 'vary depth') for depth in range(1, len(nested)+1))
    rows.append(trial(root, [interleave((1, 0), nested[0])], 'overlapping 7- and 21-copy descriptions'))
    graphs = []
    half = tuple(rng.randrange(2) for _ in range(14))
    wide = half+reverse_complement(half)
    graph_cases = [(root, nested[0], 2941, False), (root, nested[0], 8051, True),
                   (root, wide, 6703, False), (root, wide, 1049, True),
                   (tuple(rng.randrange(2) for _ in range(30)), wide, 5639, False)]
    for parent, sep, seed, invert in graph_cases:
        w = interleave(parent, sep)
        sites = graph_observation(w, seed, invert)
        acquire, direct, raw = Work(None), Work(None), Work(None)
        band = band_from_cycle(sites, acquire)
        sign = -1 if sum(band) > 0 else 1
        value = quartic_from_cycle(sites, sign, acquire)
        expected = recover_pair_mark_quartic(band, value, direct)
        assert expected.representatives == (min(w, reverse_complement(w)),)
        assert recover_pair_mark_cycle(sites, raw) == expected
        graphs.append(dict(seed=seed, inverted=invert, vertices=len(sites),
                           parent_pairs=len(parent)+1, copies=len(sep)+1, chart_acquisition=acquire.steps,
                           inverse=direct.steps, direct_from_sites=raw.steps))
    return dict(width_certificates=[certify_width(q) for q in range(3, 24, 2)],
                census=[exhaustive(7, 12, 21)], trials=rows, shuffled_graphs=graphs)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
