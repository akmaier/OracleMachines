"""Price a cold split-boundary contraction against the forward interval transfer."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations, permutations, product
import json
from math import comb, prod
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, _segment_trace, component_charts, cross_component_plan
from .cnf_cubic_cycle_intervals import IntervalStats, _generic_correction, interval_plan, local_kernel
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_split_intervals import split_correction
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_cycle_intervals import details, planted_width, recognized
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_shore_orbits import raw


def resources(plan):
    return dict(**details(plan), split_products=plan.split_products, split_probes=plan.split_probes,
                peak_split_terms=plan.peak_split_terms, split_steps=plan.split_steps,
                coefficient_slots=plan.coefficient_slots, right_trace_steps=plan.right_trace_steps,
                root_join_steps=plan.root_join_steps)


def half_relation(word, span):
    """Diagnostic for traces related by a dihedral motion and signs on each shore."""
    rotated = word[span.cut:]+word[:span.cut]
    h = len(word)//2
    left, right = rotated[:h], rotated[h:]
    for direction in (1, -1):
        for offset in range(0, h, 2):
            flips = [vertex ^ left[(offset+direction*i) % h] for i, vertex in enumerate(right)]
            if all(flips[i] == flips[i%2] for i in range(2, h)):
                radix = 1 << (2*len(word)).bit_length()
                left_trace = _segment_trace(left, radix, Work(None))
                right_trace = _segment_trace(right, radix, Work(None))
                flip_x, flip_y = flips[:2] if right[0] & 2 else flips[1::-1]
                derived = {}
                for key, value in left_trace.items():
                    a, b = divmod(key//radix**2, radix)
                    derived[key] = value*(-1)**(flip_x*(h//2-a)+flip_y*(h//2-b))
                assert derived == right_trace
                return direction, offset, (flip_x, flip_y)
    return None


def census(h, inverted=False):
    n = 2*h
    edges = geometry(h, "long cycle")
    if inverted:
        edges = set(combinations(range(n), 2))-edges
    masks, signs, rows = chart_input(h, edges)
    foreground = physical_spectrum(h, edges)
    shift = (1 << n)-1 if (comb(n, 2)-n+1) % 2 else 0
    physical_width = 3*len(masks)*(n-2)-len(masks)-n-1
    opts = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
                two_mark_cycles=True, shore_orbits=True, cycle_windows=True, cycle_intervals=True, compile_limit=CAP)
    totals, groups, checksum = Counter(), {}, sha256()
    for orbit in cycle_phases(h):
        phase, labels = orbit[0], len(orbit)
        z = foreground[phase ^ shift]
        assert all(foreground[p ^ shift] == z for p in orbit)
        answer = physical_answer(n, z)
        expected = (1 << physical_width)-2*answer
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        old, new = (pair_sign_plan(*args, **opts, split_intervals=choice) for choice in (False, True))
        for plan in (old, new):
            if plan.states <= CAP:
                assert plan.bias() == expected
        assert old.states > CAP or new.states <= old.states
        totals.update(dict(verified=labels, orbits=1, before=labels*(old.states <= CAP),
                           after=labels*(new.states <= CAP)))
        bg, chart = component_charts(rows, phase)[int(inverted)]
        word = chart[2][0][0][1]
        span, search = recognized(word)
        prices = None
        if span is not None and 5 <= span.width <= 8:
            assert (span.width, span.changes) == planted_width(h, phase)

            def folded(**kwargs):
                return interval_plan(word, span, bg, 0, Work(None, steps=search), **kwargs)

            forward, split, shallow = folded(), folded(split=True), folded(split=True, recursive=False)
            seq = cross_component_plan(rows, phase, 0, charts=((bg, chart),))
            for plan in (forward, split, shallow):
                assert dict(plan.profiles_and_weights()) == seq.terms
                assert plan.bias() == expected
            prices = [forward.states, split.states, shallow.states, seq.states]
            group = groups.setdefault((span.width, span.changes), dict(counts=Counter(), minimum=None))
            group['counts'].update(dict(labels=labels, before=labels*(old.states <= CAP),
                                       after=labels*(new.states <= CAP), shallow=labels*(shallow.states <= CAP),
                                       split_cheaper=labels*(split.states < forward.states)))
            if half_relation(word, span) is not None:
                free_trace = split.states-split.right_trace_steps
                group['counts'].update(dict(related_halves=labels, related_fit=labels*(split.states <= CAP),
                                            free_related_trace_fit=labels*(free_trace <= CAP),
                                            free_related_product_fit=labels*(free_trace-split.root_join_steps <= CAP)))
            if group['minimum'] is None or group['minimum']['prices'][1] > split.states:
                group['minimum'] = dict(phase=phase, prices=prices, resources=resources(split))
        checksum.update((json.dumps([phase, labels, old.states, new.states, prices, digest(answer)])+'\n').encode())
    assert totals['verified'] == 1 << n
    return dict(points=n, inverted=inverted, totals=totals, groups=[dict(width=w, changes=k, **v)
                for (w, k), v in sorted(groups.items())], sha256=checksum.hexdigest())


def scaling():
    records = []
    for w in (5, 6, 8, 10, 12, 16, 20):
        for h in (2*w, 4*w) if w <= 10 else (2*w,):
            for marks in (set(range(w)), {0, w//2, w-1}):
                rng = Random(501+h+w)
                left = tuple(2*(i%2)+rng.randrange(2) for i in range(h))
                right = tuple(t ^ int(i-h+w in marks) for i, t in enumerate(left))
                radix = 1 << (4*h).bit_length()
                forward, split = {}, {}
                fw, sw = Work(None), Work(None)
                fs, ss = IntervalStats(), IntervalStats()
                _generic_correction(forward, left, right, w, radix, fw, True, fs)
                terms = split_correction(split, left, right, w, radix, sw, True, ss)
                truth = {k: v for k, v in forward.items() if v}
                assert {k: v for k, v in split.items() if v} == truth
                records.append(dict(points=2*h, width=w, changes=len(marks), nonzero=len(truth),
                                    forward=fw.steps, split=sw.steps, forward_boundary_terms=fs.boundary_terms,
                                    split_boundary_terms=ss.boundary_terms, factored_terms=terms,
                                    coefficient_slots=ss.coefficient_slots, products=ss.split_products,
                                    probes=ss.split_probes))
    return records


def rank_witness():
    # Keep one fixed disagreement adjacent to the cut on each side.
    # Evaluate all 16 joins with the original forward matrices.
    matrix = []
    for s, t in product((0, 1), repeat=2):
        row = []
        for u, v in product((0, 1), repeat=2):
            left = (2, s, 2, 0, 2+u, 0)
            right = (3, t, 3, 1, 2+v, 1)
            kernel = local_kernel(left[1:], right[1:], 64, Work(None))
            value = 0
            for key, weight in kernel.items():
                a, b = divmod(key//64**2, 64)
                value += weight*2**a*3**b*2**(key%64)
            row.append(value)
        matrix.append(row)
    det = 0
    for perm in permutations(range(4)):
        inversions = sum(perm[i] > perm[j] for i, j in combinations(range(4), 2))
        det += (-1)**inversions * prod(matrix[i][j] for i, j in enumerate(perm))
    assert det != 0
    return dict(at_x_y_z=[2, 3, 2], kernel_matrix=matrix, determinant=det)


def order_witnesses():
    h, width, radix = 12, 6, 64
    left = tuple(2*int(i%2 == 0) for i in range(h))
    prefix = h-width+1
    monomial = prod(2 if vertex & 2 else 3 for vertex in left[:prefix])
    rows = []
    for middle in (1, 3):
        marks = (0, middle, width-1)
        right = tuple(t ^ int(i-h+width in marks) for i, t in enumerate(left))
        response, work = {}, Work(None)
        split_correction(response, left, right, width, radix, work, False)
        residue = at_two = 0
        for key, negative in response.items():
            a, b = divmod(key//radix**2, radix)
            weight = -negative*2**a*3**b
            degree = key % radix
            residue += weight*comb(degree, prefix)
            at_two += weight*2**degree
        assert residue % monomial == at_two % monomial == 0
        rows.append(dict(marks=marks, residue=residue//monomial, at_two=at_two//monomial, full_steps=work.steps))
    assert [r['residue'] for r in rows] == [124416, 124416]
    assert [r['at_two'] for r in rows] == [8532000, 9068760]
    return rows


def single_run_witnesses():
    # Force exactly one selected lane at every column. Enumerate orientations
    # directly, leaving endpoint factors outside this open run.
    report = []
    for m in (3, 5, 8, 12):
        samples = range(1 << m) if m <= 8 else [1 | (1 << d) for d in range(1, m)]
        orders = set()
        null = 0
        edge_mask = (1 << (m-1))-1
        for flips in samples:
            response = [0]*m
            for choices in range(1 << m):
                equal = m-1-((choices ^ (choices >> 1)) & edge_mask).bit_count()
                response[equal] += (-1)**((choices & flips).bit_count())
            if flips.bit_count() % 2:
                assert not any(response)
                null += 1
                continue
            odd_edges = sum((flips & ((1 << j)-1)).bit_count() % 2 for j in range(1, m))
            for j in range(m):
                # The coefficient of (z-1)^j in the direct response.
                value = sum(weight*comb(i, j) for i, weight in enumerate(response) if i >= j)
                plus = m-1-odd_edges
                expected = 0 if j < odd_edges else 2*comb(plus, j-odd_edges)*2**(m-1-j)
                assert value == expected
            orders.add(odd_edges)
        report.append(dict(columns=m, tested=len(samples), cancelled=null, orders=sorted(orders)))
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    modes = dict(cycle_windows=True, cycle_intervals=True, split_intervals=True)
    phases = (6101, 9644, 9517, 11745, 37, 9557, 22441)
    cases = [raw(8, phase, traced=(phase == 6101), **modes) for phase in phases]
    recodes = [raw(8, 6101, seed=seed, rename=names, transpose=t, invert=s, **modes)
               for seed, names in ((37, None), (43, 919)) for t, s in product((False, True), repeat=2)]
    for sign in (False, True):
        assert len({(v['current'], v['sha256']) for v in recodes if v['inverted'] == sign}) == 1
    result = dict(cap=CAP, census=[census(h) for h in range(4, 9)], inverted=census(8, True), raw=cases,
                  recodes=recodes, scaling=scaling(), rank=rank_witness(), order=order_witnesses(),
                  single_runs=single_run_witnesses())
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
