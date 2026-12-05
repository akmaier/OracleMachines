"""Audit all sixteen five-copy separators, with complete small fibers and matched decoding budgets."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, _five_copy_chart, _orbits_from_counts, band_from_word, recover_pair_mark_band, recover_pair_mark_cycle,
    recover_pair_mark_quartic, recover_pair_mark_repetition_band, reverse_complement,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import band_from_cycle, quartic_at_two, quartic_from_cycle
from .cnf_cubic_quartic_inverse import CARRY_COFACTORS
from .measure_cnf_cubic_complementary_lags import graph_observation
from .measure_cnf_cubic_pair_interleavings import interleave

PATTERNS = tuple(product((0, 1), repeat=4))


def scalar(word, work):
    work.charge(3*(len(word)+1))
    return quartic_at_two(marked_runs(word), work)


def census(m, outsiders=False):
    bands = defaultdict(set)
    digest = sha256()
    observed = {}
    work = Work(None)
    for parent in product((0, 1), repeat=m-1):
        for sep in PATTERNS:
            word = interleave(parent, sep)
            canonical = min(word, reverse_complement(word))
            band = band_from_word(word, 1, work)
            value = scalar(word, work)
            answer = recover_pair_mark_quartic(band, value, work)
            assert answer.representatives == (canonical,)
            bands[band].add(canonical)
            key = (band, value)
            assert observed.setdefault(key, canonical) == canonical
            digest.update(bytes(parent)+bytes(sep)+bytes(canonical)+b'\n')
    fixed = 1 << (m//2) if m % 2 else 0
    assert len(observed) == ((16 << (m-1))+4*fixed)//2
    for band, words in bands.items():
        assert set(recover_pair_mark_band(band, work).representatives) == words
    if outsiders:
        for word in product((0, 1), repeat=5*m-1):
            if word > reverse_complement(word):
                continue
            band = band_from_word(word, 1, work)
            if band in bands:
                assert word in bands[band]
    return dict(parent_pairs=m, labeled_cases=16 << (m-1), signed_bands=len(bands), distinct_orbits=len(observed),
                all_child_words_covered=(1 << (5*m-1)) if outsiders else None, result_sha256=digest.hexdigest())


def chart_search(band, value, work):
    """Same outer recognizer and uniqueness promise. Search canonical parent orbits until a match."""
    counts = _checked_band_counts(band, work)
    chart = _five_copy_chart(*counts, work)
    if chart.unique_child:
        assert scalar(chart.unique_child, work) == value
        return chart.unique_child, 1
    parents = recover_pair_mark_band(chart.parent_band, work).representatives
    patterns = ((0, 1, 1, 0), (1, 0, 0, 1)) if chart.separator == (0, 1, 1, 0) else (chart.separator,)
    tried = 0
    for parent in parents:
        for sep in patterns:
            tried += 1
            w = interleave(parent, sep)
            work.charge(len(w))
            if scalar(w, work) == value:
                work.charge(3*len(w))
                return min(w, reverse_complement(w)), tried
    raise AssertionError('missing orbit')


def band_only_trial(band, expected):
    direct = Work(None)
    assert recover_pair_mark_band(band, direct).representatives == (expected,)
    before = Work(direct.steps)
    try:
        counts = _checked_band_counts(band, before)
        answer = _orbits_from_counts(band, counts, before, fivefold=False)
        assert answer.representatives == (expected,)
        completed = True
    except _LimitReached:
        completed = False
    return dict(band_only_steps=direct.steps, previous_band_steps=before.steps, previous_band_completed=completed)


def cofactor_certificates():
    rows = []
    for sep, h in CARRY_COFACTORS.items():
        e = 1-2*sep[0]
        grouped = sep[0] == sep[1]
        a = 3 if grouped else -1
        b = [-6, (-3*(a+2)+e)//2, -3+e*grouped, (3*(a-2)+e)//2]
        # D**5=1 and D**4=-1-D-D**2-D**3 in the fifth cyclotomic ring.
        terms = [0]*5
        for i, x in enumerate(b):
            for j, y in enumerate(h):
                terms[(i+j) % 5] += x*y
        remainder = [v-terms[-1] for v in terms[:4]]
        assert remainder == [31, 0, 0, 0]
        rows.append(dict(separator=''.join(map(str, sep)), factor=b, cofactor=list(h), product=remainder))
    return rows


def trial(label, parent, orders):
    word = parent
    construction = Work(None)
    for sep in orders:
        word = interleave(word, sep)
        construction.charge(len(word))
    source, decoder = Work(None), Work(None)
    band = band_from_word(word, -1, source)
    value = scalar(word, source)
    answer = recover_pair_mark_quartic(band, value, decoder)
    assert answer.representatives == (min(word, reverse_complement(word)),)
    capped = Work(decoder.steps)
    try:
        w, visited = chart_search(band, value, capped)
        assert w == answer.representatives[0]
        completed = True
    except _LimitReached:
        completed, visited = False, None
    row = dict(case=label, starting_pairs=len(parent)+1, depth=len(orders), child_pairs=len(word)+1,
                separator_chain=[''.join(map(str, sep)) for sep in orders], scalar_bits=value.bit_length(),
                construction_steps=construction.steps, acquisition_steps=source.steps, decoder_steps=decoder.steps,
                search_steps=capped.steps, search_completed=completed, search_candidates=visited)
    if sum(orders[-1]) != 2:
        row.update(band_only_trial(band, answer.representatives[0]))
    return row


def graph_trials():
    parent = tuple(map(int, '01001110000'))
    rows = []
    for pattern, seed, inverted in (('1100', 1751, True), ('0101', 707, False), ('1110', 2135, True)):
        w = interleave(parent, tuple(map(int, pattern)))
        cycle = graph_observation(w, seed, inverted)
        acquisition, decoder, raw = Work(None), Work(None), Work(None)
        band = band_from_cycle(cycle, acquisition)
        seam = 1 if sum(band) < 0 else -1
        value = quartic_from_cycle(cycle, seam, acquisition)
        assert tuple(band) == band_from_word(w, seam, Work(None)) and value == scalar(w, Work(None))
        answer = recover_pair_mark_quartic(band, value, decoder)
        assert answer == recover_pair_mark_cycle(cycle, raw)
        assert answer.representatives == (min(w, reverse_complement(w)),)
        rows.append(dict(separator=pattern, shuffled_seed=seed, inverted=inverted, vertices=len(cycle),
                         adjacency_bits=len(cycle)**2, phase_bits=len(cycle), acquisition_steps=acquisition.steps,
                         decoder_steps=decoder.steps, direct_from_signed_sites=raw.steps))
    return rows


def repetition_census(limit):
    """Compare every successful hidden-count certificate with its complete band fiber."""
    work = Work(None)
    words = bands = certificates = 0
    for n in range(4, limit+1):
        if not any(n % q == 0 for q in range(2, n//2+1)):
            continue
        fibers = defaultdict(set)
        for word in product((0, 1), repeat=n-1):
            if word <= reverse_complement(word):
                fibers[band_from_word(word, 1, work)].add(word)
        for band, exact in fibers.items():
            answer = recover_pair_mark_repetition_band(band, work)
            if answer is not None:
                assert len(exact) == 1 and set(answer.representatives) == exact
                certificates += 1
        words += 1 << (n-1)
        bands += len(fibers)
    return dict(max_child_pairs=limit, labeled_words=words, signed_bands=bands,
                singleton_certificates=certificates)


def width_trial(m, q):
    rng = Random(4307*m+q)
    parent = tuple(rng.randrange(2) for _ in range(m-1))
    first = tuple(rng.randrange(2) for _ in range((q-1)//2))
    sep = list(first+((1,) if q % 2 == 0 else ())+reverse_complement(first))
    if q % 2:
        j = rng.randrange(len(first))
        sep[-1-j] = sep[j]
    word = interleave(parent, tuple(sep))
    source, direct = Work(None), Work(None)
    band = band_from_word(word, -1, source)
    answer = recover_pair_mark_repetition_band(band, direct)
    assert answer.representatives == (min(word, reverse_complement(word)),)
    generic = Work(direct.steps)
    try:
        assert recover_pair_mark_band(band, generic) == answer
        finished = True
    except _LimitReached:
        finished = False
    return dict(parent_pairs=m, copies=q, total_pairs=m*q, acquisition_steps=source.steps,
                hidden_count_decoder_steps=direct.steps, general_band_steps=generic.steps,
                general_band_finished_at_same_cap=finished)


def build(limit):
    parents = [tuple(map(int, s)) for s in ('01001110000', '01111011100')]
    work = Work(None)
    assert band_from_word(parents[0], 1, work) == band_from_word(parents[1], 1, work)
    assert scalar(parents[0], work) == scalar(parents[1], work)
    rows = [trial('colliding original profiles', p, (sep,)) for p in parents for sep in CARRY_COFACTORS]
    for m in (32, 128, 512, 2048):
        rng = Random(8801+m)
        half = tuple(rng.randrange(2) for _ in range(m//2-1))
        parent = half+(1,)+half[::-1]
        for sep in ((0, 1, 0, 1), (1, 1, 0, 0), (1, 1, 0, 1)):
            rows.append(trial('dense mirrored parent', parent, (sep,)))
    chain = ((0, 0, 1, 1), (1, 1, 0, 1), (0, 1, 1, 0), (1, 0, 1, 0))
    for d in range(1, 5):
        rows.append(trial('mixed recursive orders', parents[0], chain[:d]))
    widths = [(12, q) for q in (2, 3, 5, 8, 17, 32, 63, 128, 257)]
    widths.extend((m, 7) for m in (12, 64, 256, 1024))
    return dict(
        cofactor_certificates=cofactor_certificates(),
        census=[census(m, outsiders=m <= 4) for m in range(1, limit+1)],
        trials=rows, shuffled_graphs=graph_trials(),
        hidden_copy_counts=[width_trial(m, q) for m, q in widths],
        hidden_count_census=repetition_census(18),
    )


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--max-pairs', type=int, default=12)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(args.max_pairs), indent=2)+'\n')
