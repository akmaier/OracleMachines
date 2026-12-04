"""Measure trace powers of recovered signed cycles, with exact and near-period controls."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products
from .cnf_cubic_cross_components import component_charts, cross_component_plan
from .cnf_cubic_pair_signs import pair_incidence, pair_sign_plan
from .cnf_cubic_periodic_cycles import periodic_cycle_plan
from .cnf_cubic_point_classes import signed_neighbors
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_grid_holes import inspect_incidence, physical_reference
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP, enumerate_points, pair_fixture
from .measure_cnf_cubic_point_classes import digest


def period_oracle(h, phase):
    # Traverse the known planted cycle. Enumerate all one-bit repairs, then
    # compare the original or repaired bit string with its rotation.
    word = 0
    for i in range(h):
        word |= ((phase >> i) & 1) << (2*i)
        word |= ((phase >> (h+(i+1) % h)) & 1) << (2*i+1)
    n = 2*h
    for p in range(2, n//2+1, 2):
        if n % p:
            continue
        for bit in (0, *(1 << i for i in range(n))):
            w = word ^ bit
            rotated = (w >> p) | ((w & ((1 << p)-1)) << (n-p))
            if w == rotated:
                return p, bool(bit)
    return None


def summary(p):
    if p is None:
        return None
    return dict(period=len(p.repetition.segment), segment=p.repetition.segment, copies=p.repetition.copies,
                defect=p.repetition.defect, states=p.states, setup=p.setup, finish=p.evaluation,
                period_search=p.period_search, profiles=len(p.terms), traces_built=p.local_builds,
                products=p.joins, cached_power_entries=p.power_entries, peak_single_table=p.peak_table)


def census(h):
    k = 2*h
    edges = geometry(h, "long cycle")
    masks, signs, rows = chart_input(h, edges)
    spectrum = physical_spectrum(h, edges)
    shift = ((1 << k)-1) if (comb(k, 2)-k+1) % 2 else 0
    width = 3*len(masks)*(k-2)-1-k-len(masks)
    by_repeat, records, totals = {}, sha256(), Counter()
    candidates = []
    for group in cycle_phases(h):
        phase = group[0]
        charts = component_charts(rows, phase)
        p = periodic_cycle_plan(rows, phase, 0, charts=charts)
        known = period_oracle(h, phase)
        assert known == ((len(p.repetition.segment), p.repetition.defect is not None) if p else None)
        sequential = cross_component_plan(rows, phase, 0, charts=charts)
        literal = spectrum[phase ^ shift]
        assert all(spectrum[v ^ shift] == literal for v in group)
        expected = physical_answer(k, literal)
        assert ((1 << width)-sequential.bias())//2 == expected
        twist = (signs << 1) | (phase << (len(masks)+1))
        old = pair_sign_plan(len(masks), k, twist, masks, point_classes=True, matched_pairs=True,
                             cross_components=True, compile_limit=CAP)
        new = pair_sign_plan(len(masks), k, twist, masks, point_classes=True, matched_pairs=True,
                             cross_components=True, periodic_cycles=True, compile_limit=CAP)
        if new.states <= CAP:
            assert ((1 << width)-new.bias())//2 == expected
        category = "no repeat"
        if p:
            assert ((1 << width)-p.bias())//2 == expected
            separate = periodic_cycle_plan(rows, phase, 0, charts=charts, share_boundary=False)
            assert separate.bias() == p.bias()
            category = f"{known[0]} " + ("one defect" if known[1] else "exact")
            candidates.append(dict(phase=phase, labeled=len(group), period=known[0], defect=known[1],
                                   steps=p.states, profiles=len(p.terms), sequential=sequential.states,
                                   separate_traces=separate.states, public_chart_route=new.route, sha256=digest(expected)))
            totals["recognized"] += len(group)
            totals["period_fit"] += len(group)*(p.states <= CAP)
            totals["separate_fit"] += len(group)*(separate.states <= CAP)
        row = by_repeat.setdefault(category, Counter())
        row["labeled"] += len(group)
        row["orbits"] += 1
        row["fit"] += len(group)*bool(p and p.states <= CAP)
        row["previous_fit"] += len(group)*(old.states <= CAP)
        if p:
            row["min"] = min(row.get("min", p.states), p.states)
            row["max"] = max(row["max"], p.states)
        totals["checked"] += len(group)
        totals["orbits"] += 1
        totals["old_fit"] += len(group)*(old.states <= CAP)
        totals["current_fit"] += len(group)*(new.states <= CAP)
        totals["newly_fit"] += len(group)*(new.states <= CAP < old.states)
        assert old.states > CAP or new.states <= CAP
        records.update((json.dumps([phase, len(group), category, old.states, new.states, digest(expected)])+"\n").encode())
    assert totals["checked"] == 1 << k
    return dict(points=k, totals=totals, groups=by_repeat, candidates=candidates, sha256=records.hexdigest())


def raw(h, phase, *, seed=5119, rename=None, transpose=False, invert=False, shape="long cycle", traced=False):
    k = 2*h
    edges = geometry(h, shape)
    perm = list(range(k)) if rename is None else Random(rename).sample(range(k), k)
    encoded = {tuple(sorted((perm[a], perm[b]))) for a, b in edges}
    mapped_phase = sum(((phase >> i) & 1) << v for i, v in enumerate(perm))
    timings = {}

    def run(label, action):
        if traced:
            result, timings[label] = profile(action)
        else:
            start = perf_counter()
            result = action()
            timings[label] = dict(seconds=perf_counter()-start)
        return result

    f = run("encode", lambda: pair_fixture(k, encoded, invert, mapped_phase, 0, seed, transpose))
    physical = oracle = None
    if not invert and shape != "degree three":
        physical, oracle = run("supplied_physical_walk", lambda: physical_cross_walk(h, h, edges, phase))
    if k <= 12 or physical is None:
        literal = run("physical_subsets", lambda: physical_reference(
            comb(k, 2), k, f.reference_cells, f.reference_targets, f.reference_side, None))
        assert physical is None or physical == literal
        physical = literal
    old = run("previous_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP, periodic_cycles=False))
    result = run("current_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP, two_mark_cycles=False))
    for answer in (old, result):
        assert answer.count == (physical if answer.states_needed <= CAP else None)

    chart = run("recover_and_check_chart", lambda: inspect_incidence(f.blocks, f.cells, f.absent, f.axis_phases))
    points, phase_chart, pairs, sign_chart = pair_incidence(*chart)
    rows = signed_neighbors(points, pairs, sign_chart)
    charts = run("recover_shores_and_words", lambda: component_charts(rows, phase_chart))
    p = run("periodic_setup", lambda: periodic_cycle_plan(rows, phase_chart, 0, charts=charts))
    sequential = run("sequential_setup", lambda: cross_component_plan(rows, phase_chart, 0, charts=charts))
    if sequential:
        assert ((1 << f.width)-run("sequential_finish", sequential.bias))//2 == physical
    if shape == "long cycle":
        assert period_oracle(h, phase) == ((len(p.repetition.segment), p.repetition.defect is not None) if p else None)
    if p:
        assert ((1 << f.width)-run("periodic_finish", p.bias))//2 == physical
        assert p.states > CAP or result.count == physical
    incumbent = pair_sign_plan(*chart, point_classes=True, matched_pairs=True)
    limit = min(incumbent.states, CAP) if incumbent else CAP
    periodic_audit, sequential_audit = [], []
    bounded = periodic_cycle_plan(rows, phase_chart, 0, compile_limit=limit, audit=periodic_audit, charts=charts)
    if bounded is None or bounded.states > limit:
        cross_component_plan(rows, phase_chart, 0, compile_limit=limit, audit=sequential_audit, charts=charts)
    if result.route == "periodic_cycle_weights":
        assert result.states_needed == bounded.states
    gray, _, price = run("gray_chart", lambda: enumerate_points(
        k, f.original_masks, mapped_phase, f.pair_phase, 0, None if k <= 16 else CAP))
    if k <= 16:
        assert gray == physical
    return dict(points=k, shape=shape, phase=phase, seed=seed, rename=rename, transpose=transpose, inverted=invert,
                blocks=len(f.blocks), width=f.width, previous=old.states_needed, previous_route=old.route,
                price=result.states_needed, visited=result.states_visited, route=result.route, periodic=summary(p),
                sequential=sequential.states if sequential else None, gray=price, gray_exact=k <= 16,
                periodic_audit=periodic_audit, sequential_audit=sequential_audit, oracle=oracle,
                expected_hex=hex(physical), sha256=digest(physical), timings=timings)


def raw_panel():
    cases = []
    for h in (4, 6, 8, 10, 12):
        balanced = (1 << (2*h))//3
        phases = (0, balanced, balanced ^ 1, 37) if h < 12 else (balanced,)
        for phase in phases:
            cases.append(raw(h, phase, traced=(h == 6 and phase == balanced)))
    cases.extend(raw(8, phase) for phase in (153, 307, 13143))
    cases.extend(raw(6, 1365, shape=s) for s in ("long path", "squares", "degree three"))
    recoded = [raw(8, 307, seed=seed, rename=perm, transpose=t, invert=s)
               for seed, perm in ((37, None), (43, 919)) for t in (False, True) for s in (False, True)]
    for s in (False, True):
        group = [r for r in recoded if r["inverted"] == s]
        assert len({(r["sha256"], r["price"], r["route"]) for r in group}) == 1
    return dict(cases=cases, reencodings=recoded)


def scaling():
    out = []
    for h in (4, 6, 8, 10, 12, 14, 16, 20, 24, 32):
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        balanced = (1 << (2*h))//3
        phases = (0, balanced, balanced ^ 1) if h <= 16 else (balanced, balanced ^ 1)
        for phase in phases:
            charts = component_charts(rows, phase)
            p = periodic_cycle_plan(rows, phase, 0, charts=charts)
            seq = cross_component_plan(rows, phase, 0, charts=charts)
            assert p.terms == seq.terms or p.bias() == seq.bias()
            if phase == balanced:
                assert len(p.terms) >= (h//2+1)**2
            out.append(dict(points=2*h, phase=phase, periodic=summary(p), sequential=seq.states))
    return out


def two_defects():
    fib = [0, 1]
    for _ in range(32):
        fib.append(fib[-1]+fib[-2])
    panel = []
    for n in (8, 12, 16, 20, 24, 28, 32):
        h = n//2
        edges = geometry(h, "long cycle")
        rows = chart_input(h, edges)[2]
        width = 3*comb(n, 2)*(n-2) - comb(n, 2)-n-1
        values = []
        for d in range(2, h+1, 2):
            phase = 1 | (1 << (d//2))
            # Fix the original foreground for the independent-set specialization.
            charts = component_charts(rows, phase)[:1]
            seq = cross_component_plan(rows, phase, 0, charts=charts)
            signed = 0
            for (i, one, two), w in seq.terms.items():
                a, rem = divmod(one+2*two-2*i, h-1)
                assert rem == 0
                if two == comb(a, 2):
                    signed += w
            exact = fib[n-1]+fib[n+1]-4*fib[n-1]+4*fib[d-1]*fib[n-d-1]
            assert exact == signed
            count = ((1 << width)-seq.bias())//2
            independent, _ = physical_cross_walk(h, h, edges, phase)
            assert count == independent
            values.append(dict(distance=d, signed_independent_sets=signed, count_sha256=digest(count)))
        assert len({v["count_sha256"] for v in values}) == len(values)
        assert all(a["signed_independent_sets"] > b["signed_independent_sets"] for a, b in zip(values, values[1:]))
        panel.append(dict(points=n, distances=values))
    return panel


def replay_archive(measured):
    source = Path(__file__).parent / "results/cnf-cubic-cross-components/build.json"
    prior = json.loads(source.read_text())

    def key(r, inverted):
        return (r["points"], r["shape"], r["phase"], r["seed"], r["rename"], r["transpose"], r[inverted])

    ours = {key(r, "inverted"): r for group in ("cases", "reencodings") for r in measured[group]}
    out = {}
    for group in ("cases", "reencodings"):
        out[group] = []
        for r in prior[group]:
            identity = key(r, "invert")
            n, shape, phase, seed, rename, transposed, invert = identity
            same = ours.get(identity)
            if same is not None:
                assert same["sha256"] == r["sha256"] and same["previous"] == r["price"]
                price, route = same["price"], same["route"]
            else:
                names = list(range(n)) if rename is None else Random(rename).sample(range(n), n)
                edges = {tuple(sorted((names[a], names[b]))) for a, b in geometry(n//2, shape)}
                phases = sum(((phase >> i) & 1) << v for i, v in enumerate(names))
                f = pair_fixture(n, edges, invert, phases, 0, seed, transposed)
                result = count_products(f.width, f.blocks, max_states=CAP, two_mark_cycles=False)
                price, route = result.states_needed, result.route
                assert result.count == (int(r["expected_hex"], 16) if price <= CAP else None)
            assert r["price"] > CAP or price <= CAP
            out[group].append(dict(input=identity, previous=r["price"], current=price, route=route, sha256=r["sha256"]))
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = raw_panel()
    archive = replay_archive(report)
    report.update(cap=CAP, census=[census(h) for h in (4, 5, 6, 7, 8)], scaling=scaling(),
                  two_defects=two_defects(), archive=archive)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
