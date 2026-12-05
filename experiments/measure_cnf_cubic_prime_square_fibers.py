"""Enumerate ambiguous prime-square marked bands by residue class and check their quartics."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from math import comb
from pathlib import Path
from random import Random
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_quartic import word_runs
from .cnf_cubic_odd_inflation import inflate
from .cnf_cubic_pair_mark_decoder import (
    _prime_square_band_mate, band_from_word, recover_pair_mark_band, recover_pair_mark_cycle,
    recover_pair_mark_quartic, reverse_complement,
)
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_bit_from_cycle, quartic_from_cycle
from .measure_cnf_cubic_complementary_lags import graph_observation
from .measure_cnf_cubic_inflated_parent_statistic import (
    certify_size, coefficients, evaluate, inflation_traces, pair_certificate,
)
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_quartic_width_obstructions import signatures


# Each mirror pair has a symmetric sign of +1, -1, or zero in two skew orientations.
MIRROR_PAIRS = ((0, 0), (1, 1), (0, 1), (1, 0))


def ambiguous_band_count(p):
    a = (p-1)//2
    balanced = comb(2*p, p)
    words = comb(2*a, a)*((balanced+2)**a-balanced**a)
    skew_only = 2**a*((2**p+2)**a-(2**p)**a)
    return (words-skew_only)//4


def _balanced_patterns(length):
    return [pairs for pairs in product(MIRROR_PAIRS, repeat=length)
            if sum(1-x-y for x, y in pairs) == 0]


def ambiguous_pairs(p):
    """Emit one pair per ambiguous band, choosing the signs of both components once."""
    n = p*p
    a = (p-1)//2
    slots = [[] for _ in range(a+1)]
    for i in range(1, n//2+1):
        slots[min(i % p, -i % p)].append(i)
    balanced = {k: _balanced_patterns(k) for k in (a, p)}
    for means in product((0, 1, -1), repeat=a):
        if next((x for x in means if x), 0) != 1:
            continue
        choices = [balanced[a]]
        for mean in means:
            if mean:
                bit = int(mean < 0)
                choices.append([((bit, bit),)*p])
            else:
                choices.append(balanced[p])
        for chart in product(*choices):
            # The first nonzero residual sign selects one of Q and -Q.
            residual = (1-x-y for mean, cell in zip((0,)+means, chart) if not mean for x, y in cell)
            if next((s for s in residual if s), 0) != 1:
                continue
            word, mate = [0]*(n-1), [0]*(n-1)
            for indices, cell, mean in zip(slots, chart, (0,)+means):
                for i, (x, y) in zip(indices, cell):
                    word[i-1], word[-i] = x, y
                    mate[i-1], mate[-i] = (x, y) if mean else (1-y, 1-x)
            first, second = (min(tuple(w), reverse_complement(w)) for w in (word, mate))
            yield tuple(sorted((first, second)))


def marked_inflation_roots(n, runs, other_runs, work):
    """Positive odd inflations sharing the marked quartic, or None for a polynomial identity."""
    bits = 8*n+10
    j = bits//2
    difference = inflation_traces(runs, j, work)[1]-inflation_traces(other_runs, j, work)[1]
    polynomial = coefficients(difference, bits)
    if not polynomial:
        return None, 0
    low = next(abs(c) for c in polynomial if c)
    # Strip powers of X. Every positive integer root then divides this constant.
    maximum_j = ((low & -low).bit_length()-1)//2
    ties = [2*j+1 for j in range(maximum_j+1) if evaluate(polynomial, 4**j) == 0]
    return ties, maximum_j+1


def census(p):
    work = Work(None)
    tails = Counter()
    primitive = dict(marked_quartic_ties=0, center_ties=0)
    digest = sha256()
    a = (p-1)//2
    balanced = comb(2*p, p)
    unresolved = []
    inflation_ties = []
    marked_radices = maximum_radices = 0
    count = 0
    # Match the independent census order so the digest compares each pair and its certificate.
    def mirror_order(pair):
        w = pair[0]
        return tuple(w[-i]-w[i-1] for i in range(1, len(w)//2+1)), w

    for first, second in sorted(ambiguous_pairs(p), key=mirror_order):
        count += 1
        assert first != second and band_from_word(first, 1, work) == band_from_word(second, 1, work)
        assert _prime_square_band_mate(first, p, work) == second
        assert _prime_square_band_mate(second, p, work) == first
        h, t, u = signatures(first, work)
        H, T, U = signatures(second, work)
        primitive['marked_quartic_ties'] += int(t == T)
        primitive['center_ties'] += int(u+9*h == U+9*H)
        runs, other_runs = word_runs(first, work), word_runs(second, work)
        result = pair_certificate(p*p, runs, other_runs, work)
        ties, checked = marked_inflation_roots(p*p, runs, other_runs, work)
        marked_radices += checked
        maximum_radices = max(maximum_radices, checked)
        if ties is None or ties:
            inflation_ties.append(dict(words=[first, second], odd_factors=ties))
        if result['status'] == 'certified':
            tails[result['first_tail_inflation']] += 1
        else:
            unresolved.append(dict(words=[first, second], **result))
        digest.update(bytes(first)+bytes(second)+str(result).encode() + b'\n')
    assert count == ambiguous_band_count(p)
    return dict(prime=p, labeled_words=2**(p*p-1), ambiguous_bands=count, primitive=primitive,
                local_patterns_examined=4**a+4**p, local_patterns_retained=comb(2*a, a)+balanced,
                charts_before_residual_sign=comb(2*a, a)*((balanced+2)**a-balanced**a)//2,
                marked_inflation_ties=inflation_ties, marked_radices_checked=marked_radices,
                maximum_marked_radices_per_pair=maximum_radices,
                tail_inflations=dict(sorted(tails.items())), unresolved=unresolved,
                pair_digest=digest.hexdigest(), band_mate_and_trace_steps=work.steps)


def example_word(p, seed):
    """A nonperiodic, signed-skew two-orbit example at any tested p >= 5."""
    rng = Random(seed)
    n = p*p
    word = [0]*(n-1)
    for residue in range((p+1)//2):
        indices = [i for i in range(1, n//2+1) if min(i % p, -i % p) == residue]
        if residue == 1:
            pairs = [(0, 0)]*len(indices)
        else:
            # On every residual coset take equally many + and -, then fill the skew.
            k = rng.randint(1, len(indices)//2)
            pairs = [(0, 0)]*k+[(1, 1)]*k
            while len(pairs) < len(indices):
                bit = rng.randrange(2)
                pairs.append((bit, 1-bit))
            rng.shuffle(pairs)
        for i, (x, y) in zip(indices, pairs):
            word[i-1], word[-i] = x, y
    return tuple(word)


def sparse_residual_word(p):
    """Only multiples of p carry the balanced component; every other coset is saturated."""
    n = p*p
    word = [0]*(n-1)
    a = (p-1)//2
    for i in range(1, n//2+1):
        residue = min(i % p, -i % p)
        if residue:
            x = y = residue % 2
        elif a % 2 and i == a*p:
            x, y = 0, 1
        else:
            x = y = (i//p) % 2
        word[i-1], word[-i] = x, y
    return tuple(word)


def certify_examples():
    rows = []
    for p in (7, 11, 13):
        for word, seed in ((example_word(p, 1024+p), 1024+p), (sparse_residual_word(p), None)):
            work = Work(None)
            n = p*p
            mate = _prime_square_band_mate(word, p, work)
            assert mate is not None and band_from_word(mate, 1, work) == band_from_word(word, 1, work)
            runs, other = word_runs(word, work), word_runs(mate, work)
            cert = pair_certificate(n, runs, other, work)
            ties, radices = marked_inflation_roots(n, runs, other, work)
            rows.append(dict(prime=p, seed=seed, construction='sparse residual' if seed is None else 'mixed',
                             root=''.join(map(str, word)), marked_inflation_ties=ties,
                             marked_radices_checked=radices, balanced_repetition=cert,
                             band_mate_and_trace_steps=work.steps))
    return rows


def check_seam_residues(fine, seam, r, work):
    pair = [inflate(interleave(fine, order), r) for order in (seam, reverse_complement(seam))]
    assert band_from_word(pair[0], 1, work) == band_from_word(pair[1], 1, work)
    h, t, u = signatures(pair[0], work)
    H, T, U = signatures(pair[1], work)
    rho, A = 4**r, 4**(r//2)
    x = rho**len(fine)
    delta = int(seam[0] == 0)-int(seam[-1] == 1)
    for difference, residue in ((t-T, -2*A), (u-U, -5*A), (h-H, -A*A)):
        assert (difference-x*delta*residue) % (rho*x) == 0


def seam_checks():
    work = Work(None)
    pairs = trials = 0
    for m in range(2, 7):
        for fine in product((0, 1), repeat=m-1):
            if fine[0] != 1 or fine[-1] != 1:
                continue
            for q in (5, 7, 9):
                for seam in product((0, 1), repeat=q-1):
                    if 2*sum(seam) != q-1 or seam[0] != seam[-1]:
                        continue
                    pairs += 1
                    for r in (1, 3, 5):
                        check_seam_residues(fine, seam, r, work)
                        trials += 1
    physical = []
    for p, r, outer in ((7, 1, (0, 0, 1, 0, 1, 1)), (7, 3, (1, 0, 1, 0, 1, 0))):
        fine = sparse_residual_word(p)
        mate = _prime_square_band_mate(fine, p, work)
        values, bands = [], []
        acquire, inverse = Work(None), Work(None)
        for i, root in enumerate((fine, mate)):
            child = interleave(inflate(root, r), outer)
            sites = graph_observation(child, 6127+r, bool(i))
            band = band_from_cycle(sites, acquire)
            sign = 1 if sum(band) < 0 else -1
            value = quartic_from_cycle(sites, sign, acquire)
            answer = recover_pair_mark_quartic(band, value, inverse)
            assert answer.representatives == (min(child, reverse_complement(child)),)
            bands.append(tuple(sign*b for b in band))
            values.append(value)
        assert bands[0] == bands[1] and values[0] != values[1]
        physical.append(dict(p=p, inflation=r, outer_separator=outer, child_pairs=len(child)+1,
                             seed=6127+r, quartic_difference_bits=abs(values[0]-values[1]).bit_length(),
                             both_acquisitions=acquire.steps, both_quartic_inverses=inverse.steps))
    bits = []
    for p, r in ((5, 1), (7, 3), (11, 1), (13, 3)):
        fine = sparse_residual_word(p)
        mate = _prime_square_band_mate(fine, p, work)
        index = r*(2*p-1)
        full, modular = Work(None), Work(None)
        values, selected = [], []
        for root in (fine, mate):
            sites = graph_observation(inflate(root, r), 9029+p, True)
            sign = 1 if sum(band_from_cycle(sites, work)) < 0 else -1
            values.append(quartic_from_cycle(sites, sign, full))
            selected.append(quartic_bit_from_cycle(sites, sign, index, modular))
        assert selected == [(v >> index) & 1 for v in values] and selected[0] != selected[1]
        assert (values[0]-values[1]) % (1 << index) == 0
        bits.append(dict(prime=p, inflation=r, bit_index=index, selected_bits=selected,
                         modulus_bits=index+6, exact_value_bits=[v.bit_length() for v in values],
                         both_exact_queries=full.steps, both_bit_queries=modular.steps))
    return dict(oriented_pairs=pairs, literal_inflation_trials=trials, physical_children=physical,
                physical_bit_queries=bits)


def physical_trial(p, seed, invert, ambiguous, factors=()):
    word = list(example_word(p, seed))
    if not ambiguous:
        # Break one saturated residue, which makes the mean nonintegral.
        word[0] ^= 1
    word = tuple(word)
    for r in factors:
        word = inflate(word, r)
    sites = graph_observation(word, seed, invert)
    acquisition, inverse, algebra = Work(None), Work(None), Work(None)
    band = band_from_cycle(sites, acquisition)
    seam = 1 if sum(band) < 0 else -1
    value = quartic_from_cycle(sites, seam, acquisition)
    expected_band = recover_pair_mark_band(band, algebra)
    assert len(expected_band.representatives) == 1+int(ambiguous)
    expected = recover_pair_mark_quartic(band, value, algebra)
    result = recover_pair_mark_cycle(sites, inverse)
    assert result == expected and min(word, reverse_complement(word)) in result.representatives
    previous, full = Work(inverse.steps), Work(None)
    with patch('experiments.cnf_cubic_pair_mark_decoder._prime_square_cycle_orbits', return_value=None):
        assert recover_pair_mark_cycle(sites, full) == expected
        try:
            assert recover_pair_mark_cycle(sites, previous) == expected
            completed = True
        except _LimitReached:
            completed = False
    return dict(root_prime=p, inflation_factors=factors, circumference=len(word)+1,
                seed=seed, complemented=invert, vertices=len(sites),
                band_orbits=len(expected_band.representatives), quartic_orbits=len(result.representatives),
                acquisition_from_sites=acquisition.steps, direct_from_sites=inverse.steps,
                previous_from_sites=full.steps, previous_steps_under_same_budget=previous.steps,
                previous_completed_under_same_budget=completed)


def measure():
    rows = [census(3), census(5)]
    reference = certify_size(25)
    assert rows[-1]['pair_digest'] == reference['certificate_summary_sha256']
    assert rows[-1]['ambiguous_bands'] == reference['competing_pairs']
    assert rows[-1]['tail_inflations'] == reference['first_tail_inflations']
    trials = [physical_trial(p, 9137+p+int(invert), invert, ambiguous)
              for p in (5, 7, 11, 17) for invert, ambiguous in
              ((False, True), (True, True), (False, False))]
    trials += [physical_trial(7, 3083, True, True, factors) for factors in ((3,), (9,), (3, 3))]
    assert trials[-1]['direct_from_sites'] == trials[-2]['direct_from_sites']
    return dict(census=rows, independent_full_census=reference, individual_certificates=certify_examples(),
                seam_residues=seam_checks(),
                exact_counts={str(p): ambiguous_band_count(p) for p in (3, 5, 7, 11, 17, 31)},
                shuffled_graphs=trials)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(measure(), indent=2)+'\n')
