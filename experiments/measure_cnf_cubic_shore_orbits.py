"""Price shore symmetry, terminal factor reuse and their ablations on identical signed cycles."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products
from .cnf_cubic_cross_components import Work, _finish, component_charts, cross_component_plan
from .cnf_cubic_marked_cycles import FoldStats, _fold, two_mark_template
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_periodic_cycles import periodic_cycle_plan, repetition
from .cnf_cubic_shore_orbits import ShoreOrbitPlan, _sector_program, shore_orbit_plan
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_grid_holes import inspect_incidence, physical_reference
from .measure_cnf_cubic_marked_cycles import changed_phase, phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP, pair_fixture
from .measure_cnf_cubic_point_classes import digest


def candidate(chart, *, recursive=True, clip=True, local_window=False, skip_zeros=False, background=1):
    word = chart[2][0][0][1]
    work = Work(None)
    if repetition(word, work):
        return None
    template = two_mark_template(word, work)
    if not template or template[0]:
        return None
    return shore_orbit_plan(word, template[1], background, 0, work, recursive=recursive, clip=clip,
                            local_window=local_window, skip_zeros=skip_zeros)


def resources(p):
    views = [v for _, _, rows in p.program for v in rows]
    distinct_steps = {id(v.steps): len(v.steps) for v in views}
    return dict(states=p.states, search=p.search, construction=p.construction, setup=p.setup, finish=p.evaluation,
                representatives=len(p.representatives), profiles=p.profiles, root_slots=p.root_slots,
                peak_table=p.peak_table, folds=p.folds, fold_depth=p.depth, row_views=len(views),
                distinct_inner_steps=sum(distinct_steps.values()), jump_types=sum(len(m) for _, m, _ in p.program),
                direct_seeds=sum(v.anchor[0] is None for v in views), left_sign=p.left_sign, right_sign=p.right_sign)


def ablations(chart, p, expected_bias):
    word = chart[2][0][0][1]
    n, h = len(word), len(word)//2
    radix = 1 << (2*n).bit_length()
    work = Work(None)
    assert repetition(word, work) is None
    _, marks = two_mark_template(word, work)
    full = _fold(word, marks, radix, work, FoldStats(), True)
    work.charge(3*len(full))
    weights = {}
    for key, w in full.items():
        a, b = divmod(key//radix**2, radix)
        weights[a, b, key % radix] = w
    tape, finish, members = _sector_program(n, weights, (1, 1), work, symmetric=False)
    assert members == p.profiles
    assert replace(p, program=tape).bias() == expected_bias
    # Give the old projection its reconstructed complete polynomial for free.
    direct = _finish(n, chart, p.background, 0, full, radix, Work(None, steps=p.construction))
    assert direct.bias() == p.bias() == expected_bias
    flat = candidate(chart, recursive=False, background=p.background)
    full_join = candidate(chart, clip=False, background=p.background)
    assert dict(flat.profiles_and_weights()) == dict(full_join.profiles_and_weights()) == direct.terms
    assert flat.bias() == full_join.bias() == expected_bias
    return dict(original_terminal_free_expansion=direct.states, terminal_moves_only=work.steps+finish,
                full_root_join=full_join.states, one_fold_level=flat.states)


def census(h, *, cycle_windows=False, controls=ablations, inverted=False):
    n = 2*h
    edges = geometry(h, "long cycle")
    if inverted:
        edges = set(combinations(range(n), 2)) - edges
    masks, signs, rows = chart_input(h, edges)
    foreground = physical_spectrum(h, edges)
    shift = ((1 << n)-1) if (comb(n, 2)-n+1) % 2 else 0
    width = 3*len(masks)*(n-2)-len(masks)-n-1
    totals, by_gap, winners, whole = Counter(), {}, [], sha256()
    for orbit in cycle_phases(h):
        phase, multiplicity = orbit[0], len(orbit)
        z = foreground[phase ^ shift]
        assert all(foreground[v ^ shift] == z for v in orbit)
        expected = physical_answer(n, z)
        background, chart = component_charts(rows, phase)[int(inverted)]
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        opts = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
                    two_mark_cycles=True, compile_limit=CAP)
        old = pair_sign_plan(*args, **opts, shore_orbits=cycle_windows)
        new = pair_sign_plan(*args, **opts, shore_orbits=True, cycle_windows=cycle_windows)
        for plan in (old, new):
            if plan.states <= CAP:
                assert ((1 << width)-plan.bias())//2 == expected
        assert old.states > CAP or new.states <= CAP
        totals.update(dict(verified=multiplicity, orbits=1, before=multiplicity*(old.states <= CAP),
                           after=multiplicity*(new.states <= CAP), increased=multiplicity*(old.states < new.states <= CAP)))
        p = candidate(chart, local_window=cycle_windows, skip_zeros=cycle_windows, background=background)
        data = None
        if p:
            direct = cross_component_plan(rows, phase, 0, charts=((background, chart),))
            assert dict(p.profiles_and_weights()) == direct.terms
            bias = (1 << width)-2*expected
            assert p.bias() == bias == direct.bias()
            word = chart[2][0][0][1]
            a, b = [i for i in range(h) if word[i] != word[i+h]]
            gap = min(b-a, h-(b-a))
            data = controls(chart, p, bias)
            g = by_gap.setdefault(str(gap), Counter())
            g["eligible"] += multiplicity
            g["prior_fit"] += multiplicity*(old.states <= CAP)
            g["orbit_fit"] += multiplicity*(p.states <= CAP)
            g["new_fit"] += multiplicity*(new.states <= CAP < old.states)
            for k, v in data.items():
                g[k+"_fit"] += multiplicity*(v <= CAP)
            g["min_price"] = min(g.get("min_price", p.states), p.states)
            g["max_price"] = max(g["max_price"], p.states)
            if new.states <= CAP < old.states:
                winners.append(dict(phase=phase, multiplicity=multiplicity, gap=gap, resources=resources(p),
                                    ablations=data, sha256=digest(expected)))
        whole.update((json.dumps([phase, multiplicity, old.states, new.states, data, digest(expected)])+"\n").encode())
    assert totals["verified"] == 1 << n
    return dict(n=n, totals=totals, half_gaps=by_gap, gains=winners, sha256=whole.hexdigest())


def raw(h, phase, *, seed=5119, rename=None, transpose=False, invert=False, traced=False, cycle_windows=False,
        cycle_intervals=False, split_intervals=False, half_squares=False, cycle_cuts=False, run_powers=False, tile_words=False,
        nested_tiles=False):
    n = 2*h
    edges = geometry(h, "long cycle")
    names = list(range(n)) if rename is None else Random(rename).sample(range(n), n)
    encoded = {tuple(sorted((names[a], names[b]))) for a, b in edges}
    mapped = sum(((phase >> i) & 1) << j for i, j in enumerate(names))
    timings = {}

    def run(label, action, memory=False):
        if memory:
            value, timings[label] = profile(action)
        else:
            start = perf_counter()
            value = action()
            timings[label] = dict(seconds=round(perf_counter()-start, 6))
        return value

    f = run("encode", lambda: pair_fixture(n, encoded, invert, mapped, 0, seed, transpose))
    if invert:
        physical = run("physical_subsets", lambda: physical_reference(
            comb(n, 2), n, f.reference_cells, f.reference_targets, f.reference_side, None))
    else:
        physical = run("physical_walk", lambda: physical_cross_walk(h, h, edges, phase)[0])
    prior_flags = dict(shore_orbits=cycle_windows, cycle_windows=cycle_intervals,
                       cycle_intervals=split_intervals, split_intervals=half_squares, half_squares=cycle_cuts,
                       cycle_cuts=run_powers, run_powers=tile_words, tile_words=nested_tiles, nested_tiles=False, edited_tiles=False)
    current_flags = dict(shore_orbits=True, cycle_windows=cycle_windows,
                         cycle_intervals=cycle_intervals, split_intervals=split_intervals, half_squares=half_squares,
                         cycle_cuts=cycle_cuts, run_powers=run_powers, tile_words=tile_words, nested_tiles=nested_tiles, edited_tiles=False)
    old = run("prior_raw", lambda: count_products(f.width, f.blocks, max_states=CAP, **prior_flags), traced)
    new = run("current_raw", lambda: count_products(f.width, f.blocks, max_states=CAP, **current_flags), traced)
    for result in (old, new):
        assert result.count == (physical if result.states_needed <= CAP else None)
    if traced:
        run("verify_hidden_labels", lambda: inspect_incidence(f.blocks, f.cells, f.absent, f.axis_phases))
    rows = chart_input(h, encoded)[2]
    if invert:
        rows = [r ^ ((1 << n)-1) ^ (1 << i) for i, r in enumerate(rows)]
    charts = run("graph_to_words", lambda: component_charts(rows, mapped))
    opts = dict(charts=charts, two_mark_cycles=True)
    prior = run("prior_setup", lambda: periodic_cycle_plan(rows, mapped, 0, **opts, **prior_flags), traced)
    if prior:
        assert ((1 << f.width)-run("prior_finish", prior.bias, traced))//2 == physical
    p = run("current_setup", lambda: periodic_cycle_plan(rows, mapped, 0, **opts, **current_flags), traced)
    if p:
        assert ((1 << f.width)-run("current_finish", p.bias, traced))//2 == physical
    audit = []
    bounded = periodic_cycle_plan(rows, mapped, 0, **opts, **current_flags, compile_limit=CAP, audit=audit)
    if not bounded or bounded.states > CAP:
        cross_component_plan(rows, mapped, 0, charts=charts, compile_limit=CAP, audit=audit)
    return dict(points=n, phase=phase, seed=seed, rename=rename, transpose=transpose, inverted=invert,
                blocks=len(f.blocks), width=f.width, previous=old.states_needed, current=new.states_needed,
                route=new.route, prior_route=old.route, visited=new.states_visited, attempts=audit,
                resources=resources(p) if isinstance(p, ShoreOrbitPlan) else None,
                sha256=digest(physical), timings=timings)


def scaling():
    records = []
    for h in (4, 6, 8, 10, 12, 16, 24, 32):
        edges = geometry(h, "long cycle")
        rows = chart_input(h, edges)[2]
        base = tuple(Random(144+h).sample(range(h), h))
        bits = [x % 2 for x in base]*2
        for d in (1, 2, h//2):
            edited = bits.copy()
            for at in (0,d):
                edited[at] ^= 1
            phase = phase_mask(edited)
            ch = component_charts(rows, phase)[:1]
            p = candidate(ch[0][1])
            seq = cross_component_plan(rows, phase, 0, charts=ch)
            old = periodic_cycle_plan(rows, phase, 0, charts=ch, two_mark_cycles=True)
            assert old.terms == seq.terms
            if p:
                assert dict(p.profiles_and_weights()) == seq.terms
            record = dict(points=2*h, phase=phase, distance=d, prior=old.states, sequential=seq.states,
                          orbit=resources(p) if p else None)
            if h <= 16 and p:
                bias = p.bias()
                assert bias == seq.bias()
                if h <= 12:
                    physical = physical_cross_walk(h, h, edges, phase)[0]
                    width = 3*comb(2*h, 2)*(2*h-2)-comb(2*h, 2)-2*h-1
                    assert ((1 << width)-bias)//2 == physical
                    record["physical_sha256"] = digest(physical)
            records.append(record)
    return records


def adjacent_edge_law():
    out = []
    for h in (4, 6, 8, 10, 12, 16, 24, 32):
        n = 2*h
        edges = geometry(h, "long cycle")
        rows = chart_input(h, edges)[2]
        charts = component_charts(rows, 0)[:1]
        uniform = cross_component_plan(rows, 0, 0, charts=charts)
        samples = []
        for distance in (1, 3):
            phase = changed_phase((0, 0), h, (0, distance))
            charts = component_charts(rows, phase)[:1]
            signed = cross_component_plan(rows, phase, 0, charts=charts)
            predicted = {}
            bound = (h-1)//4
            witnesses = set()
            for key, count in uniform.terms.items():
                i, one, two = key
                a = (one+2*two-2*i)//(h-1)
                b, t = i-a, two-comb(a, 2)
                weight, remainder = divmod((h-2*i+2*t)*count, h)
                assert remainder == 0
                if weight:
                    predicted[key] = weight
                if a+b-t <= bound and 0 <= t <= min(a,b):
                    assert signed.terms.get(key, 0) > 0
                    witnesses.add((a,b,t))
            assert len(witnesses) == comb(bound+3, 3)
            matches = predicted == signed.terms
            assert matches == (distance == 1)
            p = candidate(charts[0][1])
            assert p and dict(p.profiles_and_weights()) == signed.terms
            samples.append(dict(distance=distance, edge_formula_matches=matches, profiles=len(signed.terms),
                                representatives=len(p.representatives), witness_orbits=len(witnesses)))
        out.append(dict(points=n, samples=samples))
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    cases = [raw(8, p, traced=p == 5463) for p in (5463, 22365, 5973, 6997, 24405, 37, 21845, 307,
                                                     changed_phase((0, 0, 1, 1), 4, (0, 1, 2)))]
    recodes = [raw(8, 5463, seed=seed, rename=names, transpose=t, invert=s)
               for seed, names in ((37, None), (43, 919)) for t in (False, True) for s in (False, True)]
    for sign in (False, True):
        assert len({(v["current"],v["sha256"]) for v in recodes if v["inverted"] == sign}) == 1
    report = dict(cap=CAP, census=[census(h) for h in (4, 5, 6, 7, 8)],
                  scaling=scaling(), adjacent_edge_law=adjacent_edge_law(), raw=cases, recodes=recodes)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
