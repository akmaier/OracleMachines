"""Measure complementary tile runs, including the cost of unsuccessful recognition."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict
from itertools import combinations, product
import json
from math import comb
from pathlib import Path

from .cnf_cubic_block_runs import block_run_plan, block_runs
from .cnf_cubic_cross_components import Work, _LimitReached, component_charts, cross_component_plan
from .cnf_cubic_pair_signs import pair_sign_plan
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_cycle_cuts import FLAGS, comparison, numeric_trace
from .measure_cnf_cubic_cycle_intervals import recognized
from .measure_cnf_cubic_half_squares import single_pass
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP
from .measure_cnf_cubic_shore_orbits import raw, resources


def strict_interval(word, span, bg, search, phase, clique, *, full_width=False):
    work = Work(CAP, steps=search)
    try:
        work.charge(1)
        if span.width == (len(word)//2 if full_width else span.changes):
            plan = block_run_plan(word, bg, 0, work, point_phase=phase, clique=clique)
            if plan is not None:
                return plan if plan.states <= CAP else None
    except _LimitReached:
        return None
    return single_pass(word, span, bg, work.steps, reuse=True, choose_cut=True)


def placed(runs, sign=1):
    a, b = 0, int(sign < 0)
    tile = (a, b, 1-a, 1-b)
    bits = tuple(bit ^ (i % 2) for i, length in enumerate(runs) for bit in tile*length)
    return phase_mask(bits)


def literal_classes(n):
    """Enumerate the planted set without the lag-two seam test."""
    if n % 4:
        return set()
    total = n//4
    phases = set()
    for a in range(1, total):
        for x, y in product((0, 1), repeat=2):
            tile = (x, y, 1-x, 1-y)
            bits = tile*a + tuple(t ^ 1 for t in tile)*(total-a)
            for i in range(n):
                phases.add(phase_mask(bits[i:]+bits[:i]))
    return phases


def census(h, inverted=False):
    n = 2*h
    edges = geometry(h, 'long cycle')
    if inverted:
        edges = set(combinations(range(n), 2)) - edges
    masks, signs, rows = chart_input(h, edges)
    foreground = physical_spectrum(h, edges)
    shift = (1 << n)-1 if (comb(n, 2)-n+1) % 2 else 0
    width = 3*len(masks)*(n-2) - len(masks) - n - 1
    truth_set = literal_classes(n)
    portfolio, single_meter, full_width_meter, by_width = Counter(), Counter(), Counter(), {}
    cases, losses = [], []
    checked = 0
    for orbit in cycle_phases(h):
        phase, labels = orbit[0], len(orbit)
        checked += labels
        z = foreground[phase ^ shift]
        assert all(foreground[p ^ shift] == z for p in orbit)
        expected = (1 << width) - 2*physical_answer(n, z)
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        old, new = (pair_sign_plan(*args, **FLAGS, cycle_cuts=True, compile_limit=CAP, run_powers=choose)
                    for choose in (False, True))
        for plan in (old, new):
            if plan.states <= CAP:
                assert plan.bias() == expected
        portfolio.update(comparison(old.states <= CAP, new.states <= CAP, labels))
        bg, chart = component_charts(rows, phase)[int(inverted)]
        word = chart[2][0][0][1]
        run = block_run_plan(word, bg, 0, Work(None), point_phase=phase, clique=chart[0])
        assert all((p in truth_set) == (run is not None) for p in orbit)
        span, search = recognized(word)
        if run is not None:
            sequential = cross_component_plan(rows, phase, 0, charts=((bg, chart),))
            assert dict(run.profiles_and_weights()) == sequential.terms and run.bias() == expected
            cases.append(dict(phase=phase, labels=labels, runs=asdict(run.runs), old=old.states, new=new.states,
                              standalone=run.states, sequential=sequential.states, width=span.width if span else None))
        if span is not None:
            baseline = single_pass(word, span, bg, search, reuse=True, choose_cut=True)
            chosen = strict_interval(word, span, bg, search, phase, chart[0])
            narrow = strict_interval(word, span, bg, search, phase, chart[0], full_width=True)
            change = comparison(baseline is not None, chosen is not None, labels)
            full_width_meter.update(comparison(baseline is not None, narrow is not None, labels))
            for plan in (baseline, chosen, narrow):
                if plan is not None:
                    assert plan.bias() == expected
            if baseline is not None and chosen is None:
                losses.append(dict(phase=phase, labels=labels, old=baseline.states, width=span.width))
            single_meter.update(change)
            by_width.setdefault(span.width, Counter()).update(change)
    assert checked == 1 << n and sum(v['labels'] for v in cases) == len(truth_set)
    return dict(points=n, inverted=inverted, checked=checked, recognized=len(truth_set), portfolio=portfolio,
                intervals=single_meter, full_width_first=full_width_meter, by_width=by_width, cases=cases,
                strict_losses=losses)


def taylor_trace(word):
    """Direct site transfer at x=2, y=3 with all coefficients in z=1+epsilon."""
    size = len(word)+1
    result = [0]*size
    for initial in (0, 1):
        a, b = [0]*size, [0]*size
        (a if initial == 0 else b)[0] = 1
        for site in word:
            sign, u = 1-2*(site & 1), 2 if site & 2 else 3
            joined = [v+w for v,w in zip(a,b)]
            a = [sign*v for v in joined]
            b = [u*(v+lag) for v,lag in zip(joined, [0]+b[:-1])]
        result = [v+w for v,w in zip(result, a if initial == 0 else b)]
    return tuple(result)


def spectral_partition(n_tiles):
    m = n_tiles//2
    all_traces = set()
    for sign_bit in (0,1):
        tile = (2, sign_bit, 3, 1-sign_bit)
        flipped = tuple(v ^ 1 for v in tile)
        previous = taylor_trace(tile*n_tiles)
        all_traces.add(previous)
        for a in range(1, m+1):
            spectrum = taylor_trace(tile*a + flipped*(n_tiles-a))
            first = next(i for i, (v,w) in enumerate(zip(previous,spectrum)) if v != w)
            assert first == 4*a-3
            all_traces.add(spectrum)
            previous = spectrum
    classes = [len({t[:order+1] for t in all_traces}) for order in range(4*m-2)]
    assert classes == [1+2*min(m, (order+3)//4) for order in range(4*m-2)]
    return dict(tiles=n_tiles, spectra=len(all_traces), classes_by_order=classes)


def order_controls():
    rows = []
    point = (2,3,2)
    for lengths in ((1,1,1,1), (1,2,2,3), (3,1,2,4)):
        a,b,c,e = lengths
        for sign_bit in (0,1):
            tile = (2, sign_bit, 3, 1-sign_bit)
            flip = tuple(t ^ 1 for t in tile)
            grouped = tile*(a+c) + flip*(b+e)
            interleaved = tile*a + flip*b + tile*c + flip*e
            assert block_runs(grouped, Work(None)) is not None
            assert block_runs(interleaved, Work(None)) is None
            for i in range(len(grouped)):
                edited = list(grouped)
                edited[i] ^= 1
                assert block_runs(edited, Work(None)) is None
            p = numeric_trace(tile, *point)
            d = point[0]**2 * point[1]**2 * (point[2]-1)**4
            mixed = numeric_trace(tile+flip,*point)
            bend = mixed-(p*p-2*d)
            u = [0,1]
            for _ in range(2,max(lengths)+1):
                u.append(p*u[-1]-d*u[-2])
            difference = numeric_trace(interleaved,*point)-numeric_trace(grouped,*point)
            assert difference == (mixed-2*d)*bend*u[a]*u[b]*u[c]*u[e] != 0
            rows.append(dict(lengths=lengths, sign=1-2*sign_bit, difference=difference))
    return rows


def scaling(a, b):
    n = 4*(a+b)
    edges = geometry(n//2, 'long cycle')
    rows = chart_input(n//2, edges)[2]
    phase = placed((a,b))
    bg, chart = component_charts(rows, phase)[0]
    word = chart[2][0][0][1]
    plan = block_run_plan(word, bg, 0, Work(None), point_phase=phase, clique=chart[0])
    assert sorted((plan.runs.first, plan.runs.second)) == sorted((a,b))
    seq = cross_component_plan(rows, phase, 0, charts=((bg, chart),))
    assert dict(plan.profiles_and_weights()) == seq.terms
    if n <= 24:
        width = 3*comb(n,2)*(n-2)-comb(n,2)-n-1
        exact = physical_cross_walk(n//2, n//2, edges, phase)[0]
        assert ((1 << width)-plan.bias())//2 == exact
    return dict(points=n, lengths=[a,b], steps=plan.recurrence_steps, probes=plan.coefficient_probes,
                products=plan.coefficient_products, live_slot_bound=plan.peak_recurrence_slots,
                sequential=seq.states, resources=resources(plan))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    flags = dict(cycle_windows=True, cycle_intervals=True, split_intervals=True, half_squares=True,
                 cycle_cuts=True, run_powers=True)
    cases = [raw(8,p,traced=p == 11565,**flags) for p in (11565,11625,placed((1,3)),11565 ^ 1,3915)]
    recodes = [raw(8,11565,seed=seed,rename=names,transpose=t,invert=b,**flags)
               for seed,names in ((37,None),(43,919)) for t,b in product((False,True),repeat=2)]
    for sign in (False,True):
        assert len({(v['current'],v['sha256']) for v in recodes if v['inverted']==sign}) == 1
    result = dict(cap=CAP,census=[census(h) for h in range(4,9)],inverted=census(8,True),raw=cases,
                  recodes=recodes,partition=[spectral_partition(n) for n in (2,3,4,5,8,12,16,24,32)],
                  order_controls=order_controls(),scaling=[scaling(a,b) for a,b in
                      ((1,1),(1,2),(2,2),(1,3),(2,3),(3,3),(1,5),(4,4),(2,6),(6,6),(1,11),(8,8))])
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
