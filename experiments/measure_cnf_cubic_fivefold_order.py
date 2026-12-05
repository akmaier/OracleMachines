"""Reproduce the four-switch quartic separation certificate and band-plus-prefix trials."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_order import permanent_order, root_interval
from .cnf_cubic_fivefold_quartic import (
    LOWER, MARK, UPPER, child, child_blocks, fine_matrix, run_matrix, trace_rows, word_runs,
)
from .cnf_cubic_pair_mark_decoder import (
    _quartic_roots, reverse_complement, screen_pair_mark_quartic_prefix, six_multiple_words,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import quartic_at_two
from .measure_cnf_cubic_fivefold_quartic import generate_case, ordered_trial
from .verify_cnf_cubic_fivefold_residues import small_fibers


def score(prefix, matrix, work):
    constant, quadratic, quartic = trace_rows(prefix, matrix, work)
    return 2*constant*quartic-quadratic**2


def check_identity():
    work = Work(None)
    for s in range(2, 15):
        z = 4**s
        a, b = [fine_matrix(root, work) for root in six_multiple_words(s)]
        assert score(MARK, a, work) == score(MARK, b, work)
        diff = sum(score(c, b, work)-score(c, a, work) for c in (UPPER, LOWER))
        assert 8*diff == 9*z*(z-4)*(z-2)*(z-1)**2*(z+1)*(z+2)*(z*z-z+1)*(z*z+z+1)
    return dict(variable='4**s', numerator_degree_bound=12, interpolation_s=list(range(2, 15)),
                scalar_source='literal letter products')


def check_uniform_bounds():
    radius = Fraction(1, 4)
    diagonal = 1-3*radius**2-radius**4
    largest = (3*radius+4*radius**3+radius**5)/diagonal
    smallest = (2*radius+radius**3)/diagonal
    assert diagonal >= Fraction(3, 4) and largest <= Fraction(17, 16) and smallest <= Fraction(2, 3)
    p = 4-Fraction(3, 4)*(Fraction(17, 16)+Fraction(2, 3))-Fraction(17, 16)**2*Fraction(2, 3)
    assert p > Fraction(3, 4)+Fraction(17, 16)**2
    eta = Fraction(2, 256)
    assert (1+2*eta)/(1-2*eta) < 2 and 2*eta/(1-2*eta)**2 < min(Fraction(1, 2), 3*eta)
    gap = Fraction(9, 16)*Fraction(3, 4)*Fraction(7, 8)*Fraction(15, 16)**2/Fraction(17, 16)**2
    error = Fraction(40960, 16**5)
    assert gap > Fraction(1, 4) and error < Fraction(1, 20)
    return dict(normalized_diagonal_lower=str(diagonal), larger_ratio_upper=str(largest),
                smaller_ratio_upper=str(smallest), normalized_prefix_lower=str(p),
                separator_gap_times_z_lower=str(gap), two_radii_times_z_over_copies_upper=str(error))


def compact_matches(band, high, omitted, work, *, promised_unique=False):
    """Reuse the band inverse and matrix powers. Stop at the first matching leaf per root."""
    roots, depth = _quartic_roots(band, work)
    matched = []
    leaves = 0

    def visit(matrix, level, first_fixed):
        nonlocal leaves
        if level == depth:
            leaves += 1
            work.charge(2)
            return trace_rows(MARK, matrix, work)[2] >> omitted == high
        blocks = child_blocks(matrix, work)
        for sign in ((1,) if first_fixed else (1, -1)):
            work.charge(2)
            if visit(child(matrix, blocks, sign, work), level+1, False):
                return True
        return False

    candidates = roots.representatives
    if promised_unique:
        assert len(candidates) == 2
        candidates = candidates[:1]
    for word in candidates:
        work.charge(2*len(word)+1)
        if visit(run_matrix(word_runs(word, work), work), 0, word == reverse_complement(word)):
            matched.append(word)
    if promised_unique and not matched:
        matched.append(roots.representatives[1])
    return tuple(matched), leaves


def trial(s, signs, source_index):
    copies = 5**len(signs)
    n = 6*s*copies
    root = six_multiple_words(s)[source_index]
    seam = (-1)**source_index
    word, band = generate_case(root, signs, seam)
    source = Work(None)
    source.charge(3*n)
    scalar = quartic_at_two(marked_runs(word), source)
    omitted = 2*n-2*s+copies.bit_length()-1-5
    high = scalar >> omitted
    shared = Work(None)
    _quartic_roots(band, shared)
    direct = Work(None)
    screen = screen_pair_mark_quartic_prefix(band, high, omitted, direct)
    assert (screen.sign, screen.depth, screen.possible_roots) == (seam, len(signs), (root,))
    baseline = Work(None)
    matches, leaves = compact_matches(band, high, omitted, baseline)
    assert matches == screen.possible_roots
    promised = Work(None)
    promised_matches, promised_leaves = compact_matches(band, high, omitted, promised, promised_unique=True)
    assert promised_matches == matches
    cap = Work(direct.steps)
    try:
        assert compact_matches(band, high, omitted, cap)[0] == matches
        finished = True
    except _LimitReached:
        finished = False
    return dict(root_scale=s, root_pairs=6*s, depth=len(signs), signs=signs, source_root=source_index,
                signed_band_entries=len(band), quartic_bits=scalar.bit_length(), high_bits=high.bit_length(),
                omitted_bits=omitted, supplied_scalar_generation_steps=source.steps, possible_roots=1,
                exact_paths_on_band=2*2**len(signs), screen_steps=direct.steps, enumeration_steps=baseline.steps,
                shared_band_inversion_steps=shared.steps, enumeration_leaves=leaves,
                enumeration_within_screen_cap=finished, promised_single_root_steps=promised.steps,
                promised_single_root_leaves=promised_leaves, promised_single_root_within_cap=promised.steps <= direct.steps)


def controls():
    work = Work(None)
    keys = ('000101000', '010000010')
    roots = [tuple(map(int, key)) for key in keys]
    results = []
    for depth in (1, 2):
        data = [generate_case(root, (1,)*depth, 1) for root in roots]
        assert data[0][1] == data[1][1]
        a, b = [quartic_at_two(marked_runs(word), work) for word, _ in data]
        assert (a > b) == (depth == 1) and a != b
        results.append(dict(depth=depth, sign_path=[1]*depth, exact_quartics=[str(a), str(b)]))
    word, band = generate_case(six_multiple_words(2)[0], (1, 1), 1)
    word2, band2 = generate_case(six_multiple_words(2)[0], (-1, 1), 1)
    a, b = [quartic_at_two(marked_runs(w), work) for w in (word, word2)]
    omitted = 2*300-4+4-5
    assert band == band2 and a != b and a >> omitted == b >> omitted
    return dict(reversal_roots=keys, reversal=results, coarse_collision=dict(
        root_scale=2, source_root=0, sign_paths=[[1, 1], [-1, 1]], omitted_bits=omitted,
        shared_prefix=a >> omitted, distinct_exact_values=True))


def order_census(max_pairs):
    counts = []
    work = Work(None)
    for pairs in range(5, max_pairs+1):
        _, fibers = small_fibers(pairs)
        comparisons = certified = certified_bands = 0
        for group in fibers:
            charts = [root_interval(root, work) for root in group]
            directions = [permanent_order(a, b) for a, b in combinations(charts, 2)]
            comparisons += len(directions)
            certified += sum(x != 0 for x in directions)
            certified_bands += all(directions)
        counts.append(dict(root_pairs=pairs, ambiguous_bands=len(fibers), ordered_bands=certified_bands,
                           root_pairs_compared=comparisons, permanent_orders=certified,
                           inconclusive=comparisons-certified))
    return counts


def run():
    trials = [trial(2, (1, -1, 1, -1, -1)[:d], d % 2) for d in range(1, 6)]
    trials += [trial(s, (-1, 1), 1) for s in (6, 32, 128)]
    # Only the graph and its labels reach recognition; wall-clock fields are machine dependent.
    observation = ordered_trial(six_multiple_words(2)[1], (-1,), 42061, True)
    signed = {k: v for k, v in observation.items() if not k.endswith('seconds')}
    return dict(identity=check_identity(), uniform_bounds=check_uniform_bounds(),
                coarse_band_trials=trials, negative_controls=controls(),
                permanent_order_census=order_census(20), shuffled_signed_graph=signed)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    result = run()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')
