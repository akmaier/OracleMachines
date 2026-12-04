"""Measure recursive two-mark closure on signed cycles under the existing counting tariff."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products
from .cnf_cubic_cross_components import Work, component_charts, cross_component_plan
from .cnf_cubic_marked_cycles import TwoMarkCyclePlan, two_mark_plan, two_mark_template
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_periodic_cycles import periodic_cycle_plan, repetition
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_grid_holes import inspect_incidence, physical_reference
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP, pair_fixture
from .measure_cnf_cubic_point_classes import digest


def phase_mask(bits):
    h = len(bits)//2
    return sum((bits[2*i] << i) | (bits[2*i+1] << (h+(i+1) % h)) for i in range(h))


def planted_templates(n):
    return {phase_mask(bits*(n//p)) for p in range(2, n//2+1, 2) if n % p == 0
            for bits in product(range(2), repeat=p)}


def describe(plan):
    if not isinstance(plan, TwoMarkCyclePlan):
        return None
    return dict(period=plan.period, gaps=plan.gaps, states=plan.states, search=plan.search, setup=plan.setup,
                evaluation=plan.evaluation, profiles=len(plan.terms), folds=plan.folds, fold_depth=plan.depth,
                longest_arc=plan.longest_arc, recurrence_steps=plan.recurrence_steps, seed_traces=plan.seed_traces,
                local_builds=plan.local_builds, products=plan.joins, peak_table=plan.peak_table,
                saved_sibling_entries=plan.saved_siblings)


def shore_orbits(h, phase, terms):
    """Independently check the two shore-complement identities on all coefficients."""
    support = {}
    for (i, one, two), weight in terms.items():
        a, rem = divmod(one+2*two-2*i, h-1)
        assert not rem
        support[a, i-a, two-comb(a, 2)] = weight
    left_sign = (-1)**((phase & ((1 << h)-1)).bit_count())
    right_sign = (-1)**((phase >> h).bit_count())
    representatives = set()
    for (a, b, t), weight in support.items():
        left, right = (h-a, b, 2*b-t), (a, h-b, 2*a-t)
        both = h-a, h-b, 2*h-2*(a+b)+t
        assert support[left] == left_sign*weight and support[right] == right_sign*weight
        assert support[both] == left_sign*right_sign*weight
        representatives.add(min((a, b, t), left, right, both))
    return len(representatives)


def census(h):
    n = 2*h
    edges = geometry(h, "long cycle")
    masks, signs, rows = chart_input(h, edges)
    width = 3*len(masks)*(n-2)-n-len(masks)-1
    spectrum = physical_spectrum(h, edges)
    shift = ((1 << n)-1) if (comb(n, 2)-n+1) % 2 else 0
    templates = planted_templates(n)
    totals, groups, distances = Counter(), {}, {}
    newly_fit, fingerprint = [], sha256()
    for orbit in cycle_phases(h):
        phase = orbit[0]
        size = len(orbit)
        known_distance = min((phase ^ v).bit_count() for v in templates)
        charts = component_charts(rows, phase)
        foreground = charts[:1]
        plan = periodic_cycle_plan(rows, phase, 0, charts=foreground, two_mark_cycles=True)
        assert bool(plan) == (known_distance <= 2)
        assert isinstance(plan, TwoMarkCyclePlan) == (known_distance == 2)
        expected = physical_answer(n, spectrum[phase ^ shift])
        assert all(spectrum[m ^ shift] == spectrum[phase ^ shift] for m in orbit)
        sequential = cross_component_plan(rows, phase, 0, charts=foreground)
        assert ((1 << width)-sequential.bias())//2 == expected
        if plan:
            assert plan.terms == sequential.terms
            assert ((1 << width)-plan.bias())//2 == expected
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        options = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True, compile_limit=CAP)
        old = pair_sign_plan(*args, **options)
        new = pair_sign_plan(*args, **options, two_mark_cycles=True)
        for choice in (old, new):
            if choice.states <= CAP:
                assert ((1 << width)-choice.bias())//2 == expected
        assert old.states > CAP or new.states <= CAP
        category = str(known_distance) if known_distance <= 2 else "3+"
        bucket = groups.setdefault(category, Counter())
        bucket["labeled"] += size
        bucket["old_fit"] += size*(old.states <= CAP)
        bucket["fit"] += size*(new.states <= CAP)
        totals.update(dict(labeled=size, orbits=1, old_fit=size*(old.states <= CAP), fit=size*(new.states <= CAP),
                           two_mark_routes=size*(new.route == TwoMarkCyclePlan.route and new.states <= CAP)))
        totals["higher_admitted_price"] += size*(old.states < new.states <= CAP)
        entry = None
        if isinstance(plan, TwoMarkCyclePlan):
            chart = charts[0][1]
            word = chart[2][0][0][1]
            work = Work(None)
            assert repetition(word, work) is None
            template = two_mark_template(word, work)
            symmetries = shore_orbits(h, phase, plan.terms)
            flat = two_mark_plan(word, template, chart, 1, 0, work, recursive=False)
            assert flat.terms == plan.terms
            if plan.gaps:
                group = "odd copies"
            else:
                a, b = template[1]
                group = str(min(b-a, h-(b-a)))
            cases = distances.setdefault(group, Counter())
            cases["labeled"] += size
            cases["marked_fit"] += size*(plan.states <= CAP)
            cases["without_recursive_folds_fit"] += size*(flat.states <= CAP)
            cases["min"] = min(cases.get("min", plan.states), plan.states)
            cases["max"] = max(cases["max"], plan.states)
            cases["min_profiles"] = min(cases.get("min_profiles", len(plan.terms)), len(plan.terms))
            cases["projection_alone_over_cap"] += size*(23*len(plan.terms)+3*(h+1)+3*(n+1)+2 > CAP)
            cases["min_shore_orbits"] = min(cases.get("min_shore_orbits", symmetries), symmetries)
            cases["max_shore_orbits"] = max(cases["max_shore_orbits"], symmetries)
            cases["evaluation_alone_over_cap"] += size*(plan.evaluation > CAP)
            entry = dict(states=plan.states, without_recursive_folds=flat.states, gap_category=group,
                         shore_orbits=symmetries)
        if new.states <= CAP < old.states:
            assert isinstance(plan, TwoMarkCyclePlan) or h == 4
            newly_fit.append(dict(phase=phase, multiplicity=size, marked=entry, current=new.states,
                                  sequential=sequential.states, sha256=digest(expected)))
        fingerprint.update((json.dumps([phase, size, category, old.states, new.states, entry, digest(expected)])+"\n").encode())
    assert totals["labeled"] == 1 << n
    return dict(points=n, totals=totals, minimum_template_distance=groups, half_gap_or_odd=distances,
                newly_fit=newly_fit, orbit_digest=fingerprint.hexdigest())


def changed_phase(segment, copies, flips):
    bits = list(segment)*copies
    for i in flips:
        bits[i] ^= 1
    return phase_mask(bits)


def scaling():
    records = []
    # Vary segment length, gap between markers and copy count at fixed binary boundary.
    for segment, copies in [((0, 0, 1, 1), q) for q in (3, 4, 5, 6, 8, 12, 16)] + [
            ((0, 1), 7), ((1, 0, 1, 1, 0, 0), 5), ((1, 0, 1, 1, 0, 0), 7)]:
        n = len(segment)*copies
        h = n//2
        edges = geometry(h, "long cycle")
        rows = chart_input(h, edges)[2]
        for distance in sorted({1, 2, 3, len(segment), h-1, h}):
            phase = changed_phase(segment, copies, (0, distance))
            charts = component_charts(rows, phase)[:1]
            before = periodic_cycle_plan(rows, phase, 0, charts=charts)
            plan = periodic_cycle_plan(rows, phase, 0, charts=charts, two_mark_cycles=True)
            sequential = cross_component_plan(rows, phase, 0, charts=charts)
            assert plan.terms == sequential.terms
            record = dict(segment=segment, copies=copies, points=n, marker_distance=distance, phase=phase,
                          prior_states=before.states if before else None, states=plan.states, route=plan.route,
                          sequential=sequential.states, resources=describe(plan))
            if n <= 24:
                physical = physical_cross_walk(h, h, edges, phase)[0]
                width = 3*comb(n, 2)*(n-2)-comb(n, 2)-n-1
                assert ((1 << width)-plan.bias())//2 == physical
                record["physical_sha256"] = digest(physical)
            records.append(record)
    return records


def raw(h, phase, seed=5119, rename=None, transpose=False, invert=False, trace=False):
    n = 2*h
    edges = geometry(h, "long cycle")
    names = list(range(n)) if rename is None else Random(rename).sample(range(n), n)
    mapped = sum(((phase >> i) & 1) << v for i, v in enumerate(names))
    encoded = {tuple(sorted((names[a], names[b]))) for a, b in edges}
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
    old = run("previous_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP, two_mark_cycles=False), trace)
    result = run("current_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP, shore_orbits=False), trace)
    for answer in (old, result):
        assert answer.count == (physical if answer.states_needed <= CAP else None)
    if trace:
        run("recover_and_verify_hidden_geometry", lambda: inspect_incidence(f.blocks, f.cells, f.absent, f.axis_phases))
    rows = chart_input(h, encoded)[2]
    if invert:
        rows = [r ^ ((1 << n)-1) ^ (1 << i) for i, r in enumerate(rows)]
    charts = run("signed_graph_to_words", lambda: component_charts(rows, mapped))
    plan = run("marked_setup", lambda: periodic_cycle_plan(rows, mapped, 0, charts=charts, two_mark_cycles=True), trace)
    if plan:
        bias = run("marked_finish", plan.bias, trace)
        assert ((1 << f.width)-bias)//2 == physical
    sequential = run("sequential_setup", lambda: cross_component_plan(rows, mapped, 0, charts=charts), trace)
    assert ((1 << f.width)-run("sequential_finish", sequential.bias, trace))//2 == physical
    attempts, subsequent = [], []
    bounded = periodic_cycle_plan(rows, mapped, 0, charts=charts, two_mark_cycles=True, compile_limit=CAP, audit=attempts)
    if bounded is None or bounded.states > CAP:
        cross_component_plan(rows, mapped, 0, charts=charts, compile_limit=min(CAP, bounded.states) if bounded else CAP,
                             audit=subsequent)
    symmetry_count = None
    if isinstance(plan, TwoMarkCyclePlan) and not invert:
        planted = chart_input(h, edges)[2]
        original = periodic_cycle_plan(planted, phase, 0, charts=component_charts(planted, phase)[:1], two_mark_cycles=True)
        symmetry_count = shore_orbits(h, phase, original.terms)
    return dict(points=n, phase=phase, seed=seed, rename=rename, transpose=transpose, inverted=invert,
                blocks=len(f.blocks), physical_bits=f.width, previous=old.states_needed, current=result.states_needed,
                route=result.route, visited=result.states_visited, sequential=sequential.states, resources=describe(plan),
                attempts=attempts, sequential_attempts=subsequent, shore_orbits=symmetry_count, physical_sha256=digest(physical), timings=timings)


def raw_panel():
    examples = [(8, p) for p in (5973, 6997, 5463, 22365, 24405, 37, 21845, 307)]
    examples.extend(((6, 469), (6, 1351), (8, changed_phase((0, 0, 1, 1), 4, (0, 1, 2)))))
    examples.extend((h, changed_phase(base, q, (0, d))) for h, base, q, d in
                    ((5, (0, 1), 5, 1), (7, (0, 1), 7, 4), (10, (0, 0, 1, 1), 5, 3)))
    cases = [raw(h, p, trace=(p == 5973)) for h, p in examples]
    recoded = [raw(8, 5973, seed=seed, rename=name, transpose=t, invert=s)
               for seed, name in ((37, None), (43, 919)) for t in (False, True) for s in (False, True)]
    for s in (False, True):
        group = [r for r in recoded if r["inverted"] == s]
        assert len({(r["physical_sha256"], r["current"], r["route"]) for r in group}) == 1
    return dict(cases=cases, reencodings=recoded)


def replay_archive():
    source = Path(__file__).parent / "results/cnf-cubic-periodic-cycles/build.json"
    previous = json.loads(source.read_text())
    out = []
    for group in ("cases", "reencodings"):
        for r in previous[group]:
            n, phase = r["points"], r["phase"]
            names = list(range(n)) if r["rename"] is None else Random(r["rename"]).sample(range(n), n)
            edges = {tuple(sorted((names[a], names[b]))) for a, b in geometry(n//2, r["shape"])}
            masks, signs, _ = chart_input(n//2, edges)
            if r["inverted"]:
                signs ^= (1 << len(masks))-1
            renamed = sum(((phase >> i) & 1) << j for i, j in enumerate(names))
            args = len(masks), n, (signs << 1) | (renamed << (len(masks)+1)), masks
            options = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
                           compile_limit=CAP)
            old = pair_sign_plan(*args, **options)
            new = pair_sign_plan(*args, **options, two_mark_cycles=True)
            assert old.states == r["price"]
            if new.states <= CAP:
                assert ((1 << r["width"])-new.bias())//2 == int(r["expected_hex"], 16)
            assert old.states > CAP or new.states <= CAP
            out.append(dict(group=group, points=n, phase=phase, shape=r["shape"], seed=r["seed"], rename=r["rename"],
                            transpose=r["transpose"], inverted=r["inverted"], previous=old.states, current=new.states,
                            route=new.route, sha256=r["sha256"]))
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = dict(cap=CAP, census=[census(h) for h in (4, 5, 6, 7, 8)], scaling=scaling(), raw=raw_panel(),
                  prior_chart_replay=replay_archive())
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
