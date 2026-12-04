"""Reconstruct a width-785 field-chart witness for an ordinary binary cubic monomial."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import resource
import sys
from time import perf_counter
from zipfile import ZipFile, ZipInfo

from . import cnf_palette_binary_trace as binary
from . import cnf_palette_subfield_witness as witness
from . import measure_cnf_palette_wide_witness as wide
from . import verify_cnf_palette_wide_witness as verify
from .measure_cnf_palette_cubic_profiles import CountProducts


def coefficient_hash(values,s):
    data = sha256()
    for key,v in sorted(values.items()):
        data.update(bytes([len(key)]))
        for i in key:
            data.update(i.to_bytes(2,'little'))
        data.update(witness.pack([v],s))
    return data.hexdigest()


def density_control(field,s):
    """Check the top-three-coordinate family against an independent Vandermonde formula."""
    from . import cnf_palette_cubic_profiles as profiles
    from . import cnf_palette_cyclic_profiles as cyclic

    _,mul,basis = field
    chart = binary.BinaryTraceChart(s,basis[0],mul)
    axes = range(s-3,s)
    mask = 7<<(s-3)
    values,_,work = chart.convert([mask])
    top = verify.expand(chart.dual(1<<(s-1)),chart.to_physical)
    actual = [verify.expand(chart.dual(1<<j),chart.to_physical) for j in axes]
    expected_span = binary.minor.binary_basis([top,mul(2,top),mul(4,top)])
    if len(expected_span)!=3 or len(binary.minor.binary_basis(actual))!=3:
        raise AssertionError('top-three functionals are dependent')
    for v in actual:
        binary.minor.coordinates(v,expected_span)
    orbits = [(0,a,b) for a,b,_,_ in profiles.orbit_partition(s,())]
    if set(orbits)!={key for key,v in values.items() if len(key)==3 and v}:
        raise AssertionError('the top-three-coordinate monomial lost a cubic orbit')
    u = cyclic.conjugate_values(2,s,mul)
    g = cyclic.conjugate_values(top,s,mul)
    checked = orbits if len(orbits)<=64 else Random(65921+s).sample(orbits,64)
    for _,a,b in checked:
        v = mul(mul(g[0],g[a]),g[b])
        for difference in (u[0]^u[a],u[0]^u[b],u[a]^u[b]):
            v = mul(v,difference)
        if v!=verify.expand(values[0,a,b],chart.to_physical):
            raise AssertionError('converted coefficient differs from the Vandermonde determinant')
    return dict(width=s,axes=list(axes),cubic_orbits=len(orbits),vandermonde_checks=len(checked),
                trace_sha256=coefficient_hash(values,s),**work)

def conversion_peak(s,generator,term,merge):
    """Measure a fresh encoder process, including its field, chart and output."""
    _,mul,_ = verify.normal_chart(s,s,generator=generator)
    chart = binary.BinaryTraceChart(s,generator,mul)
    start = perf_counter()
    trace,_,_ = chart.convert([term],merge_pairs=merge)
    seconds = perf_counter()-start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return coefficient_hash(trace,s),seconds,peak if sys.platform=='darwin' else 1024*peak


def measure(workers,archive,*,replay):
    s = 785
    axes = (17,241,689)
    term = sum(1<<j for j in axes)
    previous = json.loads((wide.RESULTS/'width-785-witness.json').read_text())
    generator = int(previous['coefficient_normal_generator'],16)
    modulus,mul,basis = field = verify.normal_chart(s,s,generator=generator)
    law = CountProducts(mul)
    start = perf_counter()
    chart = binary.BinaryTraceChart(s,generator,law)
    times = dict(chart_seconds=perf_counter()-start)
    setup_products = law.calls
    runs = {}
    for name in ('merged','direct'):
        start = perf_counter()
        before = law.calls
        values,constant,work = chart.convert([term],merge_pairs=name=='merged')
        times[name+'_seconds'] = perf_counter()-start
        assert constant==0
        runs[name] = dict(work,physical_field_products=law.calls-before)
        if name=='merged':
            trace = values
        elif trace!=values:
            raise AssertionError('direct and merged trace expansions differ')
    # Use a new interpreter for each peak so allocator retention cannot favor either route.
    cap = 256 << 20
    trace_digest = coefficient_hash(trace,s)
    for name in ('merged','direct'):
        with ProcessPoolExecutor(max_workers=1,mp_context=get_context('spawn')) as pool:
            checksum,seconds,peak = pool.submit(conversion_peak,s,generator,term,name=='merged').result()
        if checksum!=trace_digest:
            raise AssertionError('isolated conversion changed the trace polynomial')
        times[name+'_isolated'] = dict(conversion_seconds=seconds,process_peak_bytes=peak,rss_budget_bytes=cap,
                                       within_budget=peak<=cap)
    del values
    target,low = binary.split_trace(trace,s)
    # Verify each source functional on a complete binary basis in polynomial coordinates.
    for j in axes:
        dual = verify.expand(chart.dual(1<<j),chart.to_physical)
        product = dual
        for i in range(s):
            if binary.minor.coordinates(product,chart.pivots).bit_count()%2 != (i==j):
                raise AssertionError('dual failed on an original polynomial-basis label')
            product = (product<<1) ^ (modulus if product>>(s-1) else 0)
    queries = Random(69002).sample(sorted(target),64)
    duals = [chart.dual(1<<j) for j in axes]
    start = perf_counter()
    before = law.calls
    for a,b in queries:
        if chart.cubic_coefficient(duals,a,b)!=target[a,b]:
            raise AssertionError('on-demand cubic coefficient differs from the expansion')
    query_products = law.calls-before
    times['on_demand_64_seconds'] = perf_counter()-start
    fixed,_ = wide.setup(s,s)
    if replay:
        with ZipFile(archive) as source:
            data = source.read('coordinates.bin')
            border = json.loads(source.read('border.json'))
        size = (s+7)//8
        if len(data)!=len(fixed.exterior.products)*size:
            raise ValueError('incomplete packed witness')
        words = [int.from_bytes(data[i:i+size],'little') for i in range(0,len(data),size)]
    else:
        with TemporaryDirectory() as temp:
            path = Path(temp)
            wide.block.build_native(path)
            binary.minor.build_native(path)
            start = perf_counter()
            records = wide.solve_components(s,s,path,workers,wide.CACHE,targets=[target])
            words = wide.crt(s,s,path,records,0)
            times['border_and_crt_seconds'] = perf_counter()-start
        border = dict(applications=sum(r['solutions'][0]['inverse_applications'] for r in records),
                      tape_term_visits=sum(r.get('tape_terms',0)*r['solutions'][0]['inverse_applications'] for r in records),
                      factors=[dict(factor=r['factor'],**r['solutions'][0]) for r in records])
        data = witness.pack(words,s)
    start = perf_counter()
    slopes,base_selector = fixed.finish(target,words)
    selector = binary.combine([*base_selector.items(),*low.items()])
    if witness.trace_polynomial(s,s,fixed.exterior.supports,slopes,selector)!=trace:
        raise AssertionError('complete trace polynomial differs from the original ANF expansion')
    if not low or witness.trace_polynomial(s,s,fixed.exterior.supports,slopes,base_selector)==trace:
        raise AssertionError('omitting the lower-degree terms should fail')
    rng = Random(69001)
    labels = [0,term,*[term^(1<<j) for j in axes]]
    for _ in range(3):
        t = rng.getrandbits(s)
        labels.extend((t|term,t&~term))
    physical_hash,bits = verify.evaluate_labels(s,s,field,fixed.exterior.supports,slopes,selector,None,labels,binary_anf=[term])
    times['physical_lift_and_checks_seconds'] = perf_counter()-start
    if not replay:
        archive.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=archive.parent) as temp:
            tmp = Path(temp)/'witness.zip'
            with ZipFile(tmp,'w') as dest:
                dest.writestr(ZipInfo('coordinates.bin'),data)
                dest.writestr(ZipInfo('border.json'),json.dumps(border,sort_keys=True))
            tmp.replace(archive)
    density = [density_control(verify.normal_chart(width,width),width) for width in (5,7,11,17,31,82,191)]
    density.append(density_control(field,s))
    return dict(width=s,axes=axes,field_modulus=hex(modulus),normal_generator=hex(basis[0]),density=density,
                setup_field_products=setup_products,routes=runs,dual_basis_checks=s*len(axes),
                on_demand_queries=len(queries),on_demand_field_products=query_products,
                trace_counts={d:sum(len(k)==d for k in trace) for d in (1,2,3)},
                trace_sha256=coefficient_hash(trace,s),packed_witness_bytes=len(data),
                coordinate_sha256=sha256(data).hexdigest(),physical_slope_sha256=physical_hash,
                selector_sha256=coefficient_hash({(i,):v for i,v in selector.items()},s),
                restored_low_terms=len(low),omitted_low_terms_rejected=True,
                labels=list(map(hex,labels)),binary_anf_bits=bits,border=border),times


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--replay',action='store_true')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--timings',type=Path)
    args = parser.parse_args()
    result,times = measure(args.workers,args.archive,replay=args.replay)
    for path,record in ((args.output,result),(args.timings,times)):
        if path is not None:
            path.parent.mkdir(parents=True,exist_ok=True)
            with TemporaryDirectory(dir=path.parent) as temp:
                tmp = Path(temp)/'result.json'
                tmp.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
                tmp.replace(path)
