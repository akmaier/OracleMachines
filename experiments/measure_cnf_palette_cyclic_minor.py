"""Reproduce the trace obstruction, one-edit minimal libraries, and original-coordinate witnesses."""
from argparse import ArgumentParser
from collections import Counter
import json
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from . import cnf_palette_cubic_profiles as cubic
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_trace_profile as trace
from . import measure_cnf_palette_binomial_profiles as sparse

prior = sparse.prior


def verify_coefficients(s, maps, target, fit, mul):
    """Expand the actual physical product polar and check every binary ANF coefficient."""
    axes = tuple(1 << i for i in range(s))
    unit = cubic.field_unit(s, mul)
    _, gram = cubic.trace_gram(axes, mul, unit)
    def dual(x):
        return sum(((x & g).bit_count()%2) << i for i, g in enumerate(gram))
    expected = set(target) ^ set(fit['selector_terms'])
    assert all(0 <= t < (1 << s) and t.bit_count() <= 2 for t in fit['selector_terms'])
    assert 0 not in expected
    factors = tuple(maps)+(tuple(mul(x, x) for x in axes),)
    slopes = fit['right_slopes']
    assert len(slopes) == len(factors) and all(len(row) == s for row in slopes)
    diagonal = []
    polars = [[0]*s for _ in axes]
    for i, x in enumerate(axes):
        value = 0
        for a, b in zip(factors, slopes):
            value ^= mul(a[i], b[i])
        diagonal.append(dual(value))
        assert ((diagonal[i] >> i)&1) == (x in expected)
        for j in range(i):
            value = 0
            for a, b in zip(factors, slopes):
                value ^= mul(a[i], b[j]) ^ mul(a[j], b[i])
            polar = dual(value)
            polars[j][i] = polar
            bit = ((diagonal[i] >> j) ^ (diagonal[j] >> i) ^ (polar >> i) ^ (polar >> j)) & 1
            assert bit == ((x|axes[j]) in expected)
    for i, j, k in combinations(range(s), 3):
        value = (polars[i][j] >> k) ^ (polars[i][k] >> j) ^ (polars[j][k] >> i)
        assert value & 1 == ((axes[i]|axes[j]|axes[k]) in expected)
    return sum(comb(s, d) for d in range(4))


def planted_target(s):
    rng = Random(47700+s)
    return sorted({0, 3} | {sum(1 << i for i in rng.sample(range(s), 3)) for _ in range(12)})


def packed_witness(s, fit):
    """Pack selector membership and slope rows without platform-specific compression."""
    indices = [0]+[1 << j for j in range(s)]
    indices.extend((1 << i)|(1 << j) for i,j in combinations(range(s),2))
    selector = set(fit['selector_terms'])
    word = sum(1 << i for i,v in enumerate(indices) if v in selector)
    rows = [sum(v << (s*i) for i,v in enumerate(row)) for row in fit['right_slopes']]
    decoded = dict(selector_terms=sorted(v for i,v in enumerate(indices) if (word >> i)&1),
                   right_slopes=[[(row >> (s*i)) & ((1 << s)-1) for i in range(s)] for row in rows])
    assert fit == decoded
    return dict(selector_mask=hex(word), slope_rows=list(map(hex,rows)))


def previous_pivot_words(n, degree):
    # For normalized pivot j its x^h multiple has top bit j*degree+h.
    blocks, tail = divmod(n*degree,64)
    return 32*blocks*(blocks+1)+(blocks+1)*tail


def run_width(s, exe):
    modulus, raw = prior.first_field(s)
    meter = prior.CountProducts(raw)
    parts, _ = minor.partition_edits(s, 0)
    screen = minor.first_block_repairs(s)
    obstruction = trace.unit_obstruction(s, parts)
    tried = []
    for h, deficit in screen['deficits'].items():
        if deficit:
            continue
        supports = [tuple(sorted(set(parts[0])^{h})), *parts[1:]]
        tried.append(h)
        try:
            chart = minor.MinorChart(s, supports, meter, exe)
            break
        except minor.MinorMiss:
            continue
    else:
        raise AssertionError('no certified one-edit repair')
    setup = meter.calls
    target = planted_target(s)
    fit = chart.solve(target)
    solve_calls = meter.calls-setup
    checker = prior.CountProducts(raw)
    determined = verify_coefficients(s, chart.profiles, target, fit, checker)
    rng = Random(47800+s)
    sample = [rng.getrandbits(s) for _ in range(64)]
    prior.verify(s, chart.profiles, target, fit, sample, checker)
    factors = []
    for f, rec in chart.certificates.items():
        field, root = minor.residue_field(s, f)
        factors.append(dict(factor=hex(f), field=hex(field), root=hex(root), degree=f.bit_length()-1,
                            recurrence_degree=len(rec)-1, recurrence_sha256=prior.digest(rec),
                            constant=hex(rec[-1]),
                            native_setup_matvecs=3*len(chart.rows)-1,
                            target_matvecs_upper=(s & -s)*(len(chart.rows)-1),
                            previous_rank_pivot_words=previous_pivot_words(len(chart.rows),f.bit_length()-1)))
    result = dict(width=s, marks=len(parts), minimum=cubic.mark_lower_bound(s), field_modulus=hex(modulus),
                  unedited=obstruction, constant_deficit=screen['unedited_deficit'], prefix_rank=screen['prefix_rank'],
                  prefix_row_xors=screen['prefix_reductions'], projected_rows=screen['quotient_rows'],
                  edit_histogram=dict(sorted(Counter(screen['deficits'].values()).items())),
                  deficits_for_axes_2_through_s_minus_2=list(screen['deficits'].values()), tried=tried,
                  toggled=h, supports=supports, terms=sum(map(len,supports)), max_terms=max(map(len,supports)),
                  repaired=trace.unit_obstruction(s,supports), dense_terms=sum(map(len,cyclic.generated_supports(s))),
                  orbit_rows=len(chart.rows), sparse_terms=sum(map(len,chart.rows)), factors=factors,
                  storage_words=sparse.storage_words(chart),
                  setup_field_products=setup, solve_field_products=solve_calls, check_field_products=checker.calls,
                  checked_coefficients=determined, checked_labels=len(sample), target=target,
                  witness_sha256=prior.digest(fit))
    if s <= 82:
        independent = cyclic.cyclic_certificate(s,supports)
        assert independent['full']
        result['independent_rank_certificate'] = independent
    if s in (22,191):
        result['packed_witness'] = packed_witness(s,fit)
    return result


def hidden_width(s, supports, exe):
    _, raw = prior.first_field(s)
    bases = cubic.frobenius_basis(s, raw)
    maps = list(sparse.make_maps([[(d,1) for d in row] for row in supports], bases, raw))
    rng = Random(47900+s)
    for _ in range(5*len(maps)):
        i,j = rng.sample(range(len(maps)),2)
        c = rng.randrange(1,1 << s)
        maps[i] = tuple(a ^ raw(c,b) for a,b in zip(maps[i],maps[j]))
    maps += [maps[0], (0,)*s]
    shifts = sparse.make_maps([[(d,rng.randrange(1,1 << s)) for d in (0,1,s-1)] for _ in maps],bases,raw)
    maps = [tuple(a^b for a,b in zip(row,shift)) for row,shift in zip(maps,shifts)]
    rng.shuffle(maps)
    forward,back = prior.recoding(s,47991+s)
    def law(a,b):
        return forward(raw(back(a),back(b)))
    left = tuple(tuple(forward(prior.linear(row,back(x))) for x in bases[0]) for row in maps)
    meter = prior.CountProducts(law)
    chart = cubic.prepare_chart(left,s,meter,cyclic_executable=exe)
    assert isinstance(chart.core,minor.MinorChart)
    prep = meter.calls
    target = planted_target(s)
    fit = chart.solve(target)
    checked = verify_coefficients(s,left,target,fit,law)
    baseline = cubic.CubicChart(left,s,law)
    assert baseline.rank == chart.rank
    verify_coefficients(s,left,target,baseline.solve(target),law)
    return dict(width=s, supplied=len(left), recovered=len(chart.core.profiles), unit=forward(1),
                recognition_and_setup_products=prep, solve_products=meter.calls-prep,
                checked_coefficients=checked, witness_sha256=prior.digest(fit),
                words=sparse.storage_words(chart), baseline_words=sparse.storage_words(baseline),
                baseline_row_xors=baseline.row_xors)


def trace_joins(s):
    _,law = prior.first_field(s)
    bases = cubic.frobenius_basis(s,law)
    maps = sparse.make_maps([[(d,1) for d in range(s)]],bases,law)
    chart = cubic.CubicChart(maps,s,law)
    rng = Random(48130+s)
    triples = [v for v in prior.monomials(s) if v.bit_count()==3]
    leaves = [set(rng.sample(triples,3)) for _ in range(63)]
    leaves = leaves+leaves+[{0,3}]
    rng.shuffle(leaves)
    messages = [chart.syndrome(chart.coordinates(leaf)[0]) for leaf in leaves]
    bad = chart.excluded_monomial()
    excluded = chart.syndrome(chart.coordinates([bad])[0])
    assert excluded and chart.solve([bad,0,3]) is None
    for balanced in (True,False):
        current = messages.copy()
        depth = 0
        while len(current)>1:
            if balanced:
                current = [current[i]^current[i+1] if i+1<len(current) else current[i]
                           for i in range(0,len(current),2)]
            else:
                current[:2] = [current[0]^current[1]]
            depth += 1
        assert depth==(7 if balanced else 126) and current==[0]
    assert chart.codimension == comb(s,3)-s*(s-3)-trace.gain(s)
    return dict(width=s, leaves=len(leaves), depths=[7,126], membership_bits=chart.codimension,
                excluded_monomial=bad, excluded_syndrome=hex(excluded))


def dense_comparison(s,exe):
    from concurrent.futures import ThreadPoolExecutor
    rng = Random(47511+s)
    layout = cyclic.OrbitLayout(s)
    supports = cyclic.generated_supports(s)
    selected, missing = minor.constant_minor(layout,supports)
    assert not missing
    rows = minor.minor_rows(layout,supports,selected)
    targets = [(f,[rng.getrandbits(f.bit_length()-1) for _ in rows]) for f in cyclic.rotation_factors(s)[1:]]
    def prove(item):
        f,rhs = item
        cert = minor.probe(exe,rows,s,f,rhs)
        assert cert['solution'] is not None
        return dict(factor=hex(f), recurrence_degree=cert['complexity'], recurrence_sha256=prior.digest(cert['recurrence']))
    with ThreadPoolExecutor(max_workers=2) as pool:
        factors = list(pool.map(prove,targets))
    return dict(width=s, trial=0, marks=len(supports), terms=sum(map(len,supports)),
                rows=len(rows), minor_terms=sum(map(len,rows)), factors=factors)


def rank_two_check(s):
    _,law = prior.first_field(s)
    bases = cubic.frobenius_basis(s,law)
    # The binary functionals Tr(t) and Tr(19t) have independent images 1 and 2.
    coefficients = [(d,1 ^ law(2,prior.linear(row,19))) for d,row in enumerate(bases)]
    maps = sparse.make_maps([coefficients],bases,law)
    binary_rank = len(minor.binary_basis(maps[0]))
    assert binary_rank==2
    physical = cubic.CubicChart(maps,s,law)
    actual = comb(s,3)-s*(s-3)-physical.codimension
    bound = trace.low_rank_gain_bound(s,2)
    assert actual<=bound<s*(s-4)
    return dict(width=s, binary_rank=binary_rank, measured_gain=actual, gain_bound=bound,
                loss_at_tightness=s*(s-4)-bound)


def measure(exe):
    rows = [run_width(s,exe) for s in (11,22,82,191)]
    return dict(widths=rows, hidden=hidden_width(22,rows[1]['supports'],exe),
                joins=[trace_joins(s) for s in (11,22)], rank_two=[rank_two_check(s) for s in (11,22)],
                dense=dense_comparison(191,exe))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        result = measure(str(minor.build_native(temp)))
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
