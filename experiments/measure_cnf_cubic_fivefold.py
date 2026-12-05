"""Measure recursive five-copy decoding and exact transition rows of marked SAT cycles."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached, component_charts
from .cnf_cubic_marked_decoder import zero_slice
from .cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_band, recover_pair_mark_cycle, recover_pair_mark_quartic, recover_pair_mark_slice,
    reverse_complement, six_multiple_words,
)
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import RunTraceRows, band_from_cycle, quartic_at_two, quartic_from_cycle, quartic_from_slice
from .cnf_cubic_tile_algebra import trace_polynomial
from .cnf_cubic_tile_words import tile_word
from .measure_cnf_cubic_cross_components import geometry
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_marked_decoder import raw_profile_case
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_pair_mark_decoder import band_from_word, physical_band
from .measure_cnf_cubic_pair_trace_rows import inventory_of


def decoding_trial(word, sign, root_size, depth):
    n = len(word)+1
    source, band_work, solve = Work(None), Work(None), Work(None)
    start = perf_counter()
    runs = marked_runs(word)
    source.charge(3*n)
    band = band_from_word(word, sign, source)
    value = quartic_at_two(runs, source)
    acquired = perf_counter()
    candidates = recover_pair_mark_band(band, band_work)
    begin = perf_counter()
    answer = recover_pair_mark_quartic(band, value, solve)
    checked = perf_counter()
    assert min(word, reverse_complement(word)) in answer.representatives
    if depth == 1 and root_size in (3, 5, 7, 11, 19, 31, 61, 127, 251):
        assert len(answer.representatives) == 1
    cap = max(1200, solve.steps)
    base = Work(cap)
    # Same input, checks and scalar. Disable only the new fivefold reduction.
    with (patch('experiments.cnf_cubic_pair_mark_decoder._fivefold_orbits', return_value=None),
          patch('experiments.cnf_cubic_pair_mark_decoder._quartic_roots',
                side_effect=lambda band, work: (recover_pair_mark_band(band, work), 0))):
        try:
            assert recover_pair_mark_quartic(band, value, base) == answer
            finished = True
        except _LimitReached:
            finished = False
    return dict(pairs=n, root_pairs=root_size, depth=depth, runs=len(runs), sign=sign,
                band_orbits=len(candidates.representatives), quartic_orbits=len(answer.representatives),
                quartic_bits=value.bit_length(), band_steps=band_work.steps, solve_steps=solve.steps,
                candidate_letters=(n-1)*len(candidates.representatives), shared_cap=cap,
                baseline_steps=base.steps, baseline_complete=finished, source_steps=source.steps,
                source_seconds=acquired-start, solve_seconds=checked-begin)


def decoding_trials():
    rng = Random(54071)
    rows = []
    for m in (3, 5, 7, 11, 19, 31, 61, 127, 251):
        fine = tuple(rng.randrange(2) for _ in range(m-1))
        rows.append(decoding_trial(interleave(fine, (0,1,1,0)), -1, m, 1))
    word = (0,0,1,0,1,1)
    for depth in range(1,5):
        word = interleave(word, (1,0,0,1) if depth % 2 else (0,1,1,0))
        rows.append(decoding_trial(word, 1, 7, depth))
    # A non-template case still exercises the same dispatcher.
    rows.append(decoding_trial(tuple(rng.randrange(2) for _ in range(34)), 1, 35, 0))
    for m in (2, 4, 8, 12, 24):
        fine = tuple(rng.randrange(2) for _ in range(m-1))
        rows.append(decoding_trial(interleave(fine, (1,0,0,1)), -1, m, 1))
    return rows


def exact_trials():
    rows = []
    for m in (1, 2, 4, 10, 30, 80):
        a,b = six_multiple_words(m)
        work = Work(None)
        before = perf_counter()
        ra,rb = marked_runs(a),marked_runs(b)
        inv = inventory_of(ra)
        assert inventory_of(rb) == inv
        chart = RunTraceRows.sufficient_for_equality(inv)
        assert chart.trace(ra) == chart.trace(rb)
        elapsed = perf_counter()-before
        # Both routes read both supplied suffixes. Charge the upper bound per
        # run for shifts, additions and masking, plus input inventory sorting.
        n = len(a)+1
        fast = 6*n + 2*len(ra)*(20+len(ra).bit_length())+20
        cap = max(10000, fast)
        work.limit = cap
        before = perf_counter()
        try:
            work.charge(6*n)
            a_terms = trace_polynomial(pair_letters(a), work)[0]
            b_terms = trace_polynomial(pair_letters(b), work)[0]
            work.charge(len(a_terms)+len(b_terms))
            assert a_terms == b_terms
            complete = True
        except _LimitReached:
            complete = False
        rows.append(dict(pairs=n, runs=len(ra), packed_rows=chart.order+1, register_bits=chart.mask.bit_length(),
                         packed_steps_bound=fast, shared_cap=cap, packed_seconds=elapsed,
                         formal_complete=complete, formal_steps=work.steps,
                         formal_seconds=perf_counter()-before))
    return rows


def renamed_cycle(fine, seed, sign, invert):
    """Start from an unlabeled signed adjacency and a phase bit per vertex."""
    word = interleave(fine, (1,0,0,1))
    n = len(word)+1
    seam = int(sign < 0)
    bits = tuple(v^b for v in pair_letters(word) for b in (0,seam,1,1-seam))
    sites = len(bits)
    edges = geometry(sites//2, 'long cycle')
    phase = phase_mask(bits)
    names = Random(seed).sample(range(sites), sites)
    neighbors = [0]*sites
    for a,b in edges:
        i,j = names[a],names[b]
        neighbors[i] |= 1 << j
        neighbors[j] |= 1 << i
    if invert:
        mask = (1 << sites)-1
        neighbors = [v ^ mask ^ (1<<j) for j,v in enumerate(neighbors)]
    mapped = sum(((phase>>i)&1)<<v for i,v in enumerate(names))
    start = perf_counter()
    (_, chart), = [(bg,c) for bg,c in component_charts(neighbors,mapped) if c]
    source = Work(None)
    cycle = chart[2][0][0][1]
    frame = tile_word(cycle,source)
    table = zero_slice(frame.letters,frame.sign,source)
    observed = perf_counter()
    checked = Work(None)
    value = quartic_from_slice(table,n,frame.sign,checked)
    answer = recover_pair_mark_quartic(physical_band(table,n),value,checked)
    assert answer.representatives == (min(word,reverse_complement(word)),)
    end = perf_counter()
    direct = Work(None)
    direct_start = perf_counter()
    assert recover_pair_mark_cycle(cycle, direct) == answer
    direct_seconds = perf_counter()-direct_start
    scalar = Work(None)
    assert quartic_from_cycle(cycle, frame.sign, scalar) == value
    assert band_from_cycle(cycle, Work(None)) == physical_band(table,n)
    assert physical_band(table,n) == band_from_word(word,sign,Work(None))
    assert value == quartic_at_two(marked_runs(word),Work(None))
    assert table == zero_slice(pair_letters(word),sign,Work(None))
    assert recover_pair_mark_slice(table,Work(None)) == answer
    return dict(pairs=n, sites=sites, sign=sign, shuffled_seed=seed, inverted=invert,
                signed_neighbor_rows=sites, slice_entries=len(table), tile_and_build_steps=source.steps,
                extraction_and_recovery_steps=checked.steps, acquisition_seconds=observed-start,
                recovery_seconds=end-observed, direct_scalar_steps=scalar.steps,
                direct_measure_and_recover_steps=direct.steps, direct_seconds=direct_seconds)


def oriented_cycle_trials():
    rows = []
    rng = Random(25105)
    for m in (7, 31, 251):
        fine = tuple(rng.randrange(2) for _ in range(m-1))
        word = interleave(fine, (0,1,1,0))
        n = len(word)+1
        sign = -1
        cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                      for j,bit in enumerate((0,1,1,0)))
        cut = rng.randrange(len(cycle))
        observed = tuple(reversed(cycle[cut:]+cycle[:cut]))
        direct = Work(None)
        begin = perf_counter()
        result = recover_pair_mark_cycle(observed,direct)
        elapsed = perf_counter()-begin
        assert (result.sign,result.representatives) == (sign,(min(word,reverse_complement(word)),))
        baseline = Work(direct.steps)
        try:
            frame = tile_word(observed,baseline)
            table = zero_slice(frame.letters,frame.sign,baseline)
            value = quartic_from_slice(table,n,sign,baseline)
            baseline.charge(2*n)
            assert recover_pair_mark_quartic(physical_band(table,n),value,baseline) == result
            complete = True
        except _LimitReached:
            complete = False
        rows.append(dict(pairs=n, signed_sites=len(cycle), reversed=True, cut=cut,
                         direct_steps=direct.steps, direct_seconds=elapsed, shared_cap=direct.steps,
                         baseline_steps=baseline.steps, baseline_complete=complete))
    return rows


def fivefold_identity():
    """Exact interpolation certificate for the quartic difference at r=2.

    Each entry of the fine matrix occurs linearly in each of five factors.
    Six distinct values for each entry certify every polynomial of degree at
    most five in each variable. Keep the two word evaluations separate so
    the packed nonnegative Taylor coefficients can be read individually.
    """
    base = 1 << 64
    modulus = base**5
    def multiply(left, right):
        a,b,c,d = left
        e,f,g,h = right
        return tuple(v % modulus for v in (a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h))
    p = (2,base,0,1)
    q = (2,0,base,1)
    for x,y,f,g in product(range(6),repeat=4):
        fine = (x,base*f,base*g,y)
        mark = multiply(multiply(q,p),fine)
        upper = multiply(multiply(p,p),fine)
        lower = multiply(multiply(q,q),fine)
        values = []
        for blocks in ((upper,lower,lower,upper), (lower,upper,upper,lower)):
            matrix = mark
            for block in blocks:
                matrix = multiply(matrix,block)
            values.append((matrix[0]+matrix[3]) % modulus)
        # Each coefficient is bounded by the t=1 product's max row sum
        # times two, at most 2*3**10*10**5, below a single radix digit.
        assert values[0] % base**4 == values[1] % base**4
        bracket = (f+g)*(8*x+2*y)+16*x*x-12*x*y+5*y*y
        assert values[0]//base**4-values[1]//base**4 == 6*x*y*(f-g)*bracket
    return dict(variable_degree_bound=5, values_per_variable=6, verified_grid_points=6**4)


def raw_control():
    word, sign = (1, 0), -1
    def verify(table, work):
        n = len(word)+1
        value = quartic_from_slice(table, n, sign, work)
        result = recover_pair_mark_quartic(physical_band(table,n),value,work)
        assert result.representatives == (min(word,reverse_complement(word)),)
    return raw_profile_case(pair_letters(word),sign,6403,True,True,verify)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    path=parser.parse_args().output
    result=dict(identity=fivefold_identity(), bands=decoding_trials(), exact=exact_trials(),
                oriented_cycles=oriented_cycle_trials(),
                renamed=[renamed_cycle((0,0),613,1,False), renamed_cycle((1,1),2809,-1,True),
                         renamed_cycle((0,1,0,0,1,0),1049,1,True)],
                raw_control=raw_control())
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')
