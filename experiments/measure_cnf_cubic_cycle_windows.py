"""Measure short signed windows and test the uniform-cycle law for every odd separation."""
from argparse import ArgumentParser
from collections import Counter
import json
from math import comb
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, _join, _nonzero, component_charts, cross_component_plan
from .measure_cnf_cubic_cross_components import chart_input, geometry
from .measure_cnf_cubic_marked_cycles import changed_phase, phase_mask
from .measure_cnf_cubic_matched_pairs import physical_cross_walk
from .measure_cnf_cubic_pair_signs import CAP
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_shore_orbits import candidate, census, raw, resources


def _subtract(left, right, work):
    result = Counter(left)
    work.charge(len(left)+len(right))
    result.subtract(right)
    return _nonzero(result, work)


def uniform_table(h, distance, work, *, sparse=True):
    """Polynomial F_k = F_0 + K U_k U_(h-1-k) for the all-positive base."""
    if h < 2 or distance % 2 != 1 or not 1 <= distance <= h:
        raise ValueError("the shorter separation must be odd and between one and the shore size")
    # Keys pack powers of x,y,z. All exponents, including intermediate ones,
    # are smaller than the radix on a cycle with 2h vertices.
    radix = 2*h+3
    x, y = radix**2, radix
    k = (distance-1)//2
    trace = {0: 1, x: 1, y: 1, x+y+2: 1}
    det = {x+y: 1, x+y+1: -2, x+y+2: 1}
    previous, current = {}, {0: 1}
    orders = {k, h-1-k} if k and not sparse else set()
    saved = {1: current} if 1 in orders else {}
    # U_k U_(h-1-k) = U_(h-2) + D U_(h-4) + ... + D^(k-1) U_(h-2k).
    # Accumulate in increasing order as the rolling recurrence passes each term.
    first = h-2*k
    product = current if sparse and first == 1 else None
    work.charge(10)
    for m in range(2, h+2):
        det_previous = _join(det, previous, work)
        following = _subtract(_join(trace, current, work), det_previous, work)
        previous, current = current, following
        if m in orders:
            saved[m] = current
        if sparse and first <= m <= h-2 and (m-first) % 2 == 0:
            if product is None:
                product = current
            else:
                accumulator = Counter(_join(det, product, work))
                work.charge(len(accumulator)+len(current))
                accumulator.update(current)
                product = _nonzero(accumulator, work)
    unsigned = _subtract(current, det_previous, work)
    adjacent = Counter()
    for key, count in unsigned.items():
        a, rest = divmod(key, x)
        b, t = divmod(rest, y)
        coefficient, remainder = divmod((h-2*(a+b)+2*t)*count, h)
        assert remainder == 0
        if coefficient:
            adjacent[key] = coefficient
    work.charge(8*len(unsigned))
    if k:
        # K = -4xy(1+xz)(1+yz)(z-1).
        kernel = {}
        for shift in (0, x+1, y+1, x+y+2):
            kernel[x+y+shift] = 4
            kernel[x+y+shift+1] = -4
        work.charge(8)
        if not sparse:
            product = saved[h-1-k] if k == 1 else _join(saved[k], saved[h-1-k], work)
        adjustment = _join(kernel, product, work)
        work.charge(len(adjustment))
        adjacent.update(adjustment)
    response = _nonzero(adjacent, work)
    table = {}
    work.charge(3*len(response))
    for key, value in response.items():
        a, rest = divmod(key, x)
        b, t = divmod(rest, y)
        table[a, b, t] = value
    return table


def chart_table(plan, h):
    table = {}
    for (i, one, two), weight in plan.terms.items():
        a = (one+2*two-2*i)//(h-1)
        table[a, i-a, two-comb(a, 2)] = weight
    return table


def uniform_census():
    result = []
    for h in (4, 5, 6, 7, 8, 10, 12, 16, 24, 32):
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        previous = None
        for distance in range(1, h+1, 2):
            work = Work(None)
            table = uniform_table(h, distance, work)
            direct = Work(None)
            assert table == uniform_table(h, distance, direct, sparse=False)
            phase = changed_phase((0, 0), h, (0, distance))
            charts = component_charts(rows, phase)[:1]
            seq = cross_component_plan(rows, phase, 0, charts=charts)
            assert table == chart_table(seq, h)
            record = dict(points=2*h, distance=distance, profiles=len(table), construction=work.steps,
                          direct_product_construction=direct.steps,
                          polynomial_products=work.joins, peak_table_slots=work.peak_table)
            if previous is not None:
                # The first differing homogeneous layer is x^k y^k with
                # coefficient -4(z-1)^(2k-1) for the difference to distance d-2.
                k = (distance-1)//2
                difference = {key: table.get(key, 0)-previous.get(key, 0) for key in table.keys() | previous.keys()}
                difference = {key: v for key, v in difference.items() if v}
                assert min(a+b for a, b, t in difference) == 2*k
                first = {key: v for key, v in difference.items() if sum(key[:2]) == 2*k}
                assert first == {(k, k, t): 4*(-1)**t*comb(2*k-1, t) for t in range(2*k)}
                record["first_distinguishing_total"] = 2*k
            if h <= 12:
                physical = physical_cross_walk(h, h, geometry(h, "long cycle"), phase)[0]
                width = 3*comb(2*h, 2)*(2*h-2)-comb(2*h, 2)-2*h-1
                assert ((1 << width)-seq.bias())//2 == physical
                record["physical_sha256"] = digest(physical)
            previous = table
            result.append(record)
    return result


def mixed_controls():
    rows_out = []
    for h in (4, 6, 8, 10, 12, 16, 24, 32):
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        tables = []
        answers = []
        for start in (0, 2):
            phase = changed_phase((0, 0, 1, 1), h//2, (start, start+3))
            charts = component_charts(rows, phase)[:1]
            seq = cross_component_plan(rows, phase, 0, charts=charts)
            tables.append(chart_table(seq, h))
            if h <= 12:
                value = physical_cross_walk(h, h, geometry(h, "long cycle"), phase)[0]
                width = 3*comb(2*h, 2)*(2*h-2)-comb(2*h, 2)-2*h-1
                assert ((1 << width)-seq.bias())//2 == value
                answers.append(digest(value))
        assert [table[0, 1, 0] for table in tables] == [2, -2]
        if answers:
            assert answers[0] != answers[1]
        rows_out.append(dict(points=2*h, phase_period=4, starts=[0, 2], distance=3,
                             single_right_weights=[2, -2], physical_sha256=answers))
    return rows_out


def ablations(chart, p, expected_bias):
    variants = dict(window_only=candidate(chart, local_window=True, background=p.background),
                    zero_filter_only=candidate(chart, skip_zeros=True, background=p.background),
                    one_fold=candidate(chart, recursive=False, local_window=True, skip_zeros=True, background=p.background))
    for variant in variants.values():
        assert variant.bias() == expected_bias
        assert dict(variant.profiles_and_weights()) == dict(p.profiles_and_weights())
    return {name: plan.states for name, plan in variants.items()}


def scaling():
    records = []
    for h in (6, 8, 10, 12, 16, 24, 32):
        bits = [x % 2 for x in Random(144+h).sample(range(h), h)]*2
        bits[0] ^= 1
        bits[3] ^= 1
        phase = phase_mask(bits)
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        charts = component_charts(rows, phase)[:1]
        p = candidate(charts[0][1], local_window=True, skip_zeros=True)
        seq = cross_component_plan(rows, phase, 0, charts=charts)
        if p is None:
            records.append(dict(points=2*h, phase=phase, status="prior template"))
            continue
        assert dict(p.profiles_and_weights()) == seq.terms
        old = candidate(charts[0][1])
        record = dict(points=2*h, phase=phase, prior=old.states, sequential=seq.states,
                      resources=resources(p), terminal_terms=sum(1+len(v.steps) for _, _, vs in p.program for v in vs))
        if h <= 16:
            assert p.bias() == old.bias() == seq.bias()
        if h <= 12:
            answer = physical_cross_walk(h, h, geometry(h, "long cycle"), phase)[0]
            width = 3*comb(2*h, 2)*(2*h-2)-comb(2*h, 2)-2*h-1
            assert ((1 << width)-p.bias())//2 == answer
            record["physical_sha256"] = digest(answer)
        records.append(record)
    return records


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    cases = [raw(8, phase, traced=(phase == 5469), cycle_windows=True) for phase in
             (5469, 22365, 22314, 5463, 5973, 37, 21845, 307, changed_phase((0, 0, 1, 1), 4, (0, 1, 2)))]
    recodes = [raw(8, 5469, seed=seed, rename=names, transpose=t, invert=s, cycle_windows=True)
               for seed, names in ((37, None), (43, 919)) for t in (False, True) for s in (False, True)]
    for sign in (False, True):
        group = [v for v in recodes if v["inverted"] == sign]
        assert len({(v["current"], v["sha256"]) for v in group}) == 1
    report = dict(cap=CAP, census=[census(h, cycle_windows=True, controls=ablations) for h in (4, 5, 6, 7, 8)],
                  inverted=census(8, cycle_windows=True, controls=ablations, inverted=True),
                  uniform=uniform_census(), mixed_controls=mixed_controls(), scaling=scaling(),
                  raw=cases, recodes=recodes)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
