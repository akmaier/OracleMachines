"""Reproduce the minimum-support census, cyclic rank certificates and original-coordinate solves."""
from argparse import ArgumentParser
from itertools import combinations
import json
from math import comb
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_profiles as cubic
from . import cnf_palette_cyclic_profiles as cyclic
from . import measure_cnf_palette_binomial_profiles as sparse
from .cnf_palette_profile_border import BorderedChart

prior = sparse.prior
EXAMPLE = ((2, 6), (9, 14), (3, 10, 15))


def unit_maps(s, supports, mul):
    bases = cubic.frobenius_basis(s, mul)
    return sparse.make_maps([[(d, 1) for d in support] for support in supports], bases, mul)


def insert_columns(columns, pivots):
    for v in columns:
        while v:
            i = v.bit_length()-1
            if i not in pivots:
                pivots[i] = v
                break
            v ^= pivots[i]


def census():
    s = 22
    layout = cyclic.OrbitLayout(s)
    full = (1 << len(layout.orbits))-1
    def shape(support):
        cols = []
        touched = 0
        for terms in layout.columns([support]):
            col = 0
            for i, _ in terms:
                col ^= 1 << i
                touched |= 1 << i
            cols.append(col)
        return touched, cols, support
    pairs = [shape(ds) for length in (1, 2) for ds in combinations(layout.indices, length)]
    triples = [shape(ds) for ds in combinations(layout.indices, 3)]
    _, mul = prior.first_field(s)
    touched_all = 0
    survivors = []
    for (a, first, left), (b, second, right) in combinations(pairs, 2):
        prefix = {}
        insert_columns(first, prefix)
        insert_columns(second, prefix)
        unseen = full ^ (a | b)
        for mask, columns, third in triples:
            if unseen & ~mask:
                continue
            touched_all += 1
            if len(prefix)+len(columns) < len(layout.orbits):
                continue
            pivots = prefix.copy()
            insert_columns(columns, pivots)
            if len(pivots) == len(layout.orbits):
                shapes = (left, right, third)
                cert = cyclic.cyclic_certificate(s, shapes, layout=layout)
                direct = cubic.CubicChart(unit_maps(s, shapes, mul), s, mul)
                assert cert['full'] == (direct.codimension == 0)
                survivors.append(dict(supports=shapes, direct_codimension=direct.codimension))
    assert touched_all == 1024080 and len(survivors) == 32
    return dict(shape_triples=comb(len(pairs), 2)*len(triples), touched_all=touched_all,
                full_at_one=len(survivors), full=sum(entry['direct_codimension']==0 for entry in survivors),
                survivors=survivors)


def physical(s, supports, hidden=False):
    modulus, raw = prior.first_field(s)
    maps = unit_maps(s, supports, raw)
    rng = Random(99200+s)
    unit = 1
    if hidden:
        rows = list(maps)
        for _ in range(3*len(rows)):
            i, j = rng.sample(range(len(rows)), 2)
            scalar = rng.randrange(1, 1 << s)
            rows[i] = tuple(a ^ raw(scalar, b) for a, b in zip(rows[i], rows[j]))
        rows.extend([rows[0], (0,)*s])
        shifts = sparse.make_maps([[(d, rng.randrange(1, 1 << s)) for d in (0, 1, s-1)]
                                   for _ in rows], cubic.frobenius_basis(s, raw), raw)
        rows = [tuple(a ^ b for a, b in zip(row, shift)) for row, shift in zip(rows, shifts)]
        rng.shuffle(rows)
        forward, back = prior.recoding(s, 99300+s)
        maps = tuple(tuple(forward(prior.linear(row, back(1 << j))) for j in range(s)) for row in rows)
        field = raw
        def recoded(a, b):
            return forward(field(back(a), back(b)))
        raw = recoded
        unit = forward(1)
    meter = prior.CountProducts(raw)
    chart = cubic.prepare_chart(maps, s, meter)
    assert isinstance(chart.core, BorderedChart)
    setup = meter.calls
    other_meter = prior.CountProducts(raw)
    baseline = cubic.CubicChart(maps, s, other_meter)
    base_setup = other_meter.calls
    assert chart.rank == baseline.rank
    probes = prior.monomials(s)
    labels = probes+[rng.randrange(1 << s) for _ in range(32)]
    target = [m for m in probes if rng.randrange(2)]
    if chart.codimension:
        # Construct a reachable dense target directly in the physical coordinates.
        target = [m for m in target if m.bit_count() < 3]
        slopes = [rng.randrange(1 << s) for _ in range(s)]
        values = {t: (chart.core.trace_mask & raw(t, raw(prior.linear(maps[0], t),
                                                          prior.linear(slopes, t)))).bit_count()%2
                  for t in probes}
        for t in probes:
            if t.bit_count() == 3:
                v = t
                coefficient = values[0]
                while v:
                    coefficient ^= values[v]
                    v = (v-1)&t
                if coefficient:
                    target.append(t)
    check = prior.CountProducts(raw)
    fit = chart.solve(target)
    assert fit is not None
    prior.verify(s, maps, target, fit, labels, check)
    baseline_fit = baseline.solve(target)
    assert baseline_fit is not None
    prior.verify(s, maps, target, baseline_fit, labels, raw)
    result = dict(width=s, modulus=hex(modulus), supports=supports, hidden=hidden, physical_unit=unit,
                  supplied=len(maps), rank=chart.rank, prefix_codimension=chart.core.base.codimension,
                  projected_rank=len(chart.core.pivots), codimension=chart.codimension,
                  setup_products=setup, solve_products=meter.calls-setup, check_products=check.calls,
                  checked_labels=len(labels), projected_row_xors=chart.core.row_xors,
                  storage_words=sparse.storage_words(chart), baseline_storage_words=sparse.storage_words(baseline),
                  baseline_setup_products=base_setup, baseline_solve_products=other_meter.calls-base_setup,
                  baseline_row_xors=baseline.row_xors, target_sha256=prior.digest(target),
                  witness_sha256=prior.digest(fit))
    if chart.codimension:
        bad = baseline.excluded_monomial()
        assert chart.syndrome([bad]) and chart.solve(set(target) ^ {bad}) is None
        result.update(excluded=bad, excluded_syndrome=chart.syndrome([bad]))
        leaves = [set(rng.sample(probes, 3)) for _ in range(63)]
        leaves = leaves+leaves+[{0, 3}]
        rng.shuffle(leaves)
        messages = [chart.syndrome(leaf) for leaf in leaves]
        for balanced in (True, False):
            current = messages.copy()
            depth = 0
            while len(current) > 1:
                if balanced:
                    current = [current[i]^current[i+1] if i+1 < len(current) else current[i]
                               for i in range(0, len(current), 2)]
                else:
                    current[:2] = [current[0]^current[1]]
                depth += 1
            assert depth == (7 if balanced else 126) and current == [chart.syndrome([0, 3])] == [0]
            assert chart.syndrome([0, 3, bad]) == result['excluded_syndrome']
        result['composition'] = dict(leaves=len(leaves), depths=[7, 126], message_bits=chart.codimension)
    elif not hidden:
        result['witness'] = fit
    return result


def cyclic_witness(s):
    _, raw = prior.first_field(s)
    supports = cyclic.lower_bound_library(s)
    meter = prior.CountProducts(raw)
    chart = cyclic.CyclicChart(s, supports, meter)
    setup = meter.calls
    rng = Random(99400+s)
    probes = prior.monomials(s)
    labels = probes+[rng.randrange(1 << s) for _ in range(32)]
    target = [t for t in probes if rng.randrange(2)]
    fit = chart.solve(target, with_stats=True)
    checker = prior.CountProducts(raw)
    prior.verify(s, chart.profiles, target, fit, labels, checker)
    return dict(width=s, marks=len(supports), steps=fit['lift_steps'], setup_products=setup,
                check_products=checker.calls, residue_pivot_words=sum(v.pivot_words() for _, v in chart.systems),
                solve_products=meter.calls-setup, checked_labels=len(labels), target_sha256=prior.digest(target),
                witness_sha256=prior.digest(fit))


def rank_trial(s):
    supports = cyclic.generated_supports(s)
    certificate = cyclic.cyclic_certificate(s, supports)
    assert certificate['full'] and len(supports) == cubic.mark_lower_bound(s)
    return dict(**certificate, support_sha256=prior.digest(supports), generator_trial=0)


def width_census():
    rows = []
    for s in range(4, 83):
        trials = []
        def record(trial, supports, certificate):
            trials.append(dict(trial=trial, support_sha256=prior.digest(supports),
                               factors=certificate['factors'], missing_lower_bound=certificate['missing_lower_bound']))
        supports = cyclic.lower_bound_library(s, observe=record)
        assert supports is not None
        rows.append(dict(width=s, minimum=len(supports), trials=trials))
    return rows


def measure():
    return dict(width_22=census(), physical=[physical(22, EXAMPLE), physical(22, EXAMPLE, hidden=True),
                                             physical(22, ((2, 6), (9, 14), (3, 10, 16)))],
                cyclic_witnesses=[cyclic_witness(s) for s in (4, 8, 9, 12, 16, 22, 32, 45, 64, 82)],
                width_census=width_census(),
                rank_certificates=[rank_trial(s) for s in (128, 256, 512)],
                constant_rank_counterexample=cyclic.cyclic_certificate(9, [(3, 4, 6, 7)]))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = measure()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
