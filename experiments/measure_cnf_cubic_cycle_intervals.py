"""Measure signed half-cycle intervals against the preceding raw counting portfolio."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path
from random import Random

from .cnf_cubic_cross_components import Work, _join, _segment_trace, component_charts, cross_component_plan
from .cnf_cubic_cycle_intervals import interval_plan, interval_template, local_kernel
from .cnf_cubic_marked_cycles import two_mark_template
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_periodic_cycles import repetition
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_shore_orbits import raw, resources


def recognized(word):
    work = Work(None)
    if repetition(word, work) or two_mark_template(word, work):
        return None, work.steps
    return interval_template(word, work), work.steps


def details(plan):
    return dict(**resources(plan), width=plan.interval.width, changes=plan.interval.changes,
                interval_folds=plan.interval_folds, short_kernels=plan.short_kernels,
                peak_short_rows=plan.peak_short_rows, peak_kernel_terms=plan.peak_kernel_terms,
                peak_boundary_terms=plan.peak_boundary_terms, kernel_build_steps=plan.kernel_build_steps)


def planted_width(h, phase):
    bits = [phase >> (j//2 if j % 2 == 0 else h+(j//2+1) % h) & 1 for j in range(2*h)]
    marks = [i for i in range(h) if bits[i] != bits[i+h]]
    width = min(max((i-start) % h for i in marks)+1 for start in range(h)) if marks else 0
    return width, len(marks)


def census(h, inverted=False):
    n = 2*h
    edges = geometry(h, "long cycle")
    if inverted:
        edges = set(combinations(range(n), 2))-edges
    masks, signs, rows = chart_input(h, edges)
    foreground = physical_spectrum(h, edges)
    shift = (1 << n)-1 if (comb(n, 2)-n+1) % 2 else 0
    width = 3*len(masks)*(n-2)-len(masks)-n-1
    whole, totals, groups, planted = sha256(), Counter(), {}, Counter()
    for orbit in cycle_phases(h):
        phase, multiplicity = orbit[0], len(orbit)
        z = foreground[phase ^ shift]
        assert all(foreground[p ^ shift] == z for p in orbit)
        expected = physical_answer(n, z)
        expected_bias = (1 << width)-2*expected
        opts = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
                    two_mark_cycles=True, shore_orbits=True, cycle_windows=True, compile_limit=CAP)
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        old = pair_sign_plan(*args, **opts)
        new = pair_sign_plan(*args, **opts, cycle_intervals=True)
        for plan in (old, new):
            if plan.states <= CAP:
                assert plan.bias() == expected_bias
        assert old.states > CAP or new.states <= CAP
        totals.update(dict(verified=multiplicity, orbits=1, before=multiplicity*(old.states <= CAP),
                           after=multiplicity*(new.states <= CAP), increased=multiplicity*(old.states < new.states <= CAP)))
        background, chart = component_charts(rows, phase)[int(inverted)]
        word = chart[2][0][0][1]
        span, search = recognized(word)
        observed = planted_width(h, phase)
        planted[observed] += multiplicity
        prices = None
        if span:
            assert observed == (span.width, span.changes)
            def compile_variant(**settings):
                return interval_plan(word, span, background, 0, Work(None, steps=search), **settings)
            current = compile_variant()
            seq = cross_component_plan(rows, phase, 0, charts=((background, chart),))
            assert dict(current.profiles_and_weights()) == seq.terms
            assert current.bias() == seq.bias() == expected_bias
            generic = compile_variant(short=False) if current.short_kernels else current
            shallow = compile_variant(recursive=False)
            for ablated in (generic, shallow):
                assert dict(ablated.profiles_and_weights()) == seq.terms and ablated.bias() == expected_bias
            prices = [current.states, generic.states, shallow.states, seq.states]
            group = groups.setdefault(observed, dict(totals=Counter(), minimum=None, maximum=0))
            group["totals"].update(dict(labels=multiplicity, before=multiplicity*(old.states <= CAP),
                                        new=multiplicity*(new.states <= CAP < old.states),
                                        interval_fit=multiplicity*(current.states <= CAP),
                                        generic_fit=multiplicity*(generic.states <= CAP),
                                        supplied_kernel_fit=multiplicity*(current.states-current.kernel_build_steps <= CAP),
                                        shallow_fit=multiplicity*(shallow.states <= CAP)))
            if group["minimum"] is None or current.states < group["minimum"]["prices"][0]:
                group["minimum"] = dict(phase=phase, prices=prices, resources=details(current))
            group["maximum"] = max(group["maximum"], current.states)
        whole.update((json.dumps([phase, multiplicity, old.states, new.states, prices, digest(expected)])+"\n").encode())
    assert totals["verified"] == 1 << n
    for w in range(2, h//2+1):
        for k in range(2, w+1):
            assert planted[w, k] == (1 << h)*h*comb(w-2, k-2)
    return dict(points=n, inverted=inverted, totals=totals, groups=[dict(width=w, changes=k, **g)
                for (w, k), g in sorted(groups.items())], sha256=whole.hexdigest())


def independent_valuation(word, span):
    """Expand two half traces and the independent full cycle at x=2,y=3."""
    n, h = len(word), len(word)//2
    word = word[span.cut:]+word[:span.cut]
    left, right = word[:h], word[h:]
    work, radix = Work(None), 1 << (2*n).bit_length()
    product = Counter(_join(_segment_trace(left, radix, work), _segment_trace(right, radix, work), work))
    product.subtract(_segment_trace(word, radix, work))
    coefficients = Counter()
    for key, v in product.items():
        a, b = divmod(key//radix**2, radix)
        coefficients[key % radix] += v*2**a*3**b
    p = h-span.width+1
    first = next((j, layer) for j in range(n+1)
                 if (layer := sum(v*comb(t, j) for t, v in coefficients.items() if t >= j)))
    leading = 4
    for i, (l, r) in enumerate(zip(left, right)):
        x = 2 if l & 2 else 3
        s, t = 1-2*(l & 1), 1-2*(r & 1)
        leading *= s*x if i < p or i == h-1 else (s+x)*(t+x)
    assert first == (p, leading)
    return dict(order=p, leading_at_2_3=leading)


def scaling():
    records = []
    for h in (4, 6, 8, 10, 12, 16, 24, 32):
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        rng = Random(9803+h)
        half = [rng.randrange(2) for _ in range(h)]
        for marks in sorted({(0, 1, 2), (0, 2, 3), (0, 1, 2, 3), tuple(range(h//2+1)), (0, h//3, 2*h//3)}):
            if len(marks) < 3:
                continue
            bits = half + [v ^ int(i in marks) for i, v in enumerate(half)]
            phase = phase_mask(bits)
            charts = component_charts(rows, phase)[:1]
            word = charts[0][1][2][0][0][1]
            selected, search = recognized(word)
            if selected is None:
                scan = Work(None, steps=search)
                span = interval_template(word, scan)
                search = scan.steps
            else:
                span = selected
            current = interval_plan(word, span, 1, 0, Work(None, steps=search))
            shallow = interval_plan(word, span, 1, 0, Work(None, steps=search), recursive=False)
            seq = cross_component_plan(rows, phase, 0, charts=charts)
            assert dict(current.profiles_and_weights()) == dict(shallow.profiles_and_weights()) == seq.terms
            rec = dict(points=2*h, phase=phase, planted_marks=marks, used_prior_template=(selected is None),
                       resources=details(current), shallow=shallow.states, sequential=seq.states,
                       valuation=independent_valuation(word, span))
            if h <= 16:
                assert current.bias() == seq.bias()
            if h <= 12:
                physical = physical_cross_walk(h, h, geometry(h, "long cycle"), phase)[0]
                width = 3*comb(2*h, 2)*(2*h-2)-comb(2*h, 2)-2*h-1
                assert ((1 << width)-current.bias())//2 == physical
                rec["physical_sha256"] = digest(physical)
            records.append(rec)
    return records


def kernel_obstructions():
    rows = []
    for w in (3, 4, 5, 8, 12, 16, 24, 32):
        left = tuple(2*int(i % 2 == 0) for i in range(w))
        right = tuple(t ^ 1 for t in left)
        radix = 1 << (4*w).bit_length()
        work = Work(None)
        kernel = local_kernel(left[1:], right[1:], radix, work)
        residue = Counter()
        for key, v in kernel.items():
            residue[divmod(key//radix**2, radix)] += v
        nx = sum(t == 2 for t in left[1:-1])
        ny = w-2-nx
        expected = {(2*i+int(left[-1] == 2), 2*j+int(left[-1] == 0)):
                    4*(-1)**(nx+ny-i-j)*comb(nx, i)*comb(ny, j)
                    for i in range(nx+1) for j in range(ny+1)}
        assert {k: v for k, v in residue.items() if v} == expected
        rows.append(dict(width=w, nonzero_residue_rows=len(expected), full_terms=len(kernel), build=work.steps))
    witnesses = []
    for middle in (1, 3):
        left = (2, 0, 2, 0, 2, 0)
        right = tuple(t ^ int(i in (0, middle, 5)) for i, t in enumerate(left))
        kernel = local_kernel(left[1:], right[1:], 64, Work(None))
        samples = []
        for z in (1, 2):
            total = 0
            for key, value in kernel.items():
                a, b = divmod(key//64**2, 64)
                total += value*2**a*3**b*z**(key % 64)
            samples.append(total)
        witnesses.append(dict(marks=[0, middle, 5], at_z_one=samples[0], at_z_two=samples[1]))
    assert witnesses[0]["at_z_one"] == witnesses[1]["at_z_one"]
    assert witnesses[0]["at_z_two"] != witnesses[1]["at_z_two"]
    return dict(consecutive=rows, interior_order=witnesses)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    cases = [raw(8, p, traced=p == 22441, cycle_windows=True, cycle_intervals=True)
             for p in (22441, 5429, 11182, 11114, 37, 5469, 21845, 307)]
    recodes = [raw(8, 22441, seed=seed, rename=names, transpose=t, invert=s, cycle_windows=True, cycle_intervals=True)
               for seed, names in ((37, None), (43, 919)) for t in (False, True) for s in (False, True)]
    for sign in (False, True):
        group = [v for v in recodes if v["inverted"] == sign]
        assert len({(v["current"], v["sha256"]) for v in group}) == 1
    report = dict(cap=CAP, census=[census(h) for h in (4, 5, 6, 7, 8)], inverted=census(8, True),
                  scaling=scaling(), obstructions=kernel_obstructions(), raw=cases, recodes=recodes)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
