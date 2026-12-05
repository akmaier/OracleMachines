"""Verify the four-switch identities, finite residue cycles and signed-site costs."""
from argparse import ArgumentParser
from functools import partial
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_quartic import (
    LOWER, MARK, UPPER, child, child_blocks, fine_matrix, residue, residue_coefficients, run_matrix, trace_rows, word_runs,
)
from .cnf_cubic_fivefold_residues import (
    evaluate_polynomial, modular_children, modular_root, quartic_polynomials,
)
from .cnf_cubic_pair_mark_decoder import (
    PairMarkOrbits, _four_switch_root_is_separated, _observed_cycle_word, _prime_power,
    _root_quartic_orbits, recover_pair_mark_band, six_multiple_words,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import quartic_at_two
from .measure_cnf_cubic_fivefold_quartic import ordered_trial
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_pair_mark_decoder import band_from_word
from .verify_cnf_cubic_fivefold_quartic import common_depth, possible_depths


def _composite_cycle_orbits(word, fine, outer_first, seam, work):
    """Acquire the small root band and compute the exact lifted scalar only if needed."""
    roots = recover_pair_mark_band(band_from_word(fine, seam, work), work)
    if roots is None:
        return None
    depth = len(outer_first)
    if len(roots.representatives) == 1:
        return PairMarkOrbits(seam, (word,))
    matrix = run_matrix(word_runs(fine, work), work)
    width = 2*len(fine)
    half = (5**depth-1)//2
    work.charge(depth+len(fine)+3)
    target = residue(residue_coefficients(matrix, width, work), half, width)
    competing = []
    # Canonicalizing the full word also canonicalizes its repeated fine
    # prefix: the opposite orientation begins with the fine reverse complement.
    for candidate in roots.representatives:
        work.charge(len(fine)+8)
        if candidate != fine:
            coefficients = residue_coefficients(run_matrix(word_runs(candidate, work), work), width, work)
            if residue(coefficients, half, width) == target:
                competing.append(candidate)
    if not competing:
        return PairMarkOrbits(seam, (word,))
    for sign in reversed(outer_first):
        matrix = child(matrix, child_blocks(matrix, work), sign, work)
    value = trace_rows(MARK, matrix, work)[2]
    matches = _root_quartic_orbits(PairMarkOrbits(seam, tuple(competing)), depth, value, work)
    if matches is None:
        return PairMarkOrbits(seam, (word,))
    work.charge((len(word)+1)*(len(matches.representatives)+1)*len(matches.representatives).bit_length())
    return PairMarkOrbits(seam, tuple(sorted((word,)+matches.representatives)))


def _previous_cycle_orbits(cycle, n, work, *, generic=False):
    """Recover the complete quartic fiber when the actual signed sites expose a lift."""
    observed = _observed_cycle_word(cycle, n, work)
    if observed is None:
        return None
    seam, word = observed
    fine = word
    outer_first = []
    while n % 5 == 0:
        m = n//5
        work.charge(3*n+8)
        a = fine[m-1]
        if (fine[2*m-1], fine[3*m-1], fine[4*m-1]) != (1-a, 1-a, a):
            break
        prefix = fine[:m-1]
        if any(fine[j*m:(j+1)*m-1] != prefix for j in range(1, 5)):
            break
        n, fine = m, prefix
        outer_first.append(1-2*a)
    if not outer_first:
        return None
    if n > 2 and (n % 2 == 0 or _prime_power(n, work) != n):
        if generic or not _four_switch_root_is_separated(fine, len(outer_first), work):
            return _composite_cycle_orbits(word, fine, outer_first, seam, work)
    return PairMarkOrbits(seam, (word,))


def integer_identities():
    """13 evaluations establish the two-root differences of degree at most 12 in a=4**m."""
    def coefficients(word, work):
        f = fine_matrix(word, work)
        _, m1, m2 = trace_rows(MARK, f, work)
        _, p1, p2 = trace_rows(UPPER, f, work)
        _, q1, q2 = trace_rows(LOWER, f, work)
        return (m2, p2+q2+p1*q1+m1*(p1+q1), p1+q1)

    work = Work(None)
    for m in range(2, 15):
        a = 4**m
        shared = -9*a*(a-4)*(a-2)*(a-1)**2*(a+1)*(a+2)*(a*a-a+1)*(a*a+a+1)
        ordinary = six_multiple_words(m)
        for flip in (0, 1):
            rows = [coefficients(tuple(b ^ flip for b in word), work) for word in ordinary]
            differences = tuple(16*(v-w) for v, w in zip(*rows))
            expected = -3*a*(a-4)*(a-2)*(a-1)*(a+2) if flip else 0
            assert differences == (expected, shared, 0)
    return dict(variable='4**m', degree_bound=12, m_values=list(range(2, 15)), orientations=2)


def reachable_cycle(roots, modulus, work):
    states = tuple(frozenset((modular_root(word, modulus, work),)) for word in roots)
    seen, intersections = {}, []
    peak = stored = expansions = 0
    while states not in seen:
        seen[states] = len(seen)
        size = sum(map(len, states))
        stored += size
        peak = max(peak, size)
        # Charge comparison and lookup of every fixed-width matrix key as well as the transfer.
        work.charge(20*size+1)
        observed = [{trace_rows(MARK, matrix, work)[2] % modulus for matrix in side}
                    for side in states]
        intersections.append(len(observed[0] & observed[1]))
        expansions += 2*size
        states = tuple(frozenset(child for matrix in side
                                 for child in modular_children(matrix, modulus, work)) for side in states)
    start = seen[states]
    return dict(modulus=modulus, transient=start, period=len(seen)-start,
                initial_overlap=intersections[0], positive_depths_with_overlap=[
                    i for i in range(1, len(seen)) if intersections[i]],
                periodic_positions_with_overlap=[i for i in range(len(seen)-start) if intersections[start+i]],
                retained_matrix_references=stored, peak_frontier_matrices=peak, child_transitions=expansions,
                kernel_steps=work.steps)


def read_small_chart(roots, prime, work):
    charts = [quartic_polynomials(w, prime, work) for w in roots]
    residues = []
    x = 1
    while True:
        residues.append([sorted({evaluate_polynomial(poly, x, prime, work) for poly in root})
                         for root in charts])
        x = 5*x % prime
        if x == 1:
            break
    return dict(polynomials=charts, residues_in_depth_order=residues)


def check_literal_words():
    """Compare the predicted modular values with an independent, exact run-based trace."""
    roots = six_multiple_words(2)
    sample = tuple(map(int, '000000000101101011000010'))
    fields = ((roots[0], 31), (roots[1], 11), (sample, 229668251),
              (sample, 269089806001), (sample, 4710883168879506001))
    work = Work(None)
    checked = 0
    for root, prime in fields:
        polys = quartic_polynomials(root, prime, work)
        for depth in (1, 2, 3):
            for choices in product((0, 1), repeat=depth):
                word = root
                for bit in choices:
                    word = interleave(word, (bit, 1-bit, 1-bit, bit))
                value = quartic_at_two(marked_runs(word), work)
                expected = evaluate_polynomial(polys[choices[0]], pow(5, depth-1, prime), prime, work)
                assert expected == value % prime
                checked += 1
    return dict(word_field_checks=checked, largest_word_pairs=(len(sample)+1)*125)


def fixed_positive_prefix(roots):
    """Test the binary depth conditions for the same all-positive paths used modulo three."""
    work = Work(None)
    matrices = [fine_matrix(root, work) for root in roots]
    width = 2*len(roots[0])
    combined = (0, 0)
    classes = []
    for level in range(3):
        coeffs = [residue_coefficients(matrix, width, work) for matrix in matrices]
        bits, relative = possible_depths(*coeffs, width)
        combined = common_depth(combined, (bits, (level+relative) % (1 << bits)))
        assert combined is not None and combined[1] % 2 == 0
        classes.append(dict(prefix_levels=level, period_exponent=combined[0], residue=str(combined[1])))
        matrices = [child(matrix, child_blocks(matrix, work), 1, work) for matrix in matrices]
        width = 5*width+8
    return classes


def run():
    roots = six_multiple_words(2)
    work = Work(None)
    band = band_from_word(roots[0], 1, work)
    assert recover_pair_mark_band(band, work).representatives == tuple(sorted(roots))
    band_steps = work.steps
    direct = Work(None)
    chart = read_small_chart(roots, 31, direct)
    assert all(set(left).isdisjoint(right) for left, right in chart['residues_in_depth_order'])
    cycles = [reachable_cycle(roots, q, Work(None)) for q in (3, 9, 27, 81, 243, 729, 2187, 31)]
    full = Work(direct.steps)
    try:
        reachable_cycle(roots, 31, full)
        finished = True
    except _LimitReached:
        finished = False
    family = []
    for m in range(2, 7):
        words = six_multiple_words(m)
        if m % 5:
            values = read_small_chart(words, 31, Work(None))['residues_in_depth_order']
            family.append(dict(m_mod_five=m % 5, overlaps=[sorted(set(a) & set(b)) for a,b in values]))
    # Negative control has 12 root pairs and a different diagonal from the four-switch family.
    other = tuple(map(int, '00001011000'))
    near = interleave((0, 0), (0, 1, 1, 0))
    near = near[:2]+(1-near[2],)+near[3:]
    signed = []
    for word, signs, seed, shuffle in (
        (roots[0], (1,), 7307, True), (roots[1][::-1], (-1,), 8951, True),
        (six_multiple_words(3)[0], (-1, 1, -1, 1), 3561, False),
        (six_multiple_words(127)[1], (1, -1), 5077, False),
        (other, (1,), 7199, True), (near, (), 391, True),
    ):
        with patch('experiments.cnf_cubic_pair_mark_decoder._lifted_cycle_orbits', _previous_cycle_orbits):
            trial = ordered_trial(word, signs, seed, shuffle)
        with patch('experiments.cnf_cubic_pair_mark_decoder._lifted_cycle_orbits', partial(_previous_cycle_orbits, generic=True)):
            generic = ordered_trial(word, signs, seed, shuffle)
        trial['generic_composite_root_steps'] = generic['shared_cap']
        signed.append(trial)
    return dict(identity=integer_identities(), literal_words=check_literal_words(),
                positive_path_binary_classes=fixed_positive_prefix(roots),
                band_acquisition_and_routing_steps=band_steps,
                target_chart=chart, chart_kernel_steps=direct.steps, enumeration_at_chart_cap_finished=finished,
                enumeration_steps_before_cap=full.steps, full_state_cycles=cycles, four_switch_mod31=family,
                signed_cycles=signed)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run(), indent=2)+'\n')
