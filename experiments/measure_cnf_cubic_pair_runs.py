"""Verify run inventories, primitive inflation fibers and the signed interval decoder."""
from argparse import ArgumentParser
from math import factorial
import json
from pathlib import Path
from random import Random
from time import perf_counter

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_marked_decoder import zero_slice
from .cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_band, recover_pair_mark_slice, reverse_complement,
)
from .cnf_cubic_pair_run_lengths import inflate_suffix, marked_runs, primitive_suffix, suffix_from_runs
from .cnf_cubic_pair_runs import formal_from_pair_slice, recover_run_inventory, recover_signed_run_profile
from .cnf_cubic_tile_algebra import trace_polynomial
from .measure_cnf_cubic_marked_decoder import raw_profile_case
from .measure_cnf_cubic_pair_fibers import scan_seed_diagonal
from .measure_cnf_cubic_pair_mark_decoder import band_from_word, physical_band, skew_baseline, three_traces


def separated_runs(count, rng):
    # Greedy short pair-sum-distinct lengths. An even translation isolates all pairs
    # from other subset sizes without changing pair-sum uniqueness or parity.
    lengths = [1, 3]
    sums = {4}
    k = 2
    while len(lengths) < count:
        proposed = {k+i for i in lengths}
        if not sums.intersection(proposed):
            sums.update(proposed)
            lengths.append(k)
        k += 2
    shift = 2*max(lengths)
    inside = lengths[2:]
    rng.shuffle(inside)
    return tuple(i+shift for i in (lengths[0], *inside, lengths[1]))


def band_trials():
    rows = []
    rng = Random(788160)
    for count in (4, 6, 8, 12, 16, 20, 24, 32):
        word = suffix_from_runs(separated_runs(count, rng))
        n = len(word)+1
        sign = (-1)**(count//2)
        source = Work(None)
        start = perf_counter()
        band = band_from_word(word, sign, source)
        encoded = perf_counter()
        cap = 80*n
        inverse, old = Work(cap), Work(cap)
        result = recover_pair_mark_band(band, inverse)
        assert (result.sign, result.representatives) == (sign, (min(word, reverse_complement(word)),))
        try:
            baseline = skew_baseline(band, old)
            assert baseline == result.representatives
            completed = True
        except _LimitReached:
            completed = False
        rows.append(dict(runs=count, pairs=n, sign=sign, inventory_orders=factorial(count-2),
                         band_entries=len(band), source_packed_steps=source.steps, generate_seconds=encoded-start,
                         cap=cap, inverse_steps=inverse.steps, skew_completed=completed, skew_steps=old.steps))
    return rows


def check_seed(word, work, compress):
    work.charge(6*len(word)+3)
    scale, root = primitive_suffix(word) if compress else (1, word)
    targets = three_traces(root)[:2]
    base = min(root, reverse_complement(root))
    stored = None
    matches = []
    work.charge(9*len(root)+12)
    def check(candidate):
        nonlocal stored
        work.charge(9*len(candidate)+12)
        key = min(candidate, reverse_complement(candidate))
        if key != base:
            if three_traces(candidate)[:2] != targets:
                return
            if stored is None:
                stored = trace_polynomial(pair_letters(base), work)[0]
            actual = trace_polynomial(pair_letters(candidate), work)[0]
            work.charge(len(actual)+len(stored))
            if actual != stored:
                return
        work.charge(2*len(word))
        matches.append(inflate_suffix(key, scale))
    scan_seed_diagonal(root, work, check)
    return sorted(matches)


def inflation_trials():
    saved = Path(__file__).parent/'results/cnf-cubic-pair-continuation/census.json'
    rows = []
    for data in json.loads(saved.read_text()):
        if data['n'] not in (24, 27):
            continue
        for i, pair in enumerate(data['collision_classes']):
            primitive = [tuple(map(int, bits)) for bits in pair]
            for scale in ((1, 3, 5, 33, 101) if i == 0 else (3,)):
                expected = sorted(inflate_suffix(w, scale) for w in primitive)
                word = reverse_complement(expected[-1])
                fast = Work(None)
                assert check_seed(word, fast, True) == expected
                cap = fast.steps
                old = Work(cap)
                try:
                    assert check_seed(word, old, False) == expected
                    completed = True
                except _LimitReached:
                    completed = False
                rows.append(dict(base=data['n'], index=i, scale=scale, pairs=len(word)+1, orbits=len(expected),
                                 cap=cap, compressed_steps=fast.steps, direct_steps=old.steps, direct_complete=completed))
    return rows


def physical_trials():
    rows = []
    for name, word in (('pure runs', suffix_from_runs((7,)+(6,)*10+(1,))),
                       ('separated lengths', suffix_from_runs((15, 20, 14, 17))),
                       ('full collision', tuple(map(int, '01001110000'))),
                       ('mixed prime', tuple(map(int, '110001000100100101')))):
        for sign in (-1, 1):
            source, inverse, plain, translation = (Work(None) for _ in range(4))
            table = zero_slice(pair_letters(word), sign, source)
            n, observed_sign, terms = formal_from_pair_slice(table, translation)
            assert observed_sign == sign and n == len(word)+1
            assert terms == trace_polynomial(pair_letters(word), Work(None))[0]
            inventory = recover_run_inventory(terms, n, Work(None))
            assert sorted(inventory.odd+inventory.even) == sorted(marked_runs(word))
            answer = recover_signed_run_profile(table, inverse)
            assert min(word, reverse_complement(word)) in answer.representatives
            plain.limit = inverse.steps
            try:
                assert recover_pair_mark_slice(table, plain) == answer
                completed = True
            except _LimitReached:
                completed = False
            # Grant the diagonal route the same formal chart, so it too can
            # check sparse formal equality instead of regenerating a physical table.
            shared = Work(None)
            band = physical_band(table, n)  # already read during the translation
            band_answer = recover_pair_mark_band(band, shared)
            checked = []
            for candidate in band_answer.representatives:
                other = trace_polynomial(pair_letters(candidate), shared)[0]
                shared.charge(len(other)+len(terms))
                if other == terms:
                    checked.append(candidate)
            assert tuple(checked) == answer.representatives
            rows.append(dict(name=name, n=n, sign=sign, signed_entries=len(table), formal_entries=len(terms),
                             inventory=[inventory.odd, inventory.even], candidates=inventory.candidate_orbits,
                             orbits=len(answer.representatives), generate_steps=source.steps,
                             translation_steps=translation.steps, inverse_and_check_steps=inverse.steps,
                             existing_complete=completed, existing_steps=plain.steps,
                             diagonal_with_formal_verification=translation.steps+shared.steps))
    return rows


def raw_trials():
    rows = []
    for word, sign, seed, transposed, inverted in (((0, 0), 1, 91, False, False), ((1, 0), -1, 383, True, True)):
        def verify(table, work):
            result = recover_signed_run_profile(table, work)
            assert (result.sign, result.representatives) == (sign, (min(word, reverse_complement(word)),))
        rows.append(raw_profile_case(pair_letters(word), sign, seed, transposed, inverted, verify))
    return rows


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    result = dict(raw=raw_trials(), physical=physical_trials(), bands=band_trials(), inflation=inflation_trials())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')
