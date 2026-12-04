"""Reproduce the fixed-profile minima and replay witnesses in the original binary coordinates."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path
from random import Random

from . import cnf_palette_cubic_profiles as profiles
from .cnf_palette_cubic_line_width import compact_cubic
from .measure_cnf_palette_trace_seed import polynomial_field


def first_field(s):
    for low in range(3,1 << s,2):
        modulus = (1 << s)|low
        try:
            mul,_ = polynomial_field(s,modulus)
        except AssertionError:
            continue
        return modulus,mul
    raise AssertionError('no irreducible polynomial')


class CountProducts:
    def __init__(self,mul):
        self.raw = mul
        self.calls = 0

    def __call__(self,a,b):
        self.calls += 1
        return self.raw(a,b)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def monomials(s):
    return [sum(1 << i for i in indices) for d in range(4) for indices in combinations(range(s),d)]


def linear(row,t):
    v = 0
    while t:
        bit = t & -t
        v ^= row[bit.bit_length()-1]
        t ^= bit
    return v


def evaluate(terms,t):
    if t.bit_count()>3:
        return sum((v&t)==v for v in terms)%2
    v,result = t,0
    while v:
        result ^= v in terms
        v = (v-1)&t
    return result^(0 in terms)


def verify(s,left,target,fit,labels,mul):
    """Independently evaluate the field products and free selector, including t=0."""
    right = fit['right_slopes']
    assert len(right)==len(left)+1 and all(len(row)==s for row in right)
    selector,target = set(fit['selector_terms']),set(target)
    assert all(v.bit_count()<=2 and v.bit_length()<=s for v in selector)
    trace_mask = 0
    for i in range(s):
        x = z = 1 << i
        for _ in range(1,s):
            x = mul(x,x)
            z ^= x
        if z:
            trace_mask |= 1 << i
    for t in labels:
        v = mul(mul(t,t),linear(right[-1],t))
        for a,b in zip(left,right):
            v ^= mul(linear(a,t),linear(b,t))
        actual = ((trace_mask&mul(t,v)).bit_count()%2)^evaluate(selector,t)
        assert actual==evaluate(target,t),(s,t,actual)
    return len(labels)


def packed_words(chart):
    """Count 64-bit limbs of the retained equation, parity-check and witness-tag integers."""
    values = list(chart.low.values())+chart.checks
    for _,(row,tag) in chart.pivots:
        values.extend((row,tag))
    return sum((v.bit_length()+63)//64 for v in values)


def census(s):
    modulus,raw = first_field(s)
    mul = CountProducts(raw)
    k = profiles.mark_lower_bound(s)
    candidates = []
    last_count = s  # The public generator first recovers the field unit with s products.
    def record(offset,chart):
        nonlocal last_count
        missing = chart.excluded_monomial()
        candidates.append(dict(offset=offset,rank=chart.rank,codimension=chart.codimension,
                               excluded_monomial=missing,field_products=mul.calls-last_count,
                               row_xors=chart.row_xors,retained_equation_words=packed_words(chart)))
        if missing is not None:
            candidates[-1]['parity_checks_hex'] = [hex(v) for v in chart.checks]
            assert chart.solve([missing]) is None and compact_cubic([missing],chart.profiles,s,raw) is None
        if s in (11,16,22,32):
            low = 1+s+comb(s,2)
            ranks = [profiles.CubicChart(chart.profiles[:j],s,raw).rank-low for j in range(k)]
            ranks.append(chart.rank-low)
            assert all(rank<=profiles.cubic_rank_bound(s,j) for j,rank in enumerate(ranks))
            candidates[-1]['prefix_cubic_ranks'] = ranks
        last_count = mul.calls
    chart,method = profiles.universal_chart(s,mul,observe=record)
    assert method[0]=='reciprocal',('lower bound still open for the reciprocal library',s)
    probes = monomials(s)
    assert chart.rank==len(probes)
    rng = Random(97200+s)
    target = [m for m in probes if rng.randrange(2)]
    fit = chart.solve(target)
    assert fit is not None
    labels = probes+[rng.randrange(1 << s) for _ in range(32)]
    validation = CountProducts(raw)
    verified = verify(s,chart.profiles,target,fit,labels,validation)
    result = dict(width=s,modulus=hex(modulus),moduli_tested=((modulus^(1 << s))-1)//2,
                marks=k,coordinate_marks=s-2,
                pure_marks=len(profiles.pure_powers(s)),unit_recovery_products=s,candidates=candidates,
                cubic_dimension=comb(s,3),target_sha256=digest(target),witness_sha256=digest(fit),
                probes_and_dense_checks=verified,validation_products=validation.calls)
    if s in (11,22,44):
        result['witness'] = fit
    return result


def exhaustive_pure_minimum(s):
    """Independent enumeration of all allowed distance sets against anchored vertex triples."""
    requirements = set()
    for a,b in combinations(range(1,s),2):
        edges = [min(d,s-d) for d in (a,b,b-a)]
        if 1 not in edges:
            requirements.add(sum(1 << (d-2) for d in set(edges)))
    for n in range(s//2):
        for chosen in combinations(range(s//2-1),n):
            bits = sum(1 << d for d in chosen)
            if all(bits&req for req in requirements):
                return n
    raise AssertionError('full distance set should cover every triangle')


def recoding(s,seed):
    """An invertible, explicitly reversible change of binary coordinates."""
    rng = Random(seed)
    ops = [tuple(rng.sample(range(s),2)) for _ in range(3*s)]
    def apply(t,sequence):
        for a,b in sequence:
            if (t >> a)&1:
                t ^= 1 << b
        return t
    return lambda x:apply(x,ops),lambda x:apply(x,reversed(ops))


def hidden_trial(s):
    _,raw = first_field(s)
    forward,back = recoding(s,97400+s)
    def mul(a,b):
        return forward(raw(back(a),back(b)))
    rng = Random(97500+s)
    bases = profiles.frobenius_basis(s,raw)
    # Reverse the signed distances, scale independently and shuffle the slots.
    specs = [(rng.randrange(1,1 << s),s-d) for d in profiles.pure_powers(s)]+[(0,0)]
    rng.shuffle(specs)
    maps = [[forward(raw(c,linear(bases[d],back(1 << j)))) for j in range(s)] for c,d in specs]
    count = CountProducts(mul)
    chart = profiles.prepare_chart(maps,s,count)
    preparation = count.calls
    assert isinstance(chart,profiles.PowerChart) and chart.codimension==0
    assert chart.specs==tuple((forward(c),d) for c,d in specs)
    probes = monomials(s)
    target = [m for m in probes if rng.randrange(2)]
    fit = chart.solve(target)
    assert fit is not None
    labels = list(range(1 << s)) if s<=9 else probes+[rng.randrange(1 << s) for _ in range(64)]
    checked = verify(s,maps,target,fit,labels,mul)
    generic_count = CountProducts(mul)
    generic = profiles.CubicChart(maps,s,generic_count)
    assert generic.rank==chart.rank
    verify(s,maps,target,generic.solve(target),labels,mul)
    # Withhold the generator and conjugate an optimal mixed library as well.
    original,method = profiles.universal_chart(s,raw)
    mixed = [[forward(linear(row,back(1 << j))) for j in range(s)] for row in reversed(original.profiles)]
    other = profiles.prepare_chart(mixed,s,mul)
    assert other.rank==len(probes)
    mixed_fit = other.solve(target)
    assert mixed_fit is not None
    verify(s,mixed,target,mixed_fit,labels,mul)
    return dict(width=s,physical_unit=forward(1),marks=len(specs),specs=chart.specs,rank=chart.rank,
                recognition_products=preparation,solve_products=count.calls-preparation,verified_labels=checked,
                same_pure_maps_generic_setup_products=generic_count.calls,
                same_pure_maps_generic_setup_xors=generic.row_xors,
                method_before_recoding=method,mixed_marks=len(mixed),mixed_rank=other.rank,
                pure_witness_sha256=digest(fit),mixed_witness_sha256=digest(mixed_fit))


def coordinate_fit(target,s,dual,unit):
    """Direct coordinate baseline. Each cubic is exactly a single trace product."""
    right = [[0]*s for _ in range(s-1)]
    selector = []
    for term in target:
        if term.bit_count()<3:
            selector.append(term)
        else:
            i,j,h = (n for n in range(s) if (term >> n)&1)
            right[i][j] ^= dual[h]
    left = [[unit if j==i else 0 for j in range(s)] for i in range(s-2)]
    return left,dict(selector_terms=sorted(selector),right_slopes=right)


def comparison(s):
    _,raw = first_field(s)
    count = CountProducts(raw)
    reductions = []
    def observe(offset,chart):
        reductions.append(chart.row_xors)
    chart,_ = profiles.universal_chart(s,count,observe=observe)
    setup = count.calls
    probes = monomials(s)
    rng = Random(97600+s)
    axes = [1 << i for i in range(s)]
    _,gram = profiles.trace_gram(axes,count,1)
    dual = profiles.trace_duals(gram)
    coordinate_setup = count.calls-setup
    rows = []
    for density in (0.02,0.5):
        target = [m for m in probes if rng.random()<density]
        cache = chart.solve(target)
        assert cache is not None
        before = count.calls
        baseline = compact_cubic(target,chart.profiles,s,count)
        assert baseline is not None and baseline['rank']==chart.rank
        left,coord = coordinate_fit(target,s,dual,1)
        for maps,fit in ((chart.profiles,cache),(chart.profiles,baseline),(left,coord)):
            verify(s,maps,target,fit,probes,raw)
        rows.append(dict(terms=len(target),one_shot_products=count.calls-before,
                         one_shot_row_xors=baseline['row_xors'],cache_solve_products=0,
                         cache_pivot_visits=len(chart.pivots),coordinate_slope_xors=sum(t.bit_count()==3 for t in target),
                         checked_labels_per_scheme=len(probes)))
    return dict(width=s,profiles=len(chart.profiles),cache_setup_products=setup,cache_setup_row_xors=sum(reductions),
                cache_equation_words=packed_words(chart),coordinate_marks=s-2,coordinate_setup_products=coordinate_setup,
                targets=rows)


def joins():
    # Reuse the membership checks at the failed offset, retaining precisely one bit.
    s = 11
    _,mul = first_field(s)
    left = profiles.reciprocal_profiles(s,1,1,mul,1)
    chart = profiles.CubicChart(left,s,mul)
    assert chart.codimension==1
    rng = Random(97711)
    leaves = [rng.getrandbits(comb(s,3)) for _ in range(127)]
    def join(rows,balanced):
        rows = list(rows)
        depth = 0
        while len(rows)>1:
            if balanced:
                rows = [rows[i]^rows[i+1] if i+1<len(rows) else rows[i] for i in range(0,len(rows),2)]
            else:
                rows[:2] = [rows[0]^rows[1]]
            depth += 1
        return rows[0],depth
    results = []
    for balanced in (True,False):
        total,depth = join(leaves,balanced)
        syndrome,_ = join([chart.syndrome(v) for v in leaves],balanced)
        assert chart.syndrome(total)==syndrome
        for bit in (0,1):
            # One optional final leaf toggles the answer and supplies both controls.
            adjustment = bit << chart.cubics[chart.excluded_monomial()]
            terms = [m for m,i in chart.cubics.items() if ((total^adjustment) >> i)&1]
            fit = chart.solve(terms)
            assert (fit is None)==bool(syndrome^bit)
            assert (compact_cubic(terms,left,s,mul) is None)==(fit is None)
            if fit is not None:
                verify(s,left,terms,fit,monomials(s),mul)
        results.append(dict(depth=depth,joins=126,recognition_bits=chart.codimension,root_syndrome=syndrome))
    return results


def measure():
    census_rows = [census(s) for s in range(4,45)]
    pure_checks = []
    for s in range(4,129):
        chosen = profiles.pure_powers(s)
        orbits = profiles.orbit_partition(s,chosen)
        assert sum(d for _,_,d,c in orbits if c)==comb(s,3)
        if s<=32:
            assert len(chosen)==exhaustive_pure_minimum(s)
        pure_checks.append(dict(width=s,marks=len(chosen)))
    return dict(width_census=census_rows,pure_covers=pure_checks,exhaustive_pure_through=32,
                hidden=[hidden_trial(s) for s in (6,9,13,16,24)],
                comparisons=[comparison(s) for s in (8,12,16,22)],xor_joins=joins())


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    result = measure()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
