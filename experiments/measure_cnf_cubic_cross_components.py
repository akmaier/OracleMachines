"""Measure component-response reuse on signed paths and cycles with the shores withheld."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
from time import perf_counter
import json

from .cnf_cubic_block_counts import count_products as current_counter
from .cnf_cubic_cross_components import cross_component_plan
from .cnf_cubic_pair_signs import pair_incidence, pair_sign_plan
from .cnf_cubic_point_classes import signed_neighbors
from .measure_cnf_cubic_block_counts import profile
from .measure_cnf_cubic_grid_holes import inspect_incidence, physical_reference
from .measure_cnf_cubic_matched_pairs import make_edges, physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP, enumerate_points, pair_fixture
from .measure_cnf_cubic_point_classes import digest


# Preserve the archive for the sequential connected-cycle route.
count_products = partial(current_counter, periodic_cycles=False)


def geometry(h, shape):
    if shape in ("squares", "long cycle", "extra cross"):
        return make_edges(h, h, h, shape)
    if shape == "paths of four":
        edges = make_edges(h, h, h, "squares")
        return edges - {(i, h+i) for i in range(0, h, 2)}
    edges = make_edges(h, h, h, "long cycle")
    if shape == "long path":
        return edges - {(h-1, h)}
    if shape == "degree three":
        return (edges - {(h-1, h)}) | {(0, h+2)}
    raise ValueError(shape)


def metrics(plan):
    if plan is None:
        return None
    boundary = max(2 if cycle else int(len(word) > 1) for (cycle, word), _ in plan.words)
    return dict(steps=plan.states, setup=plan.setup, final=plan.evaluation, profiles=len(plan.terms),
                boundary_bits=boundary, largest_component=max(len(word) for (_, word), _ in plan.words),
                component_types=len(plan.words), components=sum(n for _, n in plan.words),
                local_builds=plan.local_builds, joins=plan.joins, peak_single_table=plan.peak_table,
                words=[dict(cycle=c, labels=list(word), copies=n) for (c, word), n in plan.words])


def raw(h, shape, phase, *, seed=5119, rename=None, transpose=False, invert=False, traced=False):
    k = 2*h
    edges = geometry(h, shape)
    names = list(range(k)) if rename is None else Random(rename).sample(range(k), k)
    encoded_edges = {tuple(sorted((names[a], names[b]))) for a, b in edges}
    encoded_phase = sum(((phase >> i) & 1) << v for i, v in enumerate(names))
    timings = {}

    def run(label, action):
        if traced:
            result, timings[label] = profile(action)
        else:
            start = perf_counter()
            result = action()
            timings[label] = dict(seconds=perf_counter()-start)
        return result

    f = run("encode", lambda: pair_fixture(k, encoded_edges, invert, encoded_phase, 0, seed, transpose))
    if shape != "degree three" and not invert:
        physical, oracle = run("physical_given_shores", lambda: physical_cross_walk(h, h, edges, phase))
    else:
        physical = oracle = None
    if k <= 12 or physical is None:
        literal = run("physical_subsets", lambda: physical_reference(
            comb(k, 2), k, f.reference_cells, f.reference_targets, f.reference_side, None))
        assert physical is None or physical == literal
        physical = literal
    old = run("previous_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP, cross_components=False))
    result = run("current_dispatch", lambda: count_products(f.width, f.blocks, max_states=CAP))

    chart, axes = run("recover_and_check_chart", lambda: inspect_incidence(
        f.blocks, f.cells, f.absent, f.axis_phases, with_names=True))
    points, recovered_phase, masks, signs = pair_incidence(*chart)
    rows = signed_neighbors(points, masks, signs)
    incumbent = pair_sign_plan(*chart, point_classes=True, matched_pairs=True)
    audit = []
    bounded = cross_component_plan(rows, recovered_phase, 0, compile_limit=min(incumbent.states, CAP), audit=audit)
    plan = run("component_setup", lambda: cross_component_plan(rows, recovered_phase, 0))
    single = run("setup_without_reuse", lambda: cross_component_plan(rows, recovered_phase, 0, reuse=False))
    assert (plan is None) == (shape == "degree three")
    if plan:
        labels = axes[0] if chart[0] == k else axes[1]
        shore = {labels[i] for i in range(k) if plan.clique & (1 << i)}
        expected_shore = names[h:] if (plan.background < 0) != invert else names[:h]
        assert shore == set(expected_shore)
        assert ((1 << f.width)-run("count_in_chart", plan.bias))//2 == physical
        assert single.bias() == plan.bias()
    for attempt in (result, old):
        assert attempt.count == (physical if attempt.states_needed <= CAP else None)
    if plan and plan.states <= CAP:
        assert result.states_needed <= plan.states
    if result.route == "cross_component_weights":
        assert bounded is not None and result.states_needed == bounded.states
    assert result.states_needed <= old.states_needed
    gray, _, price = run("gray_chart", lambda: enumerate_points(
        k, f.original_masks, encoded_phase, f.pair_phase, 0, None if k <= 16 else CAP))
    if k <= 16 or price <= CAP:
        assert gray == physical
    return dict(points=k, shape=shape, phase=phase, seed=seed, rename=rename, transpose=transpose, invert=invert,
                blocks=len(f.blocks), physical_bits=f.width, previous=old.states_needed, previous_route=old.route,
                price=result.states_needed, visited=result.states_visited, route=result.route, gray=price,
                gray_exact=k <= 16, plan=metrics(plan), no_reuse=metrics(single), chart_search=audit,
                supplied_physical=oracle,
                expected_hex=hex(physical), sha256=digest(physical), timings=timings)


def chart_input(h, edges):
    k = 2*h
    pairs = list(combinations(range(k), 2))
    masks = [(1 << a) | (1 << b) for a, b in pairs]
    signs = sum(1 << i for i, ab in enumerate(pairs) if ab in edges)
    return masks, signs, signed_neighbors(k, masks, signs)


def square_phases(h):
    groups = {}
    for p in range(1 << (2*h)):
        signature = tuple(sorted((((p >> i) & 3).bit_count(), ((p >> (h+i)) & 3).bit_count())
                                 for i in range(0, h, 2)))
        groups.setdefault(signature, []).append(p)
    return groups.values()


def cycle_phases(h):
    # Independently generate the automorphisms preserving the named clique shore.
    perms = [tuple((a+j) % h for j in range(h)) + tuple(h+(a+j) % h for j in range(h)) for a in range(h)]
    perms += [tuple((a-j) % h for j in range(h)) + tuple(h+(a+1-j) % h for j in range(h)) for a in range(h)]
    edges = geometry(h, "long cycle")
    for p in perms:
        assert {tuple(sorted((p[i], p[j]))) for i, j in edges} == edges
    visited = set()
    for phase in range(1 << (2*h)):
        if phase in visited:
            continue
        orbit = {sum(((phase >> i) & 1) << j for i, j in enumerate(p)) for p in perms}
        visited.update(orbit)
        yield sorted(orbit)


def census(h, shape):
    k = 2*h
    edges = geometry(h, shape)
    masks, signs, rows = chart_input(h, edges)
    spectrum = physical_spectrum(h, edges)
    shift = ((1 << k)-1) if (comb(k, 2)-k+1) % 2 else 0
    groups = square_phases(h) if shape == "squares" else cycle_phases(h)
    prices, results, admissions = Counter(), sha256(), Counter()
    types = accepted = checked = 0
    boundaries = {}
    for orbit in groups:
        phase = orbit[0]
        p = cross_component_plan(rows, phase, 0)
        answer = ((1 << (3*len(masks)*(k-2)-k-len(masks)-1))-p.bias())//2
        value = spectrum[phase ^ shift]
        assert all(spectrum[z ^ shift] == value for z in orbit)
        assert physical_answer(k, value) == answer
        twist = (signs << 1) | (phase << (len(masks)+1))
        old = pair_sign_plan(len(masks), k, twist, masks, point_classes=True, matched_pairs=True)
        no_reuse = cross_component_plan(rows, phase, 0, reuse=False)
        types += 1
        checked += len(orbit)
        accepted += int(p.states <= CAP)
        prices[p.states] += len(orbit)
        for label, cost in (("current", min(p.states, old.states)), ("component", p.states),
                            ("previous", old.states), ("no_reuse", no_reuse.states)):
            admissions[label] += len(orbit) if cost <= CAP else 0
        record = (phase, len(orbit), p.states, no_reuse.states, old.states, digest(answer))
        results.update((json.dumps(record)+"\n").encode())
        for label, better in (("cheapest", min), ("dearest", max)):
            if label not in boundaries or better(boundaries[label]["steps"], p.states) != boundaries[label]["steps"]:
                boundaries[label] = dict(phase=phase, steps=p.states, profiles=len(p.terms), ways=len(orbit))
    assert checked == 1 << k
    if shape == "squares":
        assert types == comb(h//2+8, 8)
    return dict(points=k, shape=shape, checked=checked, orbits=types, admitted_orbits=accepted,
                admitted=admissions, boundaries=boundaries, price_histogram=sorted(prices.items()), sha256=results.hexdigest())


def chart_scaling():
    out = []
    for h in (4, 6, 8, 10, 12, 14, 16, 20, 24, 32):
        for shape in (("long cycle", "squares") if h <= 12 else ("squares",)):
            edges = geometry(h, shape)
            _, _, rows = chart_input(h, edges)
            for phase in ((0, (1 << (2*h))//3) if h <= 12 else ((1 << (2*h))//3,)):
                p = cross_component_plan(rows, phase, 0)
                q = cross_component_plan(rows, phase, 0, reuse=False)
                assert p.terms == q.terms and p.background == q.background
                if phase and shape == "squares":
                    assert len(p.terms) == comb(h//2+3, 3)
                independent = None
                if not phase:
                    independent = 0
                    for (i, one, two), weight in p.terms.items():
                        a, remainder = divmod(one+2*two-2*i, h-1)
                        assert remainder == 0
                        if two == comb(a, 2):
                            independent += weight
                    x, y = 2, 1
                    for _ in range(2*h):
                        x, y = y, x+y
                    assert independent == (7**(h//2) if shape == "squares" else x)
                out.append(dict(points=2*h, shape=shape, phase=phase, steps=p.states, without_reuse=q.states,
                                profiles=len(p.terms), component_types=len(p.words), local_builds=p.local_builds,
                                joins=p.joins, peak_single_table=p.peak_table, independent_sets=independent))
    return out


def raw_panel():
    cases = []
    for h in (4, 6, 8):
        for shape in ("long cycle", "squares", "long path", "paths of four"):
            for phase in (0, (1 << (2*h))//3):
                cases.append(raw(h, shape, phase, traced=(h == 4 and shape == "long cycle" and not phase)))
        cases.append(raw(h, "degree three", 0))
    cases.extend(raw(h, "squares", (1 << (2*h))//3) for h in (10, 12))
    cases.extend(raw(6, "long cycle", 1 | (1 << (6+i))) for i in (0, 2))
    assert cases[-1]["sha256"] != cases[-2]["sha256"]
    recoded = [raw(6, shape, 1365, seed=seed, rename=rename, transpose=t, invert=s)
               for shape in ("paths of four", "long cycle") for seed, rename in ((37, None), (43, 919))
               for t in (False, True) for s in (False, True)]
    for shape in ("paths of four", "long cycle"):
        for s in (False, True):
            group = [r for r in recoded if r["shape"] == shape and r["invert"] == s]
            assert len({(r["sha256"], r["price"]) for r in group}) == 1
    return dict(cases=cases, reencodings=recoded)


def replay_controls(cases):
    source = Path(__file__).parent / "results/cnf-cubic-matched-pairs/build.json"
    prior = json.loads(source.read_text())["controls"]
    out = []
    for r in prior:
        h, shape = r["left"], r["control"]
        row = next((c for c in cases if (c["points"], c["shape"], c["phase"]) == (2*h, shape, 0)), None)
        if row is not None:
            assert row["previous"] == r["steps"] and row["sha256"] == r["sha256"]
            steps, route = row["price"], row["route"]
        else:
            f = pair_fixture(2*h, make_edges(h, h, h, shape), False, 0, 0, r["seed"])
            fit = count_products(f.width, f.blocks, max_states=CAP)
            assert fit.count == (int(r["expected_hex"], 16) if fit.states_needed <= CAP else None)
            steps, route = fit.states_needed, fit.route
        assert steps <= r["steps"]
        out.append(dict(points=2*h, shape=shape, previous=r["steps"], current=steps, route=route))
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = raw_panel()
    report.update(cap=CAP, archive=replay_controls(report["cases"]),
                  census=[census(h, shape) for h in (4, 6, 8) for shape in ("squares", "long cycle")],
                  scaling=chart_scaling())
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
