"""Verify ordered recovery with a marked base and one oriented continuation query."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_marked_decoder import SeedProbe, zero_slice
from .cnf_cubic_pair_mark_decoder import (
    OrderedPairSuffix, _pair_slice_band, append_pair, decode_pair_continuation, pair_letters,
    recover_ordered_pair_mark_slice, recover_pair_mark_band, reverse_complement, six_multiple_words,
)
from .cnf_cubic_tile_algebra import trace_polynomial
from .measure_cnf_cubic_marked_decoder import raw_profile_case
from .measure_cnf_cubic_pair_mark_decoder import band_from_word, layered_word, skew_baseline, three_traces


def continuation_from_table(table, extended_length, sign, work):
    # The mark is one additional pair.
    return SeedProbe(18, 2, 5).slice(table, 2*(extended_length+1), sign, 5**(2*extended_length+3), work)


def scalar_trials():
    rows = []
    rng = Random(93482)
    for length in (*range(16), 32, 128, 512, 2048, 4096):
        source, inverse = Work(None), Work(None)
        examples = product((0, 1), repeat=length) if length < 16 else (
            (0,)*length, (1,)*length, (0, 1)*(length//2), tuple(rng.randrange(2) for _ in range(length)))
        count = 0
        max_bits = 0
        pad = (1, 0, 1, 0) if length % 2 else (0,)
        for w in examples:
            plus, minus, _ = three_traces(w)
            continued = three_traces(w+pad)[0]
            source.charge(6*(2*length+len(pad))+22)  # two independent generator walks and terminal traces
            assert decode_pair_continuation(length, plus, minus, continued, inverse, continuation=pad) == w
            max_bits = max(max_bits, *(v.bit_length() for v in (plus, minus, continued)))
            count += 1
        rows.append(dict(length=length, continuation=pad, words_checked=count, largest_scalar_bits=max_bits,
                         forward_steps_per_word=source.steps//count, inverse_steps_per_word=inverse.steps//count))
    return rows


def band_baseline(table, continued, work, pad):
    """Use the cheaper diagonal to list orbits, then filter orientations before regenerating."""
    parsed = _pair_slice_band(table, work)
    if parsed is None:
        return None
    _, band = parsed
    orbits = recover_pair_mark_band(band, work)
    if orbits is None:
        return None
    matrix = (1, 0, 0, 1)
    for bit in pad:
        work.charge(7)
        matrix = append_pair(matrix, bit)
    p, q, r, s = matrix
    alpha, beta, gamma, delta = 4*p+6*q, 6*p+10*q, 4*r+6*s, 6*r+10*s
    work.charge(12)
    for representative in orbits.representatives:
        mate = reverse_complement(representative)
        work.charge(len(mate))
        for word in ((representative,) if mate == representative else (representative, mate)):
            matrix = (1, 0, 0, 1)
            for bit in word:
                work.charge(6)
                matrix = append_pair(matrix, bit)
            a, b, c, e = matrix
            work.charge(8)
            if alpha*a+gamma*b+beta*c+delta*e != continued:
                continue
            generated = zero_slice(pair_letters(word), orbits.sign, work)
            work.charge(len(table)+len(generated))
            if generated == table:
                return OrderedPairSuffix(orbits.sign, word)
    return None


def physical_trials():
    rng = Random(46791)
    rows = []
    collision = tuple(map(int, '01001110000'))
    half = tuple(rng.randrange(2) for _ in range(17))
    for name, word in (('one pair', (1,)), ('collision', collision), ('collision mate', reverse_complement(collision)),
                       ('prime-power diagonal', layered_word((1, -1))),
                       ('composite palindrome', half+(0,)+half[::-1]),
                       ('mixed', tuple(rng.randrange(2) for _ in range(48)))):
        pad = (1, 1, 0, 1) if name == 'mixed' else (0,)
        for sign in (-1, 1):
            source = Work(None)
            base = zero_slice(pair_letters(word), sign, source)
            base_steps = source.steps
            extended = zero_slice(pair_letters(word+pad), sign, source)
            query_steps = source.steps-base_steps
            supplied = continuation_from_table(extended, len(word)+len(pad), sign, source)
            assert supplied == three_traces(word+pad)[0]
            fast, baseline = Work(None), Work(None)
            result = recover_ordered_pair_mark_slice(base, supplied, fast, continuation=pad)
            assert result == OrderedPairSuffix(sign, word) == band_baseline(base, supplied, baseline, pad)
            rows.append(dict(family=name, suffix=''.join(map(str, word)), sign=sign,
                             base_entries=len(base), extended_entries=len(extended), continuation=pad, continued_plus=supplied,
                             generate_base=base_steps, generate_extension=query_steps,
                             evaluate_extension=source.steps-base_steps-query_steps,
                             direct_inverse_and_check=fast.steps, band_baseline_and_check=baseline.steps,
                             common_budget=source.steps+fast.steps,
                             baseline_total=source.steps+baseline.steps))
    return rows


def raw_trials():
    # The ordered orientation lives in the relation between the two experiments.
    # Acquire each member independently with different variable and row orders.
    rows = []
    for word, sign, seed in (((0,), 1, 93), ((1,), -1, 137)):
        def read_extension(table, work):
            nonlocal continued
            continued = continuation_from_table(table, len(word)+1, sign, work)

        def decode_base(table, work):
            result = recover_ordered_pair_mark_slice(table, continued, work)
            assert result == OrderedPairSuffix(sign, word)

        continued = None
        extended = raw_profile_case(pair_letters(word+(0,)), sign, seed, True, True, read_extension)
        base = raw_profile_case(pair_letters(word), sign, seed+1, False, False, decode_base)
        rows.append(dict(word=word, base=base, extension=extended, continued_plus=continued))
    return rows


def six_multiple_certificate():
    rows = []
    for m in range(1, 8):
        u, v = six_multiple_words(m)
        assert u != v and (u == reverse_complement(v)) == (m == 1)
        meter = Work(None)
        left, right = (trace_polynomial(pair_letters(w), meter)[0] for w in (u, v))
        meter.charge(len(left)+len(right))
        assert left == right
        rows.append(dict(m=m, n=6*m, formal_terms=len(left), formal_build_and_comparison_steps=meter.steps))
    return rows


def four_switch_trials():
    rows = []
    for m in (2, 3, 6, 12, 42, 105, 210, 512, 2048):
        for flip in (0, 1):
            words = [tuple(bit ^ flip for bit in w) for w in six_multiple_words(m)]
            expected = tuple(sorted(min(w, reverse_complement(w)) for w in words))
            sign = 1-2*flip
            source, inverse = Work(None), Work(65*6*m)
            band = band_from_word(words[0], sign, source)
            result = recover_pair_mark_band(band, inverse)
            assert (result.sign, result.representatives) == (sign, expected)
            baseline = Work(inverse.limit)
            try:
                completed = skew_baseline(band, baseline) == expected
            except _LimitReached:
                completed = False
            rows.append(dict(n=6*m, flip=flip, sign=sign, source_packed_integer_steps=source.steps,
                             band_entries=len(band), inverse_steps=inverse.steps, cap=inverse.limit,
                             skew_enumeration_complete=completed, skew_enumeration_steps=baseline.steps))
    return rows


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    result = dict(raw=raw_trials(), physical=physical_trials(), scalar=scalar_trials(),
                  six_multiple_certificate=six_multiple_certificate(), four_switch=four_switch_trials())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')
