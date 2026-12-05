"""Price a rolling quarter-fold selector and count its all-size recognition obstructions."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import replace
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, _segment_trace, component_charts, cross_component_plan
from .cnf_cubic_cycle_intervals import interval_plan
from .cnf_cubic_half_squares import balanced_quarter_cut
from .cnf_cubic_pair_signs import pair_sign_plan
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_cycle_intervals import recognized
from .measure_cnf_cubic_half_squares import details, half_word, single_pass
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP
from .measure_cnf_cubic_shore_orbits import raw


FLAGS = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
             two_mark_cycles=True, shore_orbits=True, cycle_windows=True, cycle_intervals=True,
             split_intervals=True, half_squares=True)


def cut_statistics(word, cut):
    h = len(word) // 2
    q = h // 2
    half = word[cut:cut+h]
    mismatches = sum((a ^ b) & 1 for a, b in zip(half[:q], half[q:]))
    imbalance = abs(q - 2*half.count(1)) + abs(q - 2*half.count(3))
    return mismatches, imbalance


def direct_cut(word):
    for cut in range(len(word)//2):
        changes, imbalance = cut_statistics(word, cut)
        if changes <= 1 and imbalance <= 2:
            return cut
    return None


def price_cuts(word, span, background, search, truth, expected):
    def build(at, *, choose=False, recursive=True):
        return interval_plan(word, at, background, 0, Work(None, steps=search), split=5 <= at.width <= 8,
                             square=True, choose_cut=choose, recursive=recursive)

    h = len(word)//2
    chosen = direct_cut(word)
    assert balanced_quarter_cut(word, Work(None)) == chosen
    policy = build(span, choose=True)
    shallow = build(span, choose=True, recursive=False)
    canonical = build(span)
    prices = []
    for cut in range(h):
        plan = build(replace(span, cut=cut))
        assert dict(plan.profiles_and_weights()) == truth and plan.bias() == expected
        prices.append(plan.states)
    for plan in (canonical, policy, shallow):
        assert dict(plan.profiles_and_weights()) == truth and plan.bias() == expected
    assert policy.interval.cut == (span.cut if chosen is None else chosen)
    assert policy.states == policy.cut_search_steps + (canonical.states if chosen is None else prices[chosen])
    return dict(canonical=canonical.states, selected=chosen, selector_steps=policy.cut_search_steps,
                cost=policy.states, shallow=shallow.states, prices=prices, minimum=min(prices),
                resources=details(policy))


def comparison(before, after, labels):
    return dict(before=labels*before, after=labels*after,
                gained=labels*(after and not before), lost=labels*(before and not after))


def census(h, inverted=False):
    n = 2*h
    edges = geometry(h, 'long cycle')
    if inverted:
        edges = set(combinations(range(n), 2)) - edges
    masks, signs, rows = chart_input(h, edges)
    foreground = physical_spectrum(h, edges)
    shift = (1 << n)-1 if (comb(n, 2)-n+1) % 2 else 0
    width = 3*len(masks)*(n-2) - len(masks) - n - 1
    portfolio, single_meter = Counter(), Counter()
    cases, prices_by_width = [], {}
    checked = 0
    for orbit in cycle_phases(h):
        phase, labels = orbit[0], len(orbit)
        checked += labels
        z = foreground[phase ^ shift]
        assert all(foreground[p ^ shift] == z for p in orbit)
        expected = (1 << width) - 2*physical_answer(n, z)
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        old, new = (pair_sign_plan(*args, **FLAGS, compile_limit=CAP, cycle_cuts=choice)
                    for choice in (False, True))
        for plan in (old, new):
            if plan.states <= CAP:
                assert plan.bias() == expected
        portfolio.update(comparison(old.states <= CAP, new.states <= CAP, labels))
        background, chart = component_charts(rows, phase)[int(inverted)]
        word = chart[2][0][0][1]
        span, search = recognized(word)
        if span is None:
            continue
        baseline, routed = (single_pass(word, span, background, search, reuse=True, choose_cut=choice)
                            for choice in (False, True))
        for plan in (baseline, routed):
            if plan is not None:
                assert plan.bias() == expected
        change = comparison(baseline is not None, routed is not None, labels)
        single_meter.update(change)
        by_width = prices_by_width.setdefault(span.width, Counter())
        by_width.update(change)
        by_width['labels'] += labels
        if span.changes == h and h % 4 == 0:
            sequential = cross_component_plan(rows, phase, 0, charts=((background, chart),))
            cases.append(dict(phase=phase, labels=labels, sequential=sequential.states,
                              **price_cuts(word, span, background, search, sequential.terms, expected)))
    assert checked == 1 << n
    maximum_width = {key: sum(row['labels'] for row in cases if row[key] <= CAP)
                     for key in ('canonical', 'cost', 'shallow', 'minimum')}
    return dict(points=n, inverted=inverted, checked=checked, portfolio=portfolio, intervals=single_meter,
                by_width=prices_by_width, maximum_width_within_cap=maximum_width, maximal=cases)


def corridor_count(q, k):
    """Count q-bit comparison words whose best cut has at least k mismatches."""
    width = q - 2*k + 1
    total = 0
    for start in range(width):
        counts = [0]*width
        counts[start] = 1
        for _ in range(q):
            counts = [a+b for a, b in zip([0]+counts[:-1], counts[1:]+[0])]
        total += counts[width-1-start]
    return total


def cut_distribution(q):
    tail = [corridor_count(q, k) for k in range(q//2+2)]
    histogram = [a-b for a, b in zip(tail, tail[1:])]
    assert sum(histogram) == 1 << q and histogram[0] == 2*q
    if q >= 4:
        assert sum(histogram[:2]) == 2*q*(q-2)
    worst = (q-1)//2
    assert histogram[worst] == (2 if q % 2 else 1 << (q//2+1))
    if q <= 14:
        direct = Counter()
        for d in product((0, 1), repeat=q):
            edges = d + tuple(1-v for v in d)
            doubled = edges + edges
            costs = [sum(doubled[i:i+q]) for i in range(2*q)]
            assert tuple((1+costs[i]-costs[i+1])//2 for i in range(q)) == d
            direct[min(costs)] += 1
        assert histogram == [direct[i] for i in range(len(histogram))]
    return dict(quarter=q, comparison_words=1 << q, minimum_histogram=histogram,
                exact_cut=histogram[0], within_one=sum(histogram[:2]), worst=worst,
                exact_cut_query_states=1 << q)


def alias(copies):
    # Both halves contain repeated balanced eight-site factors.
    records = []
    h = 16*copies
    radix = 1 << (4*h).bit_length()
    for mask in (15, 51):
        left = half_word(8, mask)*(2*copies)
        word = left + tuple(t ^ 1 for t in left)
        assert cut_statistics(word, 0) == (0, 0) and direct_cut(word) == 0
        # The xyz coefficient is a signed sum over the edges of the half.
        signs = [1-2*(v & 1) for v in left]
        coef = sum(v*signs[i-1] for i, v in enumerate(signs))
        if h <= 64:
            table = _segment_trace(left, radix, Work(None))
            assert table.get(radix**3 + radix**2 + 4*radix + 1, 0) == coef
        records.append(coef)
    assert records == [8*copies, 0]
    return dict(half=h, adjacent_coefficients=records)


def subset_coefficients(word):
    """Direct subset definition of a closed trace, used only for the eight-site seeds."""
    table = Counter()
    for selected in product((0, 1), repeat=len(word)):
        x = sum(bit for site, bit in zip(word, selected) if site & 2)
        y = sum(selected)-x
        z = sum(bit*selected[i-1] for i, bit in enumerate(selected))
        parity = sum(site & 1 for site, bit in zip(word, selected) if not bit)
        table[x, y, z] += (-1)**parity
    return {key: value for key, value in table.items() if value}


def numeric_trace(word, x, y, z):
    a, b, c, d = 1, 0, 0, 1
    for site in word:
        u, sign = (x if site & 2 else y), 1-2*(site & 1)
        a, b, c, d = (a+b)*sign, (a+b*z)*u, (c+d)*sign, (c+d*z)*u
    return a+d


def balanced_block_seeds():
    """The two exact balanced cuts left above cap, with their arbitrary powers."""
    seeds = {}
    copies = (1, 2, 3, 5, 8, 16, 32)
    points = ((2, 3, 2), (-1, 3, 0), (3, -2, 1), (0, 1, -2))
    for a, b in product((0, 1), repeat=2):
        tile = (2+a, b, 3-a, 1-b)
        flipped = tuple(t ^ 1 for t in tile)
        same = subset_coefficients(tile + tile)
        mixed = subset_coefficients(tile + flipped)
        delta = {key: mixed.get(key, 0)-same.get(key, 0) for key in mixed.keys() | same.keys()}
        signed = (-1)**(a+b)
        coefficients = [[*key, value] for key, value in sorted(delta.items()) if value]
        assert seeds.setdefault(signed, coefficients) == coefficients
        assert delta[1, 1, 1] == 4*signed
        for x, y, z in points:
            p = 1-x*x-y*y+x*x*y*y*z**4
            d = x*x*y*y*(z-1)**4
            bend = sum(value*x**i*y**j*z**k for (i, j, k), value in delta.items())
            expected = (4*signed*x*y*(z-1)*(1-(x*x+y*y)*z+x*x*y*y*z**4)
                        - 8*x*x*y*y*z*(z-1)**2)
            assert bend == expected and numeric_trace(tile, x, y, z) == p
            u, next_u = 0, 1
            trace, next_trace = 2, p
            for k in range(1, max(copies)+1):
                u, next_u = next_u, p*next_u-d*u
                trace, next_trace = next_trace, p*next_trace-d*trace
                if k in copies:
                    full = numeric_trace(tile*k + flipped*k, x, y, z)
                    assert full == trace**2 - 2*d**k + bend*u*u
    return dict(difference_terms=seeds, powers=copies, evaluation_points=points)


def scaling(h, family):
    q = h//2
    rng = Random(1073+h)
    bits = [0]*q
    for parity in (0, 1):
        for i in rng.sample(range(parity, q, 2), q//4):
            bits[i] = 1
    if family == 'one defect':
        left = bits + [v ^ int(i == 1) for i, v in enumerate(bits)]
    else:
        left = bits + [v ^ (i % 2) for i, v in enumerate(bits)]
    phase = phase_mask(left + [v ^ 1 for v in left])
    edges = geometry(h, 'long cycle')
    rows = chart_input(h, edges)[2]
    bg, chart = component_charts(rows, phase)[0]
    word = chart[2][0][0][1]
    span, search = recognized(word)
    if span is None:
        return dict(points=2*h, family=family, earlier_template=True)
    assert span.changes == h
    plans = [interval_plan(word, span, bg, 0, Work(None, steps=search), square=True,
                           split=5 <= span.width <= 8, choose_cut=choose, recursive=recurse)
             for choose, recurse in ((False, True), (True, True), (True, False))]
    seq = cross_component_plan(rows, phase, 0, charts=((bg, chart),))
    for plan in plans:
        assert dict(plan.profiles_and_weights()) == seq.terms
    if h <= 12:
        physical = physical_cross_walk(h, h, edges, phase)[0]
        width = 3*comb(2*h, 2)*(2*h-2)-comb(2*h, 2)-2*h-1
        assert all(((1 << width)-plan.bias())//2 == physical for plan in plans)
    cut = direct_cut(word)
    assert balanced_quarter_cut(word, Work(None)) == cut
    smallest = min(cut_statistics(word, j)[0] for j in range(h))
    if family == 'alternating comparisons':
        assert smallest == (q-1)//2
    return dict(points=2*h, family=family, phase=phase, chosen=cut, best_quarter_changes=smallest,
                before=plans[0].states, after=plans[1].states, shallow=plans[2].states,
                selector_steps=plans[1].cut_search_steps, sequential=seq.states,
                resources=details(plans[1]))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    flags = dict(cycle_windows=True, cycle_intervals=True, split_intervals=True, half_squares=True, cycle_cuts=True)
    raw_cases = [raw(8, phase, traced=phase == 3915, **flags) for phase in (3915, 11565, 11745, 37)]
    recodes = [raw(8, 3915, seed=seed, rename=names, transpose=t, invert=b, **flags)
               for seed, names in ((37, None), (43, 919)) for t, b in product((False, True), repeat=2)]
    for background in (False, True):
        assert len({(row['current'], row['sha256']) for row in recodes if row['inverted']==background}) == 1
    report = dict(cap=CAP, census=[census(h) for h in range(4, 9)], inverted=census(8, True),
                  raw=raw_cases, recodes=recodes, distributions=[cut_distribution(q) for q in (3,4,5,6,8,12,14,16,24,32)],
                  scaling=[scaling(h, family) for h in (8,12,16,24,32)
                           for family in ('one defect', 'alternating comparisons')],
                  aliases=[alias(r) for r in (1, 2, 4, 8, 32)], balanced_block_seeds=balanced_block_seeds())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
