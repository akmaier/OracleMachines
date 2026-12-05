"""Certify a parent-pair quartic obstruction uniformly in odd inflation and copy count."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
from unittest.mock import patch

from .cnf_cubic_cross_components import Work, _LimitReached
from .cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, run_matrix, trace_rows, word_runs
from .cnf_cubic_odd_inflation import inflate
from .cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, band_from_word, recover_pair_mark_band, recover_pair_mark_quartic, reverse_complement,
)
from .cnf_cubic_pair_trace_rows import band_from_cycle
from .measure_cnf_cubic_complementary_lags import graph_observation
from .measure_cnf_cubic_fivecopy_separators import scalar
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_quartic_width_obstructions import mirror_groups, possible_widths


def inflation_traces(runs, j, work):
    """Evaluate the trace signatures at X=4**j using the original run description."""
    repeat = 2*j+1
    blocks = [(bit, length*repeat) for bit, length in runs]
    if j:
        blocks = [(0, j), *blocks, (1, j)]
    matrix = run_matrix(blocks, work)
    f, g = matrix[1]
    t, p, b = (trace_rows(block, matrix, work)[2] for block in (MARK, UPPER, LOWER))
    return f*g, t, p+b


def coefficients(value, bits):
    base = 1 << bits
    result = []
    while value:
        value, digit = divmod(value, base)
        if digit > base//2:
            digit -= base
            value += 1
        result.append(digit)
    return result


def evaluate(poly, x):
    value = 0
    for c in reversed(poly):
        value = x*value+c
    return value


def pair_certificate(m, first, second, work):
    bits = 8*m+10
    # This radix separates signed coefficients even in the product of two traces.
    def differences(j):
        F, T, U = inflation_traces(first, j, work)
        f, t, u = inflation_traces(second, j, work)
        return f-F, t-T, u-U

    product, t, u = differences(bits//2)
    D = 1 << (2*m*(bits+1))
    center = coefficients((D-1)*u+9*product, bits)
    marked = coefficients(t, bits)
    assert len(center) <= 4*m+1 and len(marked) <= 2*m+1
    if not center:
        return dict(status='identical center polynomial')
    # The leading term dominates these absolute lower terms for every larger X
    # once it does so at the tested radix. A failed tail test is inconclusive.
    envelope = [-abs(c) for c in center]
    envelope[-1] = abs(center[-1])
    if len(marked) > len(envelope):
        return dict(status='unresolved degree')
    for i, c in enumerate(marked):
        envelope[i] -= 8*abs(c)
    if envelope[-1] <= 0:
        return dict(status='unresolved leading coefficient')
    j = 0
    while evaluate(envelope, 1 << (2*j)) <= 0:
        D = 1 << (2*m*(2*j+1))
        product, t, u = differences(j)
        a, rem = divmod(product, D-1)
        assert not rem and a
        C = u+9*a
        assert (D-1)*C == evaluate(center, 1 << (2*j)) and t == evaluate(marked, 1 << (2*j))
        if not C:
            return dict(status='physical center tie', inflation=2*j+1, marked_difference=t)
        if D*abs(C) < 8*abs(t):
            if a < 0:
                a, t, u = -a, -t, -u
            interval, progression = possible_widths(D, a, t, u)
            if progression is not None:
                return dict(status='unresolved finite width', inflation=2*j+1,
                            interval=interval, progression=progression)
        j += 1
    return dict(status='certified', first_tail_inflation=2*j+1, center_degree=len(center)-1,
                marked_degree=len(marked)-1)


def certify_size(m):
    groups = count = pairs = 0
    tails = defaultdict(int)
    unresolved = []
    examples = {}
    digest = sha256()
    work = Work(None)
    for group in mirror_groups(m):
        groups += 1
        bands = defaultdict(list)
        for w in group:
            count += 1
            bands[band_from_word(w, 1, work)].append(w)
        for words in bands.values():
            if len(words) < 2:
                continue
            runs = [word_runs(w, work) for w in words]
            for i, j in combinations(range(len(words)), 2):
                pairs += 1
                result = pair_certificate(m, runs[i], runs[j], work)
                if result['status'] == 'certified':
                    tail = result['first_tail_inflation']
                    tails[tail] += 1
                    digest.update(bytes(words[i])+bytes(words[j])+str(result).encode()+b'\n')
                    if tail not in examples:
                        examples[tail] = [''.join(map(str, words[k])) for k in (i, j)]
                else:
                    unresolved.append(dict(words=[''.join(map(str, words[k])) for k in (i, j)], **result))
    fixed = 1 << ((m-1)//2) if m % 2 else 0
    assert 2*count == 2**(m-1)+fixed
    return dict(pairs_in_root=m, root_orbits=count, mirror_groups=groups, competing_pairs=pairs,
                first_tail_inflations=dict(sorted(tails.items())), examples=examples,
                certificate_summary_sha256=digest.hexdigest(), unresolved=unresolved,
                band_and_trace_steps=work.steps)


def outside_check():
    work = Work(None)
    children = checked_bands = 0
    for n in (6, 9, 10, 12, 14, 15, 18, 20, 21):
        bands = defaultdict(set)
        for r in range(3, n, 2):
            if n % r == 0:
                for root in product((0, 1), repeat=n//r-1):
                    w = inflate(root, r)
                    bands[band_from_word(w, 1, work)].add(min(w, reverse_complement(w)))
        for band, expected in bands.items():
            assert set(recover_pair_mark_band(band, work).representatives) == expected
        # Inspect the complete child space, including words violating the planted structure.
        for w in product((0, 1), repeat=n-1):
            children += 1
            expected = bands.get(band_from_word(w, 1, work))
            if expected is not None:
                assert min(w, reverse_complement(w)) in expected
        checked_bands += len(bands)
    return dict(labeled_children=children, distinct_template_bands=checked_bands)


def budget_trial(root, repeats):
    work, acquire = Work(None), Work(None)
    w = root
    for repeat in repeats:
        w = inflate(w, repeat)
    band = band_from_word(w, -1, acquire)
    orbits = recover_pair_mark_band(band, work)
    expected = recover_pair_mark_band(band_from_word(root, -1, Work(None)), Work(None)).representatives
    for repeat in repeats:
        expected = tuple(inflate(v, repeat) for v in expected)
    assert orbits.sign == -1 and orbits.representatives == expected
    reference = Work(work.steps)
    try:
        with patch('experiments.cnf_cubic_pair_mark_decoder.inflation_chart', return_value=None):
            assert recover_pair_mark_band(band, reference) == orbits
        finished = True
    except _LimitReached:
        finished = False
    return dict(root_pairs=len(root)+1, final_pairs=len(w)+1, repeats=repeats,
                orbits=len(orbits.representatives), acquisition=acquire.steps,
                inverse=work.steps, baseline_steps=reference.steps, baseline_completed=finished)


def measured_cases():
    root = tuple(map(int, '01001110000'))
    trials = [budget_trial((0,), [3])]
    trials.extend(budget_trial(root, [r]) for r in (3, 5, 27, 257))
    trials.extend(budget_trial(root, [3]*d) for d in (2, 3, 4))
    graphs = []
    w = inflate(root, 3)
    for seed, invert in ((4919, False), (7349, True)):
        sites = graph_observation(w, seed, invert)
        acquire, inverse = Work(None), Work(None)
        band = band_from_cycle(sites, acquire)
        sign = _checked_band_counts(band, Work(None))[0]
        assert band_from_word(w, sign, Work(None)) == tuple(band)
        roots = recover_pair_mark_band(band, inverse)
        assert len(roots.representatives) == 2 and min(w, reverse_complement(w)) in roots.representatives
        graphs.append(dict(seed=seed, inverted=invert, vertices=len(sites), band_steps=acquire.steps,
                           inverse_steps=inverse.steps, orbits=len(roots.representatives)))
    # Measure true child quartics on the two different inflated layouts, with the
    # repeat count, width and order withheld from the public reconstruction call.
    sep = tuple(map(int, '00101110010001'))
    sep += reverse_complement(sep)
    child_work = Work(None)
    child_values = []
    for parent in roots.representatives:
        child = interleave(parent, sep)
        b = band_from_word(child, 1, Work(None))
        value = scalar(child, Work(None))
        assert recover_pair_mark_quartic(b, value, child_work).representatives == (min(child, reverse_complement(child)),)
        child_values.append(value)
    assert len(set(child_values)) == 2
    return dict(band_trials=trials, shuffled_graphs=graphs, lifted_pairs=len(child)+1,
                lifted_width=len(sep)+1, lifted_quartic_inverse_for_both=child_work.steps)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('maximum_parent', type=int)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.maximum_parent < 2:
        parser.error('maximum_parent must be at least 2')
    rows = [certify_size(m) for m in range(2, args.maximum_parent+1)]
    args.output.parent.mkdir(exist_ok=True, parents=True)
    result = dict(roots=rows, outside=outside_check(), measurements=measured_cases())
    args.output.write_text(json.dumps(result, indent=2)+'\n')
