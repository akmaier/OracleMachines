"""Price and independently verify the one-observation inverse of a balanced five-copy layout."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random

from .cnf_cubic_complementary_lags import recover_sparse_quartics
from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_moment import expand_orientations
from .cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, _quartic_roots, _root_quartic_orbits, band_from_word, recover_pair_mark_cycle,
    recover_pair_mark_quartic, reverse_complement,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_at_two, quartic_from_cycle
from .cnf_cubic_quartic_inverse import band_parameters, lift_offset
from .measure_cnf_cubic_complementary_lags import baseline, expand, graph_observation
from .measure_cnf_cubic_pair_interleavings import interleave


def physical_measurements(word, seam, work):
    band = band_from_word(word, seam, work)
    work.charge(3*(len(word)+1))
    return band, quartic_at_two(marked_runs(word), work)


def census(last):
    rows = []
    for m in range(2, last+1):
        digest = sha256()
        for parent in product((0, 1), repeat=m-1):
            work = Work(None)
            word = expand_orientations((1,), work, root=parent)
            seam = (-1)**sum(parent)
            band, value = physical_measurements(word, seam, work)
            answer = recover_pair_mark_quartic(band, value, work)
            canonical = min(word, reverse_complement(word))
            assert (answer.sign, answer.representatives) == (seam, (canonical,))
            digest.update(bytes(parent)+b'|'+bytes(canonical)+b'\n')
        rows.append(dict(parent_pairs=m, positive_separator_representatives=1 << (m-1),
                         result_sha256=digest.hexdigest()))
    return rows


def carry_widths(word, value):
    """Audit the carry and the numerator entering the decoder's centered reduction."""
    m = (len(word)+1)//5
    parent = word[:m-1]
    work = Work(None)
    _, skew, crossings = _checked_band_counts(band_from_word(parent, 1, work), work)
    quadratic, s = band_parameters(skew, crossings, work)
    D = 4**m
    x = D//4
    phi = (D**5-1)//(D-1)
    f = sum(3*(1-bit) << (2*i) for i, bit in enumerate(parent))
    g = sum(3*bit << (2*i) for i, bit in enumerate(reversed(parent)))
    y0 = (x*(quadratic-2*s-1)) % (D-1)
    carry, remainder = divmod(f*g-y0, D-1)
    assert not remainder and 0 <= carry < D//16 and f+g == s
    A = -9*(D+1)*(2*D*D+D+2)
    numerator = 2*((phi+1)//3)*(value-lift_offset(D, quadratic, s)+A*y0)
    return dict(carry_bits=carry.bit_length(), cyclotomic_modulus_bits=phi.bit_length(),
                centered_reduction_numerator_bits=numerator.bit_length())


def trial(label, parent, signs, seam):
    construction, source = Work(None), Work(None)
    word = expand_orientations(signs, construction, root=parent)
    band, value = physical_measurements(word, seam, source)
    direct = Work(None)
    answer = recover_pair_mark_quartic(band, value, direct)
    assert (answer.sign, answer.representatives) == (seam, (min(word, reverse_complement(word)),))
    # Previous inverse on exactly the same outer band and scalar, including root recognition.
    previous = Work(direct.steps)
    try:
        roots, depth = _quartic_roots(band, previous)
        assert _root_quartic_orbits(roots, depth, value, previous) == answer
        finished = True
    except _LimitReached:
        finished = False
    return dict(case=label, starting_pairs=len(parent)+1, depth=len(signs), signs=list(signs),
                child_pairs=len(word)+1, input_band_entries=len(band), quartic_bits=value.bit_length(),
                construction_steps=construction.steps, observation_steps=source.steps, decoder_steps=direct.steps,
                previous_steps=previous.steps, previous_finished_at_same_cap=finished,
                carry_widths=carry_widths(word, value))


def sparse_trial(mask, parent, sign):
    row = trial(f'spacing two, coarse mask {mask}', parent, (sign,), sign)
    source, direct = Work(None), Work(None)
    band, quartic = physical_measurements(parent, sign, source)
    child = expand_orientations((sign,), source, root=parent)
    source.charge(3*(len(child)+1))
    value = quartic_at_two(marked_runs(child), source)
    result = recover_sparse_quartics(band, quartic, value, direct)
    expected = tuple((mask >> j) & 1 for j in range(1, 23))
    assert (result.status, result.spacing, result.word, result.lift_signs) == ('verified', 2, expected, (sign,))
    budget = Work(direct.steps)
    try:
        w, signs, _ = baseline(band, quartic, value, 'inner inverse', budget)
        assert (w, signs) == (expected, (sign,))
        finished = True
    except _LimitReached:
        finished = False
    row['original_sparse_protocol'] = dict(observation_and_lift_steps=source.steps, decoder_steps=direct.steps,
                                           inner_inverse_steps=budget.steps, inner_inverse_finished_at_same_cap=finished)
    return row


def controls():
    parents = [tuple(map(int, w)) for w in ('01001110000', '01111011100')]
    work = Work(None)
    base = [physical_measurements(w, 1, work) for w in parents]
    assert base[0] == base[1]
    matches = recover_pair_mark_quartic(*base[0], work)
    assert len(matches.representatives) == 2
    lifted = [physical_measurements(expand_orientations((s,), work, root=w), 1, work)
              for w in parents for s in (1, -1)]
    assert len({band for band, _ in lifted}) == 1 and len({v for _, v in lifted}) == 4
    other_orders = {}
    for pattern in ('0011', '0101', '1010', '1100'):
        separators = tuple(map(int, pattern))
        values = [physical_measurements(interleave(parent, separators), 1, work) for parent in parents]
        assert values[0][0] == values[1][0] and values[0][1] != values[1][1]
        other_orders[pattern] = [v for _, v in values]
    graph_rows = []
    for parent, first, seed, inverted in ((parents[0], 1, 3591, False), (parents[1], -1, 32851, True)):
        word = expand_orientations((first,), work, root=parent)
        cycle = graph_observation(word, seed, inverted)
        acquisition, decoder, raw = Work(None), Work(None), Work(None)
        band = band_from_cycle(cycle, acquisition)
        seam = 1 if sum(band) < 0 else -1
        value = quartic_from_cycle(cycle, seam, acquisition)
        reference = physical_measurements(word, seam, work)
        assert tuple(band) == reference[0] and value == reference[1]
        answer = recover_pair_mark_quartic(band, value, decoder)
        assert answer == recover_pair_mark_cycle(cycle, raw)
        assert answer.representatives == (min(word, reverse_complement(word)),)
        graph_rows.append(dict(seed=seed, inverted=inverted, vertices=len(cycle), adjacency_bits=len(cycle)**2,
                               phase_bits=len(cycle), signed_site_measurement_steps=acquisition.steps,
                               scalar_decoder_steps=decoder.steps, direct_signed_site_steps=raw.steps))
    return dict(primitive_words=[''.join(map(str, w)) for w in parents], common_parent_quartic=base[0][1],
                lifted_quartics=[value for _, value in lifted], same_parent_band=True,
                same_child_band=True, other_separator_quartics=other_orders, independently_shuffled_graphs=graph_rows)


def build(last):
    trials = []
    for a, b in ((2470130, 3207770), (5180836, 5918476)):
        group = [expand(tuple((mask >> j) & 1 for j in range(1, 23)), 2) for mask in (a, b)]
        assert band_from_word(group[0], 1, Work(None)) == band_from_word(group[1], 1, Work(None))
        for mask, w in zip((a, b), group):
            for sign in (1, -1):
                trials.append(sparse_trial(mask, w, sign))
    for m in (32, 128, 512, 2048):
        rng = Random(5230+m)
        half = tuple(rng.randrange(2) for _ in range(m//2-1))
        w = half+(1,)+half[::-1]
        trials.append(trial('dense mirrored parent', w, (-1,), 1))
    root = tuple(map(int, '01001110000'))
    for depth in (1, 2, 3, 4):
        trials.append(trial('growing depth, fixed starting root', root, (1, -1, -1, 1)[:depth], -1))
    return dict(census=census(last), trials=trials, controls=controls())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--max-pairs', type=int, default=14)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(args.max_pairs), indent=2)+'\n')
