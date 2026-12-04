"""Recover withheld linear factors in full binary-field traces and compare complete certificates."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
import json
from math import gcd,prod
from multiprocessing import get_context
from pathlib import Path
from random import Random
import resource
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from . import cnf_palette_binary_trace as binary
from . import cnf_palette_trace_factors as factors
from . import cnf_palette_subfield_witness as witness
from . import measure_cnf_palette_binary_trace as previous
from . import verify_cnf_palette_wide_witness as verify
from .cnf_palette_cubic_profiles import orbit_partition
from .measure_cnf_palette_cubic_profiles import CountProducts,recoding

ARCHIVE = Path(__file__).parent/'results'/'cnf-palette-binary-trace'/'build.json'


def chart_for(s):
    generator = int(json.loads(ARCHIVE.read_text())['normal_generator'],16) if s==785 else None
    _,mul,b = verify.normal_chart(s,s,generator=generator)
    law = CountProducts(mul)
    return binary.BinaryTraceChart(s,b[0],law)


def direct_check(chart,trace):
    """Same width-785 membership and full-function output with a separate determinant per orbit."""
    s = chart.s
    observed = factors.canonical_terms(trace,s)
    roots = factors.propose_duals(chart,lambda k:observed.get(k,0))
    if not roots:
        raise AssertionError('matched baseline expects a nonzero candidate')
    masks = factors.physical_basis(chart,roots)
    duals = [chart.dual(m) for m in masks]
    for a,b,_,_ in orbit_partition(s,()):
        if observed.pop((0,a,b),0)!=chart.cubic_coefficient(duals,a,b):
            return None
    # In the unrestricted double expansion only repeated exponents carry to low degrees.
    conjugates = [[witness.linear_image(binary.minor.rotate(v,p,s),chart.to_physical) for p in range(s)]
                  for v in duals]
    for p in range(s):
        for q in (range(s) if p==0 else (0,p)):
            key,h = witness.trace_orbit(s,(0,p,q))
            v = chart.mul(conjugates[0][0],chart.mul(conjugates[1][p],conjugates[2][q]))
            value = binary.minor.rotate(binary.minor.coordinates(v,chart.pivots),(-h)%s,s)
            observed[key] = observed.get(key,0)^value
    low = factors.canonical_terms(observed,s)
    return factors.CubicFactorization(masks,low,0,factors.coset_syndrome(chart,masks,low,0))


def measured_route(kind):
    archive = json.loads(ARCHIVE.read_text())
    chart = chart_for(785)
    setup = chart.mul.calls
    mask = sum(1<<j for j in archive['axes'])
    trace,_,_ = chart.convert([mask])
    if previous.coefficient_hash(trace,785)!=archive['trace_sha256']:
        raise AssertionError('full input differs from archived monomial')
    # Only the chart and its observed coefficient dictionary enter either recognizer.
    before = chart.mul.calls
    start = perf_counter()
    fit = chart.factor_cubic(trace) if kind=='expansion' else direct_check(chart,trace)
    seconds = perf_counter()-start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    if fit is None or fit.masks!=tuple(1<<j for j in archive['axes']) or fit.syndrome!=7 or fit.low:
        raise AssertionError('the factor space or full lower-degree correction differs')
    labels = [int(x,16) for x in archive['labels']]
    if [fit.evaluate(chart,x) for x in labels]!=archive['binary_anf_bits']:
        raise AssertionError('factor model disagrees on archived physical labels')
    return (dict(setup_field_products=setup,recognition_field_products=chart.mul.calls-before,
                 input_sha256=archive['trace_sha256'],factor_masks=list(map(hex,fit.masks)),
                 syndrome=fit.syndrome,labels_checked=len(labels)),
            dict(recognition_seconds=seconds,process_peak_bytes=peak,rss_budget_bytes=256<<20,within_budget=peak<=256<<20))


def joined(trace,count):
    pieces = [{} for _ in range(count)]
    for i,(k,v) in enumerate(trace.items()):
        pieces[i%count][k] = v
    def merge(a,b):
        return binary.combine(chain(a.items(),b.items()))
    left = {}
    for part in pieces:
        left = merge(left,part)
    while len(pieces)>1:
        pieces = [merge(pieces[j],pieces[j+1]) if j+1<len(pieces) else pieces[j]
                  for j in range(0,len(pieces),2)]
    if left!=pieces[0] or left!=trace:
        raise AssertionError('coefficient sums depend on their parenthesization')
    return left


def check_partial_counts(fit,masks,s,rng):
    # Independent reference: sum the eight binary characters of the planted equations.
    all_bits = (1<<s)-1
    queries = [(0,0),(all_bits,0)]
    for _ in range(30):
        fixed = rng.getrandbits(s)
        queries.append((fixed,fixed&rng.getrandbits(s)))
    positive = 0
    for fixed,values in queries:
        total = 0
        for word in range(8):
            row = 0
            for i,m in enumerate(masks):
                if word&(1<<i):
                    row ^= m
            if not row&~fixed:
                total += (-1)**((word.bit_count()+(values&row).bit_count())%2)
        expected = (total<<(s-fixed.bit_count()))//8
        count,model = fit.coset_completion(s,fixed,values)
        if count!=expected or (model is None)!=(expected==0):
            raise AssertionError('partial model count disagrees with the character sum')
        if model is not None:
            positive += 1
            if model&fixed!=values or not all((m&model).bit_count()%2 for m in masks):
                raise AssertionError('returned label fails original physical constraints')
    return dict(queries=len(queries),sat=positive,unsat=len(queries)-positive,
                unrestricted_models=str(1<<(s-3)))


def trial(s,transport=False):
    chart = chart_for(s)
    rng = Random(60491+s)
    masks = []
    while len(masks)<3:
        mask = rng.randrange(1,1<<s)
        if len(binary.minor.binary_basis([*masks,mask]))>len(masks):
            masks.append(mask)
    trace = chart.product_trace(masks)
    shape = previous.coefficient_hash(trace,s)
    labels = list(range(1<<s)) if s<=9 else [rng.getrandbits(s) for _ in range(48)]
    expected = [int(all((m&t).bit_count()%2 for m in masks)) for t in labels]
    if transport:
        fwd,back = recoding(s,61517+s)
        ftab,btab = (witness.linear_tables([change(1<<j) for j in range(s)]) for change in (fwd,back))
        def transported(x,y):
            return witness.linear_image(chart_raw.mul(witness.linear_image(x,btab),witness.linear_image(y,btab)),ftab)
        chart_raw = chart
        chart = binary.BinaryTraceChart(s,witness.linear_image(chart_raw.basis[0],ftab),transported)
        labels = [witness.linear_image(x,ftab) for x in labels]
        masks = [sum(((m&b).bit_count()%2)<<j for j,b in enumerate(back(1<<i) for i in range(s))) for m in masks]
    trace = joined(trace,127)
    calls = []
    def read(key):
        calls.append(key)
        return trace.get(key,0)
    roots = factors.propose_duals(chart,read)
    fit = chart.factor_cubic(trace)
    if fit is None or not fit.syndrome or [fit.evaluate(chart,x) for x in labels]!=expected:
        raise AssertionError('failed on transported or unannounced factors')
    partials = check_partial_counts(fit,masks,s,rng)
    hom = fit.homogeneous_masks()
    if any(int(all((m&t).bit_count()%2 for m in hom))!=v for t,v in zip(labels,expected)):
        raise AssertionError('the lifted product fails in the original coordinates')
    span = binary.minor.binary_basis(masks)
    if len(span)!=3 or any(binary.minor.coordinates(m,span)==0 for m in fit.masks):
        raise AssertionError('recovered physical linear forms span the wrong space')
    step = next((k for k in range(2,s) if gcd(k,s)==1 and
                 all((j*k)%s not in (1,s-1) for j in (1,2,3))),None)
    disjoint = False
    if step is not None:
        ids = []
        def read_other(k):
            ids.append(k)
            return trace.get(k,0)
        alternate = factors.propose_duals(chart,read_other,step=step)
        disjoint = set(ids).isdisjoint(calls)
        if alternate!=roots or not disjoint:
            raise AssertionError('reconstruction with a disjoint set of minors failed')
    # A late full orbit leaves the proposal unchanged but invalidates the certificate.
    keys = [(0,a,b) for a,b,period,_ in orbit_partition(s,()) if period==s and (0,a,b) not in calls]
    corrupted = None
    if keys:
        corrupted = keys[-1]
        bad = dict(trace)
        bad[corrupted] = bad.get(corrupted,0)^1
        if factors.propose_duals(chart,lambda k:bad.get(k,0))!=roots or chart.factor_cubic(bad) is not None:
            raise AssertionError('accepted an invalid completion of the same three words')
    # The zero constant entry is implicit. Adding a constant to the whole function
    # complements the positive coset, keeping its top while losing a one-coset fit.
    complement = chart.factor_cubic(trace,1)
    if complement is None or complement.masks!=fit.masks or complement.syndrome is not None:
        raise AssertionError('top-degree recognition conflated a product with its complement')
    if any(complement.evaluate(chart,t)==v for t,v in zip(labels[:8],expected[:8])):
        raise AssertionError('the complement lost its lower-degree correction')
    # A corruption even at one of the three recovery coordinates cannot
    # preserve decomposability when the disjoint set still determines the space.
    anchor_rejected = None
    if disjoint:
        bad = dict(trace)
        bad[calls[0]] = bad.get(calls[0],0)^1
        anchor_rejected = chart.factor_cubic(bad) is None
        if not anchor_rejected:
            raise AssertionError('accepted an altered pivot coefficient')
    n = prod((1<<s)-(1<<i) for i in range(3))//168
    return dict(width=s,coordinate_shears=3*s if transport else 0,input_sha256=shape,
                proposal_reads=len(calls),distinct_proposal_words=len(set(calls)),distinct_factor_spaces=str(n),
                minimum_fixed_message_bits=(n-1).bit_length(),distinct_homogeneous_products=str(7*n),
                cubic_orbits=len(orbit_partition(s,())),second_frobenius_step=step,second_disjoint_proposal=disjoint,
                chain_depth=126,tree_depth=7,checked_labels=len(labels),masks=list(map(hex,fit.masks)),
                syndrome=fit.syndrome,corrupted_orbit=corrupted,pivot_corruption_rejected=anchor_rejected,
                complement_accepted_as_exact_product=False,partial_assignments=partials)


def measure():
    report,timings = {},{}
    for kind in ('expansion','determinants'):
        with ProcessPoolExecutor(max_workers=1,mp_context=get_context('spawn')) as pool:
            report[kind],timings[kind] = pool.submit(measured_route,kind).result()
    archive = json.loads(ARCHIVE.read_text())
    border = {key:archive['border'][key] for key in ('applications','tape_term_visits')}
    controls = [trial(s,transport=True) for s in (4,5,6,7,9,11,22,82,191,785)]
    return dict(routes=report,controls=controls,archived_fixed_mark_border=border),timings


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--timings',type=Path)
    args = parser.parse_args()
    result,times = measure()
    for path,record in ((args.output,result),(args.timings,times)):
        if path is not None:
            path.parent.mkdir(parents=True,exist_ok=True)
            with TemporaryDirectory(dir=path.parent) as temp:
                tmp = Path(temp)/'result.json'
                tmp.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
                tmp.replace(path)
