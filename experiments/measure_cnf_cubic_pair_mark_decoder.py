"""Measure BB-mark recovery on prime and prime-power cycles and its composite ambiguity."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from random import Random
from time import perf_counter

from .cnf_cubic_cross_components import Work, _LimitReached, _local_response
from .cnf_cubic_marked_decoder import SeedProbe, zero_slice
from .cnf_cubic_tile_algebra import trace_polynomial
from .cnf_cubic_tile_words import expand_trace
from .cnf_cubic_pair_mark_decoder import (
    _band_counts, _enumerate_orbits, _layer_from_table, decode_pair_measurements, next_layer_value, pair_letters, recover_pair_mark_band,
    recover_pair_mark_slice, reverse_complement,
)
from .measure_cnf_cubic_marked_decoder import raw_profile_case
from .measure_cnf_cubic_tile_words import matrix


def band_from_word(word, sign, work):
    """Independent forward calculation from oriented crossing counts using cyclic bit sets."""
    n = len(word)+1
    mask = (1 << n)-1
    upper = sum((1-bit) << i for i, bit in enumerate(word, 1))
    lower = upper ^ (mask-1)
    crossings = [((((lower << h) & mask) | (lower >> (n-h))) & upper).bit_count() for h in range(1, n)]
    ends = [1+b-a for a, b in zip(word, reversed(word))]
    out = []
    for j in range(n):
        even = crossings[j] if j < n-1 else 0
        if j:
            even += crossings[j-1]+ends[j-1]
        out.append(-4*sign*(n-int(j == 0)-even))
        if j < n-1:
            out.append(-4*sign*(2*crossings[j]+ends[j]))
    work.charge(20*n)
    return tuple(out)


def physical_band(table, n):
    return tuple(table.get((i, 4*n-2-i), 0) for i in range(1, 4*n-2, 2))


def layered_word(orientations):
    word = []
    for j in range(1, 5**len(orientations)):
        level = 0
        while j % 5 == 0:
            level += 1
            j //= 5
        sign = orientations[level]*(1 if j % 5 in (1, 4) else -1)
        word.append(int(sign < 0))
    return tuple(word)


def raw_cases():
    out = []
    for word, sign, seed, transpose, inverted in (
            ((0, 0), 1, 492, False, False), ((1, 0), -1, 135, True, True)):
        expected = min(word, reverse_complement(word))
        def verify_slice(coefficients, work):
            answer = recover_pair_mark_slice(coefficients, work)
            assert (answer.sign, answer.representatives) == (sign, (expected,))
        row = raw_profile_case(pair_letters(word), sign, seed, transpose, inverted, verify_slice)
        out.append(dict(row, suffix=word, orbit_size=len({word, reverse_complement(word)})))
    return out


def exhaustive(n):
    groups = {}
    for word in product((0, 1), repeat=n-1):
        representative = min(word, reverse_complement(word))
        band = band_from_word(word, 1, Work(None))
        groups.setdefault(band, set()).add(representative)
    largest = 0
    for band, expected in groups.items():
        answer = recover_pair_mark_band(band, Work(None))
        assert set(answer.representatives) == expected
        largest = max(largest, len(expected))
    return dict(n=n, words=1 << (n-1), bands=len(groups), orbits=sum(map(len, groups.values())),
                largest_orbits_per_band=largest)


def scaling():
    rng = Random(52347)
    out = []
    for n in (3, 5, 9, 17, 25, 27, 49, 81, 125, 257, 625, 1021):
        mixed = tuple(rng.randrange(2) for _ in range(n-1))
        half = mixed[:(n-1)//2]
        for style, word in (('mixed', mixed), ('palindrome', half+half[::-1]),
                            ('reverse-complement fixed', half+reverse_complement(half))):
            source, work = Work(None), Work(None)
            band = band_from_word(word, -1, source)
            start = perf_counter()
            answer = recover_pair_mark_band(band, work)
            assert answer.sign == -1 and min(word, reverse_complement(word)) in answer.representatives
            out.append(dict(n=n, style=style, band_entries=len(band), source_steps=source.steps,
                            recovery_steps=work.steps, candidate_orbits=len(answer.representatives),
                            seconds=perf_counter()-start))
    return out


def physical_cases():
    out = []
    rng = Random(8753)
    for n in (3, 5, 9, 17, 25, 27, 49):
        word = tuple(rng.randrange(2) for _ in range(n-1))
        for sign in (-1, 1):
            source, work = Work(None), Work(None)
            table = zero_slice(pair_letters(word), sign, source)
            assert physical_band(table, n) == band_from_word(word, sign, Work(None))
            answer = recover_pair_mark_slice(table, work)
            assert (sign, (min(word, reverse_complement(word)),)) == (answer.sign, answer.representatives)
            out.append(dict(n=n, sites=8*n, sign=sign, slice_entries=len(table), band_entries=2*n-1,
                            generate_steps=source.steps, recover_and_verify_steps=work.steps,
                            peak_single_transfer_table=work.peak_table))
    return out


def obstructions():
    out = []
    for layers in (1, 2, 3, 4):
        n = 5**layers
        words = [layered_word(s) for s in product((-1, 1), repeat=layers)]
        bands = {band_from_word(w, 1, Work(None)) for w in words}
        assert len(bands) == 1
        work = Work(None)
        answer = recover_pair_mark_band(bands.pop(), work)
        expected = {min(w, reverse_complement(w)) for w in words}
        assert set(answer.representatives) == expected
        # The integer site transfer at one point can certify distinct full profiles.
        traces = set()
        for w in expected:
            sites = tuple(x ^ letter for letter in pair_letters(w) for x in (2, 0, 3, 1))
            a, _, _, d = matrix(sites, (2, 3, 2))
            traces.add(a+d)
        row = dict(n=n, free_letters=n-1, indistinguishable_words=len(words), candidate_orbits=len(expected),
                   recovery_steps=work.steps, distinct_at_integer_point=len(traces),
                   distinct_next_layer_probes={str(sign): len({next_layer_value(w, sign, Work(None))
                                               for w in expected}) for sign in (-1, 1)})
        if n == 25:
            by_weight = {}
            for w in sorted(expected):
                table = zero_slice(pair_letters(w), 1, Work(None))
                found = recover_pair_mark_slice(table, Work(None))
                assert found.representatives == (w,)
                assert _layer_from_table(table, 4*n-4, Work(None)) == next_layer_value(w, 1, Work(None))
                by_weight[w] = table
            left, right = by_weight.values()
            differences = [(sum(key), key, left.get(key, 0), right.get(key, 0))
                           for key in left.keys() | right.keys() if left.get(key, 0) != right.get(key, 0)]
            top = max(x[0] for x in differences)
            _, key, a, b = min(x for x in differences if x[0] == top)
            row.update(representatives=sorted(expected), highest_distinguishing_degree=top,
                       distinguishing_index=key, weights=[a, b])
        out.append(row)
    return out


def composite_census(n):
    groups = {}
    for word in product((0, 1), repeat=n-1):
        if word <= reverse_complement(word):
            band = band_from_word(word, 1, Work(None))
            groups.setdefault(band, []).append(word)
    ambiguous = [ws for ws in groups.values() if len(ws) > 1]
    surviving = []
    for ws in ambiguous:
        by_probe = {}
        for word in ws:
            value = next_layer_value(word, 1, Work(None))
            by_probe.setdefault(value, []).append(word)
        surviving.extend(group for group in by_probe.values() if len(group) > 1)
    exact = []
    for group in surviving:
        by_formal = {}
        for word in group:
            polynomial = trace_polynomial(pair_letters(word), Work(None))[0]
            by_formal.setdefault(tuple(sorted(polynomial.items())), []).append(word)
        exact.extend(ws for ws in by_formal.values() if len(ws) > 1)
    return dict(n=n, words=1 << (n-1), bands=len(groups), ambiguous_bands=len(ambiguous),
                largest_orbits=max(map(len, groups.values())), ambiguous_after_probe=len(surviving),
                first_ambiguity=ambiguous[0][:2] if ambiguous else None,
                first_survivors=surviving[0][:2] if surviving else None,
                full_collision_classes=exact, full_profiles=sum(map(len, groups.values()))-
                sum(len(ws)-1 for ws in exact))


def three_traces(word):
    a, b, c, e = 1, 0, 0, 1
    for bit in word:
        if bit:
            a, b, c, e = 4*a+3*b, b, 4*c+3*e, e
        else:
            a, b, c, e = 4*a, 3*a+b, 4*c, 3*c+e
    return 4*a+6*(b+c)+10*e, 4*a+2*(b+c)+2*e, a+e


def separate_query():
    rng = Random(52349)
    rows = []
    for length in (4, 11, 24, 124, 624, 2048, 4096):
        w = tuple(rng.randrange(2) for _ in range(length))
        values = three_traces(w)
        work = Work(None)
        assert decode_pair_measurements(length, *values, work) == min(w, reverse_complement(w))
        rows.append(dict(length=length, input_bits=[v.bit_length() for v in values], inverse_steps=work.steps))
    return rows


def collision_family():
    words = [tuple(map(int, bits)) for bits in ('01001110000', '01111011100')]
    assert words[0] not in (words[1], reverse_complement(words[1]))
    a, b = map(pair_letters, words)
    variants = {u[j:]+u[:j] for u in (a, a[::-1], tuple(1-v for v in a), tuple(1-v for v in a[::-1]))
                for j in range(len(a))}
    assert b not in variants
    original = trace_polynomial(a, Work(None))[0]
    assert original == trace_polynomial(b, Work(None))[0]
    checks = []
    for multiplier in (1, 3, 5, 9):
        h = multiplier//2
        expanded = [(0,)*h+tuple(x for v in w for x in (v,)*multiplier)+(1,)*h for w in words]
        assert expanded[0] not in (expanded[1], reverse_complement(expanded[1]))
        left, right = (trace_polynomial(pair_letters(w), Work(None))[0] for w in expanded)
        assert left == right
        checks.append(dict(multiplier=multiplier, n=12*multiplier, equal_formal_terms=len(left)))
    slices = []
    for sign in (-1, 1):
        table = zero_slice(a, sign, Work(None))
        assert table == zero_slice(b, sign, Work(None))
        physical, radix, _ = expand_trace(original, len(a), sign, Work(None))
        seam = int(sign < 0)
        direct = Work(None)
        transfers = []
        for letters in (a, b):
            sites = tuple(site ^ t for t in letters for site in (2, seam, 3, 1 ^ seam))
            transfers.append(_local_response(True, sites, radix, direct))
        assert transfers[0] == transfers[1]
        assert physical == {key: v for key, v in transfers[0].items()
                            if max(divmod(key//radix**2, radix)) <= len(a)}
        work = Work(None)
        answer = recover_pair_mark_slice(table, work)
        assert answer.representatives == tuple(words)
        extra = []
        for word in words:
            plus, minus, clean = three_traces(word)
            inverse, source = Work(None), Work(None)
            unmarked = zero_slice(pair_letters(word)[2:], sign, source)
            construction = source.steps
            observed = SeedProbe(18, 2, 5).slice(unmarked, 2*len(word), sign, 5**(2*len(word)+3), source)
            assert observed == clean
            known = recover_pair_mark_slice(table, inverse, suffix_trace=observed)
            assert known.representatives == (word,)
            extra.append(dict(plus=plus, minus=minus, clean=clean, recovery_and_verification_steps=inverse.steps,
                              extra_slice_steps=construction, extra_evaluation_steps=source.steps-construction))
        assert extra[0]['plus'] == extra[1]['plus'] and extra[0]['minus'] == extra[1]['minus']
        assert extra[0]['clean'] != extra[1]['clean']
        slices.append(dict(sign=sign, entries=len(table), full_profile_entries=len(transfers[0]),
                           both_independent_full_transfers_steps=direct.steps, representatives=answer.representatives,
                           recovery_and_verification_steps=work.steps, with_extra_query=extra))
    return dict(suffixes=words, coefficients=[[i, j, c] for (i, j), c in sorted(original.items())],
                inflation=checks, physical_slices=slices)


def verification_budget():
    words = sorted({min(w, reverse_complement(w)) for w in
                   (layered_word(s) for s in product((-1, 1), repeat=2))})
    rows = []
    for target in words:
        table = zero_slice(pair_letters(target), 1, Work(None))
        filtered = Work(None)
        assert recover_pair_mark_slice(table, filtered).representatives == (target,)
        # Replay the same validation, band inversion and table comparisons, replacing the
        # next-layer probe by exact regeneration of every candidate. Both return all orbits.
        probe = Work(None)
        _layer_from_table(table, 96, probe)
        for word in words:
            next_layer_value(word, 1, probe)
        other, = (w for w in words if w != target)
        extra = Work(None)
        wrong = zero_slice(pair_letters(other), 1, extra)
        assert wrong != table
        extra.charge(len(wrong)+len(table))
        direct = filtered.steps-probe.steps+extra.steps
        rows.append(dict(filtered_steps=filtered.steps, verify_all_steps=direct, target=target,
                         common_cap=filtered.steps, direct_fits=direct <= filtered.steps))
    return rows


def skew_baseline(band, work):
    """Enumerate only sign choices still free after reading the same skew, with orbit reduction."""
    n = (len(band)+1)//2
    work.charge(len(band))
    _, skew, crossings = _band_counts(band, n, work)
    return _enumerate_orbits(skew, crossings, work)


def budgets():
    out = []
    cap = 300_000
    rng = Random(825)
    for n in (5, 17, 25, 41, 81):
        half = tuple(rng.randrange(2) for _ in range(n//2))
        for style, word in (('palindrome', half+half[::-1]), ('fixed', half+reverse_complement(half))):
            band = band_from_word(word, 1, Work(None))
            row = dict(n=n, style=style)
            for name, run in (('cyclotomic', recover_pair_mark_band), ('skew_enumeration', skew_baseline)):
                work = Work(cap)
                try:
                    result = run(band, work)
                    actual = result.representatives if name == 'cyclotomic' else result
                    assert min(word, reverse_complement(word)) in actual
                    row[name] = dict(complete=True, steps=work.steps, orbits=len(actual))
                except _LimitReached:
                    row[name] = dict(complete=False, steps=work.steps)
            out.append(row)
    return dict(cap_from_supplied_band=cap, cases=out)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    result = dict(raw=raw_cases(), census=[exhaustive(n) for n in (3, 5, 7, 9, 11, 13)],
                  scaling=scaling(), physical=physical_cases(), obstructions=obstructions(), budgets=budgets(),
                  verification_budget=verification_budget(), collisions=collision_family(), extra_query=separate_query(),
                  composite_census=[composite_census(n) for n in (2, 4, 6, 8, 10, 12, 14, 15, 16, 18)])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
