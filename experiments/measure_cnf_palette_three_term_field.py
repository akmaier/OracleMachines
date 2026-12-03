"""Audit the weighted GF(64) rule and the exact number of clean field pairs."""
from argparse import ArgumentParser
from collections import Counter
from functools import reduce
from hashlib import sha256
from itertools import combinations, product
import json
from operator import xor
from pathlib import Path
from random import Random

from . import measure_cnf_palette_joint_six_field as prior
from . import cnf_palette_field_products as clean

codes, meter = prior.codes, prior.meter


def wrong_labels(phase, values, copies, fit, field):
    table,powers,trace,inverse = field
    wrong = []
    terms = [((fit.selector_truth >> t) & 1) for t in range(64)]
    for j in range(6):
        for t in range(64):
            if t & (1 << j):
                terms[t] ^= terms[t^(1 << j)]
    assert all(not a or m.bit_count()<=2 for m,a in enumerate(terms))
    for t,value in enumerate(values):
        point = reduce(xor,(col for j,col in enumerate(fit.slope_basis) if t & (1 << j)),value)
        sign = ((phase ^ fit.selector_truth) >> t) & 1
        for i in range(copies):
            b,c = point & 63,(point >> 6) & 63
            point >>= 12
            y = table[b][inverse[t]]
            assert table[t][y]==b and (t or not c)
            sign ^= trace[table[y][c]]
        if sign:
            wrong.append(t)
    return tuple(wrong)


def orbit_census():
    field = prior.field_arithmetic()
    table,powers,trace,inverse = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    checks = [powers[z][21] | (powers[z][27] << 6) for z in inverse]
    # Build the quotient from indicator coordinates of the opposite slope.
    # This uses polynomial multiplication and a binary basis unlike the online solver.
    columns = {}
    for e in prior.POWERS:
        for j in range(6):
            quot = [table[table[1 << j][row[e]]][z] for row,z in zip(powers,inverse)]
            columns[e,j] = tuple(reduce(xor,(checks[t] for t in range(1,64)
                                  if t & (1 << v) and trace[table[q][quot[t]]]),0)
                                  for v in range(6) for q in (1,2,4,8,16,32))
    distances = {}
    for weight in range(3):
        for labels in combinations(range(1,64),weight):
            distances.setdefault(reduce(xor,(checks[t] for t in labels),1),weight)

    reports = []
    total_misses,trial_hist = Counter(),Counter()
    baseline_trials,comparison = Counter(),Counter()
    witness = sha256()
    offline = Counter(field_multiplication_table_entries=4096,
                      obstruction_column_sets=len(columns),error_sets_through_weight_two=2017)
    max_work = max_peak = sum_work = transported = 0
    for length in range(4):
        for support in combinations(prior.POWERS,length):
            pending = set(product(range(63),repeat=max(0,length-1)))
            misses = Counter()
            reps = 0
            while pending:
                offline['tuples_scanned_to_select_representatives'] += len(pending)
                ratios = min(pending)
                action = {}
                for j in range(6):
                    for h in range(21):
                        member = tuple((v*(1 << j)+3*h*(e-support[0]))%63
                                       for v,e in zip(ratios,support[1:]))
                        action.setdefault(member,(j,h))
                assert action.keys()<=pending, ('overlapping orbits',support,ratios)
                pending.difference_update(action)
                offline['group_actions'] += 126
                offline['normalized_members_accounted_for'] += len(action)
                coeffs = (1,)+tuple(powers[2][v] for v in ratios)
                values = [reduce(xor,(table[c][row[e]] for e,c in zip(support,coeffs)),0)
                          for row in powers]
                parts = [columns[e,j] for e,c in zip(support,coeffs) for j in range(6) if c & (1 << j)]
                image = {0}
                for vector in zip(*parts):
                    delta = reduce(xor,vector)
                    if delta not in image:
                        image |= {x^delta for x in image}
                weight = min(distances[s] for s in image if s in distances)
                run = meter(272)
                fit = codes.solve_refinement(phase,values,2,run,joint_slopes='orbit')
                assert fit and fit.orbit_parameters and len(fit.missed_labels)==weight, (support,ratios)
                assert wrong_labels(phase,values,2,fit,field)==fit.missed_labels, (support,ratios)
                run.visit('independent_full_label_check',64*(6*8+2*32+6*6))
                sum_work += run.work
                max_work,max_peak = max(max_work,run.work),max(max_peak,run.peak)
                direct = meter(272)
                try:
                    baseline = codes.solve_refinement(phase,values,2,direct,joint_slopes='enumerate')
                    assert baseline and len(baseline.missed_labels)==weight
                    assert wrong_labels(phase,values,2,baseline,field)==baseline.missed_labels
                    direct.visit('independent_full_label_check',64*(6*8+2*32+6*6))
                except prior.prior.prior.previous.LimitReached:
                    comparison['direct_budget_exhaustions'] += 1
                else:
                    baseline_trials[baseline.templates_tried] += 1
                    comparison['direct_cheaper' if direct.work<run.work else 'orbit_cheaper_or_equal'] += 1
                comparison['direct_work_including_capped_runs'] += direct.work
                misses[weight] += len(action)
                trial_hist[fit.templates_tried] += 1
                reps += 1
                witness.update(bytes((length,*support,*ratios,weight,*fit.missed_labels)))
                witness.update(fit.selector_truth.to_bytes(8,'little'))
                for col in fit.slope_basis:
                    witness.update(col.to_bytes(3,'little'))
                # Independently solve the last member in each orbit in its own chart.
                member = max(action)
                if member!=ratios:
                    coeffs = (1,)+tuple(powers[2][v] for v in member)
                    vals = [reduce(xor,(table[c][row[e]] for e,c in zip(support,coeffs)),0)
                            for row in powers]
                    check = codes.solve_refinement(phase,vals,2,meter(),joint_slopes='orbit')
                    assert check and check.orbit_parameters and len(check.missed_labels)==weight
                    assert wrong_labels(phase,vals,2,check,field)==check.missed_labels
                    transported += 1
            total_misses.update(misses)
            reports.append(dict(support=support,orbits=reps,cases=sum(misses.values()),misses=dict(misses)))
    assert sum(total_misses.values())==479126 and len(reports)==176
    return dict(profiles=reports,orbits=sum(r['orbits'] for r in reports),
                normalized_cases=sum(total_misses.values()),minimum_misses=dict(total_misses),
                canonical_trials=dict(trial_hist),additionally_checked_orbit_members=transported,
                direct_trials=dict(baseline_trials),canonical_comparison=dict(comparison),
                offline_partition_counts=dict(offline),
                canonical_solve_and_check_work=sum_work,largest_solve_and_check=max_work,
                largest_online_peak_words=max_peak,witness_sha256=witness.hexdigest())


def generic_field(s):
    """Build and check primitive polynomial-basis arithmetic for independent verification."""
    modulus = {4:19,5:37,6:67,7:131,8:285,9:529,10:1033}[s]
    size = 1 << s
    def mul(a,b):
        result = 0
        while b:
            if b & 1:
                result ^= a
            b >>= 1
            a <<= 1
            if a & size:
                a ^= modulus
        return result
    powers = [1]
    for _ in range(size-2):
        powers.append(mul(powers[-1],2))
    assert len(set(powers))==size-1 and mul(powers[-1],2)==1
    logs = [0]*size
    for i,x in enumerate(powers):
        logs[x] = i
    def power(x,n):
        return powers[n*logs[x]%(size-1)] if x else 0
    trace = [reduce(xor,(power(x,1 << i) for i in range(s))) for x in range(size)]
    assert set(trace)=={0,1}
    return (logs,powers,trace),mul,power


def product_cases():
    records = []
    for s in range(4,11):
        tables,mul,power = generic_field(s)
        _,powers,trace = tables
        n = s-3
        order = len(powers)
        high = trace.index(1)
        rng = Random(95411+s)
        degrees = [1 << i for i in range(2,s-1)]
        for kind in ('hyperbolic','opposite_parity','random'):
            terms = [(degrees[i]+degrees[i+1]-1,1) for i in range(0,n-1,2)]
            if kind=='opposite_parity':
                terms.append((order,high))
            if kind=='random':
                terms = [(a+b-1,rng.randrange(order+1)) for i,a in enumerate(degrees) for b in degrees[i:]]
                terms.append((order,rng.choice((0,high))))
            word = sum((reduce(xor,(trace[mul(c,power(t,e))] for e,c in terms),1)
                        ^ ((t & 3)==3)) << t for t in range(order+1))
            run = meter()
            fit = clean.minimum_products(word,s,tables,run)
            assert fit and fit.pairs in (fit.polar_rank//2,fit.polar_rank//2+1)
            if kind!='random':
                assert fit.pairs==n//2+(kind=='opposite_parity')
            mark = run.work
            for t in range(order+1):
                point = reduce(xor,(v for j,v in enumerate(fit.slope_basis) if t & (1 << j)),0)
                sign = (fit.selector_truth >> t) & 1
                for _ in range(fit.pairs):
                    b,c = point & order,(point >> s) & order
                    if t:
                        sign ^= trace[mul(mul(b,c),power(t,order-1))]
                    point >>= 2*s
                assert sign==((word >> t) & 1)
            run.visit('independent_polynomial_sign_check',
                      (order+1)*(8*s+fit.pairs*(32*s+24)+(order+64)//64))
            records.append(dict(width=s,kind=kind,polar_rank=fit.polar_rank,pairs=fit.pairs,
                                fit_work=mark,check_work=run.work-mark,peak_words=run.peak,
                                slope_basis=fit.slope_basis,selector_truth=fit.selector_truth))
    return records


def physical_cases():
    rows = []
    field = prior.field_arithmetic()
    table,powers,trace,_ = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    for support,copies,mode in [(((12,1),(18,5),(48,51)),2,'linear'),
                                (((6,1),(10,2),(24,3)),2,'permutation'),
                                (((18,1),(40,39),(48,45)),2,'named'),
                                (((12,1),(24,2),(36,3)),3,'linear'),
                                (((34,1),(36,2),(48,3)),4,'linear'),
                                (tuple(zip(prior.POWERS,range(1,11))),2,'linear'),
                                (tuple((e,i+1) for i,e in enumerate(prior.POWERS) if e!=20),3,'linear')]:
        terms = set()
        for e,c in support:
            terms.symmetric_difference_update(prior.prior.refinement_terms(copies,e,c))
        values = [reduce(xor,(table[c][row[e]] for e,c in support),0) for row in powers]
        native = codes.solve_refinement(phase,values,copies,meter(),joint_slopes='orbit')
        assert native and wrong_labels(phase,values,copies,native,field)==native.missed_labels
        expected = len(native.missed_labels)
        for strategy in (('orbit','enumerate') if copies==2 and len(support)<=3 else ('orbit',)):
            row = prior.prior.physical(copies,21,mode,95413,extra_terms=terms,
                                       expected_misses=expected,joint_slopes=strategy)
            assert row['field']['status'] in (('checked','budget') if strategy=='enumerate' else ('checked',))
            rows.append(dict(strategy=strategy,support=support,**row))
    return rows


def previous_seed_control():
    """Test the formerly sufficient three seeds under every normalized chart change."""
    field = prior.field_arithmetic()
    table,powers,trace,inverse = field
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    values = [row[6] ^ table[8][row[36]] ^ table[58][row[48]] for row in powers]
    selectors = [prior.six.truth((m,)) for m in range(1,64) if m.bit_count()<=2]
    def columns(left):
        coeff = [table[v][z] for v,z in zip(left,inverse)]
        return [sum(trace[table[q][coeff[t]]] << t for t in range(1,64) if t & (1 << j))
                for j in range(6) for q in (1,2,4,8,16,32)]
    common = selectors+columns([row[4] for row in powers])
    failed = []
    for seed in codes.JOINT_TEMPLATES+((8,16,32),):
        for shift in range(21):
            left = [reduce(xor,(table[powers[2][3*shift*(e-6)%63]][row[e]] for e in seed),v)
                    for v,row in zip(values,powers)]
            run = meter()
            rows = prior.echelon(common+columns(left),run)
            rem = prior.remainder(phase,rows,run)
            if seed==(8,16,32):
                assert rem==0 and shift==0
                break
            assert rem
            failed.append(dict(seed=seed,shift=shift,rank=len(rows),remainder=rem))
    fit = codes.solve_refinement(phase,values,2,meter(),joint_slopes='orbit')
    assert fit and not fit.missed_labels and not wrong_labels(phase,values,2,fit,field)
    return dict(support=(6,36,48),coefficients=(1,8,58),failed=failed,
                extra_unit_seed=(8,16,32),weighted_parameters=fit.orbit_parameters,
                weighted_slope_basis=fit.slope_basis,weighted_selector=fit.selector_truth)


def measure():
    if not __debug__:
        raise RuntimeError('The finite certificate requires Python assertions enabled.')
    return dict(census=orbit_census(),clean_products=product_cases(),physical=physical_cases(),
                previous_seed_control=previous_seed_control(),
                ten_directions=prior.prior.native(12,joint_slopes=True),
                shared_data=prior.shared_data(reserved_pairs=2,joint_slopes=True))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    path = parser.parse_args().destination
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
