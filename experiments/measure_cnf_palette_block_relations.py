"""Reproduce the exact support of cyclic failures and the width-785 binary border."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from . import cnf_palette_block_relations as block
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import measure_cnf_palette_cyclic_minor as earlier
from .measure_cnf_palette_toggle_witnesses import verify_factors


def fixed_blocks(s,seed):
    parts,_ = minor.partition_edits(s,0,seed)
    parts[0] = tuple(sorted(set(parts[0])^{2,3}))
    return parts


def describe(s,seed,layout,border):
    parts = fixed_blocks(s,seed)
    exterior = block.ExteriorColumns(s,parts,layout)
    columns = list(exterior.columns())
    rows = block.transpose(columns,len(layout.orbits))
    rng = Random(50137+s+seed)
    target = rng.getrandbits(len(rows))
    solved = block.border_solve(rows,columns,border,target=target)
    dual = block.border_solve(columns,rows,border)
    if solved['rank'] != dual['rank'] or len(dual['kernel']) != len(rows)-solved['rank']:
        raise AssertionError('transposed rank certificate failed')
    syndrome = sum(((c&target).bit_count()%2) << j for j,c in enumerate(dual['kernel']))
    answer = solved['solution']
    if (answer is None) != bool(syndrome):
        raise AssertionError('dual membership disagrees with primal solve')
    if answer is not None and block.orbit_image(exterior,exterior.slopes(answer)) != target:
        raise AssertionError('original-orbit target reconstruction failed')
    kernel = solved['kernel']
    if len(kernel) != solved['nullity']:
        raise AssertionError('measurement kernel budget exhausted')
    histogram = Counter()
    witnesses = []
    for mask in range(1,1 << len(kernel)):
        relation = cyclic.apply_polynomial(mask,kernel)
        slopes = exterior.slopes(relation)
        if block.orbit_image(exterior,slopes):
            raise AssertionError('lifted dependency fails original triple checks')
        info = block.relation_support(exterior,slopes)
        count = len(info['rebased']),info['named_mask'].bit_count()
        histogram[count] += 1
        witnesses.append(dict(mixed_rank=info['mixed_rank'],internal_pairs=info['internal_pairs'],
                              named=hex(info['named_mask']),rebased_sha256=earlier.prior.digest(info['rebased'])))
    record = dict(width=s,seed=seed,blocks=len(parts),rows=len(rows),columns=len(columns),
                  incidences=sum(map(len,rows)),target_sha256=earlier.prior.digest(hex(target)),
                  syndrome=syndrome,solution_sha256=earlier.prior.digest(hex(answer)) if answer is not None else None,
                  support_histogram=[[a,b,n] for (a,b),n in sorted(histogram.items())],witnesses=witnesses,
                  kernel=[hex(v) for v in kernel],dual=[hex(v) for v in dual['kernel']],
                  **{k:v for k,v in solved.items() if k not in ('solution','kernel')})
    if s <= 191:
        _,deficit = minor.constant_minor(layout,parts)
        if len(rows)-solved['rank'] != deficit:
            raise AssertionError('direct binary rank disagrees with peeled exterior rank')
        record['direct_deficit'] = deficit
    return record


def physical_control(s,seed,exe):
    parts = fixed_blocks(s,seed)
    modulus,law = earlier.prior.first_field(s)
    meter = earlier.prior.CountProducts(law)
    chart = minor.MinorChart(s,parts,meter,exe)
    prep = meter.calls
    if not chart.codimension:
        raise AssertionError('expected a proper chart')
    # Select an incompatible cubic monomial in original binary coordinates.
    # For larger codimension the saved target may have another syndrome.
    from itertools import combinations
    for triple in combinations(range(s),3):
        excluded = sum(1 << j for j in triple)
        if chart.syndrome([excluded]):
            break
    else:
        raise AssertionError('no excluded monomial')
    if chart.solve([excluded]) is not None:
        raise AssertionError('accepted an excluded physical monomial')
    target = earlier.planted_target(s)
    if chart.syndrome(target):
        if chart.codimension != 1:
            raise AssertionError('use a one-check physical control')
        target = sorted(set(target)^{excluded})
    fit = chart.solve(target)
    count = earlier.verify_coefficients(s,chart.profiles,target,fit,law)
    joins = join_control(chart,[excluded,7,11,21,35,3,0])
    return dict(width=s,seed=seed,field=hex(modulus),codimension=chart.codimension,
                excluded=hex(excluded),target=target,setup_products=prep,other_products=meter.calls-prep,
                verified_coefficients=count,fit_sha256=earlier.prior.digest(fit),joins=joins)


def join_control(chart,terms):
    """Compare two parenthesizations using the same actual physical monomials."""
    rng = Random(50127)
    leaves = [rng.choice(terms) for _ in range(127)]
    cache = {v:chart.syndrome([v]) for v in set(leaves)}
    states = [cache[v] for v in leaves]
    chain = 0
    for v in states:
        chain ^= v
    depth = 0
    while len(states)>1:
        states = [states[i] ^ (states[i+1] if i+1<len(states) else 0) for i in range(0,len(states),2)]
        depth += 1
    direct = chart.syndrome(leaves)
    changed = chart.syndrome([*leaves,terms[0]])
    if chain != direct or states != [direct] or changed == direct:
        raise AssertionError('retained membership state failed its XOR replay')
    return dict(leaves=len(leaves),chain_depth=len(leaves)-1,tree_depth=depth,bits=chart.codimension,
                distinct_terms=len(cache),syndrome=direct,after_excluded=changed)


def primary_control(record,exterior,rows,border):
    kernel = [int(x,16) for x in record['kernel']]
    dual = [int(x,16) for x in record['dual']]
    columns = list(exterior.columns())
    binary = block.transpose(columns,len(rows))
    def solve(rhs):
        return block.border_solve(binary,columns,border,target=rhs,kernel_limit=0)['solution']
    basis = block.double_root_kernel(exterior,rows,kernel,dual,solve)
    mixed = Counter()
    k = len(exterior.marks)
    if len(basis)>12:
        raise AssertionError('physical kernel enumeration budget exhausted')
    for mask in range(1,1 << len(basis)):
        lo = cyclic.apply_polynomial(mask,[a for a,_ in basis])
        hi = cyclic.apply_polynomial(mask,[b for _,b in basis])
        # A normal generator of the additive double-root component is w or w+1
        # in F4. Conjugating every entry preserves the rank of the mixed matrix.
        slopes = [exterior.slopes(word) for word in (hi,lo)]
        planes = [[minor.coordinates(v,exterior.basis) >> k for v in group] for group in slopes]
        mixed[block.gf4_rank(zip(*planes))] += 1
        for row in rows:
            constant = sum((lo >> j)&1 for j,t in row)%2
            linear = sum(((hi >> j)&1) ^ ((t%2) & (lo >> j)) for j,t in row)%2
            if constant or linear:
                raise AssertionError('double-root lift failed its original polynomial equation')
    return dict(binary_dimension=len(basis),mixed_ranks=dict(mixed))


def hidden_control(seed,border,expected):
    s = 22
    _,raw = earlier.prior.first_field(s)
    parts = fixed_blocks(s,seed)
    bases = earlier.cubic.frobenius_basis(s,raw)
    maps = list(earlier.sparse.make_maps([[(d,1) for d in row] for row in parts],bases,raw))
    rng = Random(51991)
    for _ in range(5*len(parts)):
        i,j = rng.sample(range(len(parts)),2)
        c = rng.randrange(1,1 << s)
        maps[i] = tuple(a ^ raw(c,b) for a,b in zip(maps[i],maps[j]))
    maps += [maps[0],(0,)*s]
    clean = earlier.sparse.make_maps([[(d,rng.randrange(1,1 << s)) for d in (0,1,s-1)] for _ in maps],bases,raw)
    maps = [tuple(a^b for a,b in zip(row,shift)) for row,shift in zip(maps,clean)]
    rng.shuffle(maps)
    forward,back = earlier.prior.recoding(s,51992)
    def law(a,b):
        return forward(raw(back(a),back(b)))
    maps = [tuple(forward(earlier.prior.linear(row,back(x))) for x in bases[0]) for row in maps]
    meter = earlier.prior.CountProducts(law)
    from . import cnf_palette_binomial_profiles as sparse
    unit = earlier.cubic.field_unit(s,meter)
    _,conjugates = sparse.trace_coordinates(s,meter,unit)
    coeffs = [sparse.linearized_coefficients(row,conjugates,meter) for row in maps]
    reduced = sparse.reduced_mark_basis(coeffs,s,meter,unit)
    if any(v!=unit for row,_ in reduced.values() for v in row.values()):
        raise AssertionError('recovered mark space did not descend')
    exterior = block.ExteriorColumns(s,[tuple(reduced[p][0]) for p in sorted(reduced)])
    reference = minor.binary_basis([sum(1 << d for d in row) for row in parts])
    if len(reference)!=len(exterior.marks) or any(minor.coordinates(v,reference)==0 for v in exterior.marks):
        raise AssertionError('incorrect recovered span')
    columns = list(exterior.columns())
    result = block.border_solve(block.transpose(columns,len(exterior.layout.orbits)),columns,border)
    observed = []
    for mask in range(1,1 << result['nullity']):
        slopes = exterior.slopes(cyclic.apply_polynomial(mask,result['kernel']))
        observed.append(len(block.relation_support(exterior,slopes)['rebased']))
    wanted = sorted(a for a,_,count in expected['support_histogram'] for _ in range(count))
    baseline = earlier.cubic.CubicChart(maps,s,law)
    if sorted(observed)!=wanted or baseline.codimension!=expected['double_root']['binary_dimension']:
        raise AssertionError('hidden field control disagrees with original ranks')
    return dict(seed=seed,width=s,supplied=len(maps),recovered=len(reduced),recognition_products=meter.calls,
                relabeled_unit=hex(unit),rebased_supports=sorted(observed),
                direct_physical_codimension=baseline.codimension,direct_physical_row_xors=baseline.row_xors)


def measure(border,krylov):
    widths = {}
    for s,limit in ((22,10),(82,16),(191,12),(785,8)):
        layout = cyclic.OrbitLayout(s)
        records = []
        physical_tests = 0
        for seed in range(47101,47101+limit):
            record = describe(s,seed,layout,border)
            if s in (22,82,191) and record['nullity'] and physical_tests<3:
                e = block.ExteriorColumns(s,fixed_blocks(s,seed),layout)
                rows = block.residue_rows(e)
                record['other_factors'] = verify_factors(krylov,rows,s,51141+s+seed)
                if s%4==2:
                    record['double_root'] = primary_control(record,e,rows,border)
                physical_tests += 1
            records.append(record)
        widths[str(s)] = records
    seed = next(r['seed'] for r in widths['191'] if r['nullity']==1 and r.get('other_factors')
                and all(f['verified'] for f in r['other_factors']))
    small = next(r for r in widths['22'] if r.get('other_factors') and all(f['verified'] for f in r['other_factors']))
    e = block.ExteriorColumns(785,fixed_blocks(785,47101))
    factor = next(f for f in cyclic.rotation_factors(785) if f.bit_length()==5)
    probes = []
    for probe_seed in range(52001,52004):
        probes.append(block.factor_border_probe(e,factor,krylov,probe_seed))
        if probes[-1]['full']:
            break
    return dict(widths=widths,physical=physical_control(191,seed,krylov),
                hidden=hidden_control(small['seed'],border,small),width_785_degree_four=probes)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        result = measure(block.build_native(temp),minor.build_native(temp))
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
