"""Verify the tile-word counter, finite interface and growing set of distinguishable words."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict
from itertools import combinations, permutations, product
import json
from math import comb
from pathlib import Path

from .cnf_cubic_block_counts import count_products
from .cnf_cubic_cross_components import Work, _LimitReached, _finish, component_charts, cross_component_plan
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_periodic_cycles import _trace_power, repetition
from .cnf_cubic_tile_words import switched_tile_plan, tile_word, tile_word_plan, trace_polynomial
from .measure_cnf_cubic_block_runs import placed
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_cycle_cuts import FLAGS, comparison, numeric_trace
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP, pair_fixture
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_shore_orbits import raw, resources


def labeled_words(n):
    phases = set()
    if n % 4:
        return phases
    for letters in product((0,1), repeat=n//4):
        for b in (0,1):
            bits = tuple(bit ^ letter for letter in letters for bit in (0,b,1,1-b))
            for offset in range(4):
                phases.add(phase_mask(bits[offset:] + bits[:offset]))
    assert len(phases) == 8*2**(n//4)-12
    return phases


def strict_repeat(word, phase, bg, chart, rep, search, *, use_tiles):
    """One budget for the exact-repeat route, the new recognizer and a potential fallback."""
    work = Work(CAP, steps=search)
    try:
        if use_tiles:
            work.charge(1)
            if len(rep.segment) == 8:
                plan = switched_tile_plan(word, phase, chart[0], bg, 0, work)
                if plan is not None:
                    return plan if plan.states <= CAP else None
        radix = 1 << (2*len(word)).bit_length()
        table, _ = _trace_power(rep, radix, work, True)
        plan = _finish(len(word), chart, bg, 0, table, radix, work)
    except _LimitReached:
        return None
    return plan if plan.states <= CAP else None


def census(n, inverted=False):
    h = n//2
    edges = geometry(h, 'long cycle')
    if inverted:
        edges = set(combinations(range(n),2)) - edges
    masks, signs, rows = chart_input(h, edges)
    spectrum = physical_spectrum(h, edges)
    shift = (1 << n)-1 if (comb(n,2)-n+1) % 2 else 0
    width = 3*len(masks)*(n-2) - len(masks) - n - 1
    literal = labeled_words(n)
    portfolio, shared, shared_probe, rejected = Counter(), Counter(), Counter(), Counter()
    switched = checked = exact = 0
    cases = []
    for orbit in cycle_phases(h):
        phase, labels = orbit[0], len(orbit)
        checked += labels
        z = spectrum[phase ^ shift]
        assert all(spectrum[p ^ shift] == z for p in orbit)
        expected = (1 << width) - 2*physical_answer(n,z)
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        flags = dict(**FLAGS, cycle_cuts=True, run_powers=True, compile_limit=CAP)
        old, new = (pair_sign_plan(*args, **flags, tile_words=v) for v in (False,True))
        for plan in (old,new):
            if plan.states <= CAP:
                assert plan.bias() == expected
        portfolio.update(comparison(old.states <= CAP, new.states <= CAP, labels))
        bg, chart = component_charts(rows, phase)[int(inverted)]
        word = chart[2][0][0][1]
        frame = tile_word(word, Work(None))
        assert all((frame is not None) == (p in literal) for p in orbit)
        probe = Work(None)
        candidate = switched_tile_plan(word, phase, chart[0], bg, 0, probe)
        if candidate is not None:
            switched += labels
            sequential = cross_component_plan(rows, phase, 0, charts=((bg,chart),))
            assert dict(candidate.profiles_and_weights()) == sequential.terms and candidate.bias() == expected
            cases.append(dict(phase=phase, labels=labels, letters=frame.letters, before=old.states,
                              after=new.states, search=candidate.search, sequential=sequential.states))
        else:
            rejected[probe.steps] += labels
        # Debit the entire front-end probe before giving the old portfolio its residual allowance.
        front = candidate
        if candidate is None and probe.steps < CAP:
            front = pair_sign_plan(*args, **dict(flags,compile_limit=CAP-probe.steps),tile_words=False)
            if front.states+probe.steps > CAP:
                front = None
        front_fits = front is not None and front.states <= CAP
        if front_fits:
            assert front.bias() == expected
        shared_probe.update(comparison(old.states <= CAP,front_fits,labels))
        search = Work(None)
        rep = repetition(word, search)
        if rep is not None and rep.defect is None:
            exact += labels
            old_one, new_one = (strict_repeat(word, phase, bg, chart, rep, search.steps, use_tiles=v)
                                for v in (False,True))
            for plan in (old_one,new_one):
                if plan is not None:
                    assert plan.bias() == expected
            shared.update(comparison(old_one is not None,new_one is not None,labels))
    assert checked == 1 << n and switched+sum(rejected.values()) == checked
    return dict(sites=n, inverted=inverted, checked=checked, framed=len(literal), switched=switched,
                portfolio=portfolio, shared_probe=shared_probe, exact_repeats=exact, shared_repeat=shared,
                rejected_steps=rejected, cases=cases)


def matrix(word, point):
    x,y,z = point
    a,b,c,d = 1,0,0,1
    for site in word:
        u, s = (x if site & 2 else y), 1-2*(site & 1)
        a,b,c,d = (a+b)*s,(a+b*z)*u,(c+d)*s,(c+d*z)*u
    return a,b,c,d


def multiply(left, right):
    a,b,c,d = left
    e,f,g,h = right
    return a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h


def determinant(rows):
    result = 0
    for order in permutations(range(len(rows))):
        inversions = sum(a > b for a,b in combinations(order,2))
        term = (-1)**inversions
        for row,i in zip(rows,order):
            term *= row[i]
        result += term
    return result


def minor_rank(gram):
    for size in range(len(gram),0,-1):
        subsets = list(combinations(range(len(gram)),size))
        for rows, cols in product(subsets,repeat=2):
            if determinant([[gram[i][j] for j in cols] for i in rows]):
                return size
    return 0


def rank_witness():
    tile = (2,0,3,1)
    flip = tuple(t ^ 1 for t in tile)
    rows = []
    for point in ((2,3,2), (2,3,1), (1,3,1)):
        a, b = matrix(tile,point), matrix(flip,point)
        p, d, q = a[0]+a[3], a[0]*a[3]-a[1]*a[2], numeric_trace(tile+flip,*point)
        for words in (((),tile,flip,tile+flip), (tile+tile,tile+flip,flip+tile,flip+flip)):
            gram = [[numeric_trace(u+v,*point) for v in words] for u in words]
            det = determinant(gram)
            basic = -((q-2*d)*(q-p*p+2*d))**2
            fixed = bool(words[0])
            assert det == (basic*(p*p*(q-p*p+2*d))**2 if fixed else basic)
            rows.append(dict(point=point, fixed_length=fixed, matrices=[a,b], gram=gram,
                             rank=minor_rank(gram), determinant=det))
    return rows


def bracelet(letters):
    variants = []
    for seq in (letters, letters[::-1]):
        flipped = tuple(v ^ 1 for v in seq)
        variants.extend(w[i:] + w[:i] for w in (seq,flipped) for i in range(len(seq)))
    return min(variants)


def partitions(n):
    tile = (2,0,3,1)
    fixed = (2,3,2)
    mixed = tile+tuple(v ^ 1 for v in tile)
    p, q = numeric_trace(tile,*fixed), numeric_trace(mixed,*fixed)
    x,y,z = fixed
    d = x*x*y*y*(z-1)**4
    suffixes = tuple(tuple(v ^ c for c in suffix for v in tile) for suffix in product((0,1),repeat=2))
    messages, closures, representatives = set(), set(), set()
    groups = {}
    witness = None
    for word in product((0,1),repeat=n):
        sites = tuple(v ^ bit for bit in word for v in tile)
        answers = tuple(numeric_trace(sites+w,*fixed) for w in suffixes)
        messages.add(answers)
        value = numeric_trace(sites,*fixed)
        closures.add(value)
        canonical = bracelet(word)
        if canonical in representatives:
            continue
        representatives.add(canonical)
        coefficients, _ = trace_polynomial(canonical,Work(None))
        assert sum(c*p**(n-2*i-2*j)*d**i*q**j for (i,j),c in coefficients.items()) == value
        key = tuple(sorted(coefficients.items()))
        if key in groups and witness is None:
            witness = [groups[key],canonical]
        groups[key] = canonical
    assert len(messages) == 2**n and len(closures) == len(groups)
    return dict(tiles=n, continuations=len(messages), numeric_traces=len(closures),
                formal_polynomials=len(groups), bracelets=len(representatives), same_trace_witness=witness)


def equal_trace_control(words):
    tile = (2,0,3,1)
    t = tuple(tuple(v ^ c for c in w for v in tile) for w in words)
    n = len(t[0])
    edges = geometry(n//2,'long cycle')
    rows = chart_input(n//2,edges)[2]
    profiles = []
    for sites in t:
        phase = phase_mask(tuple(v & 1 for v in sites))
        bg, chart = component_charts(rows,phase)[0]
        plan = tile_word_plan(chart[2][0][0][1],bg,0,Work(None))
        direct = cross_component_plan(rows,phase,0,charts=((bg,chart),))
        assert dict(plan.profiles_and_weights()) == direct.terms
        profiles.append(direct.terms)
    assert profiles[0] == profiles[1] and bracelet(words[0]) != bracelet(words[1])
    tests = []
    for suffix in product((0,1),repeat=2):
        ending = tuple(v ^ c for c in suffix for v in tile)
        tests.append([numeric_trace(w+ending,2,3,2) for w in t])
    assert any(a != b for a,b in tests)
    for k in (1,2,3,8):
        assert numeric_trace(t[0]*k,2,3,2) == numeric_trace(t[1]*k,2,3,2)
    return dict(words=words, profiles=len(profiles[0]), suffix_answers=tests, repetitions=[1,2,3,8])


def scaling(lengths, sign):
    n = 4*sum(lengths)
    edges = geometry(n//2, 'long cycle')
    rows = chart_input(n//2,edges)[2]
    phase = placed(lengths,sign)
    bg, chart = component_charts(rows,phase)[0]
    word = chart[2][0][0][1]
    plan = tile_word_plan(word,bg,0,Work(None))
    before = cross_component_plan(rows,phase,0,charts=((bg,chart),))
    assert dict(plan.profiles_and_weights()) == before.terms
    if n <= 24:
        width = 3*comb(n,2)*(n-2)-comb(n,2)-n-1
        assert ((1 << width)-plan.bias())//2 == physical_cross_walk(n//2,n//2,edges,phase)[0]
    # Evaluate the same width-four interface at two composition depths.
    frame = tile_word(word,Work(None))
    start = frame.offset
    tile = (word+word)[start:start+4]
    seeds = [matrix(tile,(2,3,2)), matrix(tuple(t ^ 1 for t in tile),(2,3,2))]
    level = [seeds[v] for v in frame.letters]
    sequential = level[0]
    for right in level[1:]:
        sequential = multiply(sequential,right)
    depth = 0
    while len(level)>1:
        level = [multiply(level[i],level[i+1]) if i+1 < len(level) else level[i] for i in range(0,len(level),2)]
        depth += 1
    assert level == [sequential] and sequential[0]+sequential[3] == numeric_trace(word,2,3,2)
    return dict(sites=n, lengths=lengths, sign=sign, sequential=before.states, resources=resources(plan),
                formal_terms=plan.trace_terms, formal_steps=plan.formal_steps, formal_slots=plan.formal_slots,
                expansion=asdict(plan.expansion), numeric_joins=len(frame.letters)-1, balanced_depth=depth)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    path = parser.parse_args().output
    options = dict(cycle_windows=True,cycle_intervals=True,split_intervals=True,
                   half_squares=True,cycle_cuts=True,run_powers=True,tile_words=True)
    phase = placed((1,1,1,1))
    cases = [raw(8,p,traced=p == phase,**options) for p in
             (phase,placed((1,1,1,1),-1),phase ^ 1,placed((2,2)))]
    recodes = [raw(8,phase,seed=seed,rename=names,transpose=t,invert=b,**options)
               for seed,names in ((37,None),(43,919)) for t,b in product((False,True),repeat=2)]
    for bg in (False,True):
        assert len({(v['current'],v['sha256']) for v in recodes if v['inverted']==bg}) == 1
    edges = geometry(10,'long cycle')
    unequal = placed((1,1,1,2))
    fixture = pair_fixture(20,edges,False,unequal,0,733,transpose=True)
    expected = physical_cross_walk(10,10,edges,unequal)[0]
    old, new = (count_products(fixture.width,fixture.blocks,max_states=7000,tile_words=v) for v in (False,True))
    assert new.count == expected and (old.count is None or old.count == expected)
    m,s,_ = chart_input(10,edges)
    unrestricted = pair_sign_plan(len(m),20,(s << 1) | (unequal << (len(m)+1)),m,**FLAGS,
                                  cycle_cuts=True,run_powers=True)
    assert ((1 << fixture.width)-unrestricted.bias())//2 == expected
    larger = dict(sites=20, cap=7000, previous=old.states_needed, current=new.states_visited,
                  previous_unrestricted=unrestricted.states,route=new.route,sha256=digest(expected))
    partition = [partitions(n) for n in range(1,17)]
    result = dict(cap=CAP,census=[census(n) for n in (8,10,12,14,16)],inverted=census(16,True),
                  rank=rank_witness(),partitions=partition,collision=equal_trace_control(partition[11]['same_trace_witness']),
                  raw=cases,recodings=recodes,larger_raw=larger,scaling=[scaling(runs,1) for runs in
                    ((2,2),(1,1,1,1),(1,1,1,2),(1,2,1,2),(1,1,2,2),(2,2,2,2),(1,)*8,
                     (3,1,2,2,3,5),(1,)*16,(6,6,6,6))])
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
