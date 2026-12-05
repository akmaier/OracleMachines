"""Measure hidden single-tile repairs, cyclic code distance and marked counts."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
from random import Random
from resource import RUSAGE_SELF, getrusage
import sys
from time import perf_counter

from .cnf_cubic_block_counts import count_products
from .cnf_cubic_cross_components import Work, _LimitReached, component_charts
from .cnf_cubic_cycle_intervals import interval_plan, interval_template
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_periodic_cycles import repetition
from .cnf_cubic_tile_edits import TileRepair, first_pair_edit, marked_trace, recover_tile_edits
from .cnf_cubic_tile_substitutions import recover_nesting
from .cnf_cubic_tile_words import switched_tile_plan, tile_word, tile_word_plan, trace_polynomial
from .measure_cnf_cubic_cross_components import chart_input, geometry
from .measure_cnf_cubic_cycle_cuts import FLAGS, comparison, numeric_trace
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_cross_walk
from .measure_cnf_cubic_pair_signs import pair_fixture
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_tile_substitutions import substitute
from .measure_cnf_cubic_tile_words import determinant, labeled_words, matrix, multiply


def minimum_distance(k, m):
    block = 1 << k
    if k == 1:
        return 2
    if k == 2:
        return min(4,2*((m+1)//2))
    return min(block, (block//4)*m)


def literal_code(k, m):
    code = set()
    for root in product((0,1), repeat=m):
        word = substitute(root,k)
        for offset in range(1 << k):
            rotated = word[offset:]+word[:offset]
            code.add(sum(v << i for i,v in enumerate(rotated)))
    return code


def distances():
    rows = []
    for k in range(1,11):
        block = 1 << k
        tile = substitute((0,),k)
        # Compare two shifted grids. Each overlap has one XOR of two parent bits.
        # The XORs form an even-parity cycle. One cheapest switch repairs odd parity.
        overlaps = []
        for s in range(1,block):
            a = sum(x != y for x,y in zip(tile,tile[s:]))
            b = sum(x != y for x,y in zip(tile[block-s:],tile))
            base = min(a,block-s-a)+min(b,s-b)
            fee = min(abs(block-s-2*a),abs(s-2*b))
            odd = (2*a > block-s) ^ (2*b > s)
            if base:
                overlaps.append((base,fee,odd))
            else:
                assert s == block//2 and not odd
        data = []
        for m in range(1,17):
            cost = min([block]+[m*base+(fee if odd and m%2 else 0) for base,fee,odd in overlaps])
            assert cost == minimum_distance(k,m)
            literal = None
            if (1 << k)*((1 << m)-1) <= 1200 and block*m <= 128:
                words = literal_code(k,m)
                literal = min((a ^ b).bit_count() for a,b in combinations(words,2))
                assert literal == cost
            data.append(dict(root=m,distance=cost,literal=literal))
        rows.append(dict(depth=k,comparisons=data))
    return rows


def sphere(n,k):
    m = n >> k
    if minimum_distance(k,m) >= 4:
        return {1:n*(1 << k)*((1 << m)-1)}
    if k == 1:
        if n == 2:
            return {2:2}
        h = n//2
        return {2:2*h*(1 << h)-4*h*h, 3:4*h, 4:2*h*h-4*h}
    return {(2,1):{2:8},(2,2):{1:64,2:16},(3,1):{1:32,2:16}}[k,m]


def neighborhoods(n):
    codes = [literal_code(k,n >> k) for k in range(1,(n & -n).bit_length())]
    literal = [Counter(w ^ (1 << i) for w in code for i in range(n)) for code in codes]
    histograms = [Counter() for _ in codes]
    witness = None
    for v in range(1 << n):
        letters = tuple((v >> i) & 1 for i in range(n))
        repairs = recover_tile_edits(letters,Work(None))
        if witness is None and len(repairs)==4:
            witness = dict(word=letters,positions=[r.position for r in repairs])
        for k, hist in enumerate(histograms,1):
            matches = [r for r in repairs if len(r.nesting.offsets)>=k]
            assert len(matches) == literal[k-1][v]
            assert all((v ^ (1 << r.position)) in codes[k-1] for r in matches)
            if matches:
                hist[len(matches)] += 1
    for k,hist in enumerate(histograms,1):
        assert hist == Counter(sphere(n,k))
    return dict(tiles=n,depth_histograms=histograms,four_repairs=witness)


def numeric_mark(repair, tile, point):
    root, offsets = repair.nesting.root, repair.nesting.offsets
    k = len(offsets)
    start = sum(v << i for i,v in enumerate(offsets))
    block, local = divmod((repair.position-start) % (len(root) << k),1 << k)
    seeds = [matrix(tile,point),matrix(tuple(v^1 for v in tile),point)]
    letter = root[block] ^ (local.bit_count() & 1)
    marked = seeds[1-letter]
    joins = 0
    for level in range(k):
        side = (local >> level) & 1
        sibling = seeds[1-letter]
        marked = multiply(sibling,marked) if side else multiply(marked,sibling)
        joins += 1
        letter ^= side
        if level+1 < k or len(root)>1:
            seeds = [multiply(*seeds),multiply(seeds[1],seeds[0])]
            joins += 2
    for i in range(1,len(root)):
        marked = multiply(marked,seeds[root[(block+i)%len(root)]])
        joins += 1
    assert joins == 3*k+len(root)-1-2*(len(root)==1)
    return marked[0]+marked[3], joins


def observed(root,k,edit):
    clean = substitute(root,k)
    cut = (len(clean)//3+1) % len(clean)
    corrupted = clean[:edit]+(1-clean[edit],)+clean[edit+1:]
    return corrupted[cut:]+corrupted[:cut]


def scaling(root,k,edit):
    word = observed(root,k,edit)
    n = len(word)
    old = Work(None)
    flat,flat_peak = trace_polynomial(word,old)
    deep = Work(None)
    repairs = recover_tile_edits(word,deep)
    deep.charge(1+len(repairs))
    repair = max(repairs,key=lambda r: len(r.nesting.offsets))
    search = deep.steps
    marked,peak = marked_trace(repair,deep)
    shallow = Work(None)
    first = first_pair_edit(word,shallow)
    assert marked == marked_trace(first,shallow)[0] == flat
    i = repair.position
    clean = word[:i]+(1-word[i],)+word[i+1:]
    depths = []
    for limit in range(1,len(repair.nesting.offsets)+1):
        trial = Work(None)
        certificate = recover_nesting(clean,trial,max_depth=limit)
        setup = trial.steps
        assert marked_trace(TileRepair(i,certificate),trial)[0] == flat
        depths.append(trial.steps-setup)
    for point in ((2,3,2),(-1,2,-1),(0,1,7),(1,3,1)):
        for sign in (0,1):
            tile = (2,sign,3,1-sign)
            sites = tuple(v^c for c in word for v in tile)
            p = numeric_trace(tile,*point)
            q = numeric_trace(tile+tuple(v^1 for v in tile),*point)
            x,y,z = point
            d = x*x*y*y*(z-1)**4
            val = sum(c*p**(n-2*(i+j))*d**i*q**j for (i,j),c in marked.items())
            exact, joins = numeric_mark(repair,tile,point)
            assert val == exact == numeric_trace(sites,*point)
    return dict(root=root,depth=k,edit=edit,tiles=n,all_repairs=len(repairs),recovered=len(repair.nesting.offsets),
                search=search,flat=old.steps,one_level=shallow.steps,deep=deep.steps,
                flat_slots=flat_peak,deep_slots=peak,terms=len(marked),numeric_joins=joins,flat_joins=n-1,
                compilation_by_depth_with_certificate=depths)


def pricing(masks, signs, n, phase, cap, edited):
    return pair_sign_plan(len(masks),n,(signs << 1) | (phase << (len(masks)+1)),masks,
                          **FLAGS,cycle_cuts=True,run_powers=True,tile_words=True,
                          nested_tiles=True,edited_tiles=edited,compile_limit=cap)


def cycle_orbit(phase,h):
    images = []
    for offset in range(h):
        for direction in (1,-1):
            flip = int(direction == -1)
            p = 0
            for i in range(h):
                p |= ((phase >> i) & 1) << ((direction*i+offset)%h)
                p |= ((phase >> (h+i)) & 1) << (h+(direction*i+offset+flip)%h)
            images.append(p)
    return images


def tile_then_interval(word, phase, bg, chart, base, cap, edited):
    """Spend one allowance on the tile construction, then any interval fallback."""
    work = Work(cap,steps=base)
    try:
        plan = switched_tile_plan(word,phase,chart[0],bg,0,work,nested_tiles=True,edited_tiles=edited)
        if plan is not None and plan.states <= cap:
            return plan
        span = interval_template(word,work)
        if span is not None:
            split = 5 <= span.width <= 8
            if len(word)%8 or span.changes%2 == 0:
                plan = interval_plan(word,span,bg,0,work,split=split,square=True,choose_cut=True)
                if plan is not None and plan.states <= cap:
                    return plan
            plan = interval_plan(word,span,bg,0,work,split=split)
            if plan is not None and plan.states <= cap:
                return plan
    except _LimitReached:
        pass
    return None


def budget_panel(invert):
    n = 24
    planted = geometry(n//2,'long cycle')
    edges = set(combinations(range(n),2))-planted if invert else planted
    masks,signs,rows = chart_input(n//2,edges)
    caps = (4096,12000,14056,14057,14072,14151,15000)
    public = {cap:Counter() for cap in caps}
    shared = {cap:Counter() for cap in caps}
    fallback = {cap:Counter() for cap in caps}
    cases = []
    phases = labeled_words(n)
    total = len(phases)
    width = 3*len(masks)*(n-2)-len(masks)-n-1
    while phases:
        phase = min(phases)
        orbit = set(cycle_orbit(phase,n//2))
        assert orbit <= phases
        phases -= orbit
        labels = len(orbit)
        expected = physical_cross_walk(n//2,n//2,planted,phase,invert=invert)[0]
        bg,chart = component_charts(rows,phase)[int(invert)]
        word = chart[2][0][0][1]
        probe = Work(None)
        repetition(word,probe)
        base = probe.steps+1
        direct = [switched_tile_plan(word,phase,chart[0],bg,0,Work(None,steps=base),
                                     nested_tiles=True,edited_tiles=x) for x in (False,True)]
        for p in direct:
            if p is not None:
                assert ((1 << width)-p.bias())//2 == expected
        for cap in caps:
            before,after = (pricing(masks,signs,n,phase,cap,x) for x in (False,True))
            for p in (before,after):
                if p.states <= cap:
                    assert ((1 << width)-p.bias())//2 == expected
            public[cap].update(comparison(before.states<=cap,after.states<=cap,labels))
            old,new = (p is not None and p.states<=cap for p in direct)
            shared[cap].update(comparison(old,new,labels))
            alternatives = [tile_then_interval(word,phase,bg,chart,base,cap,x) for x in (False,True)]
            for p in alternatives:
                if p is not None:
                    assert ((1 << width)-p.bias())//2 == expected
            fallback[cap].update(comparison(alternatives[0] is not None,alternatives[1] is not None,labels))
            if cap==15000 and (before.states!=after.states or before.route!=after.route):
                cases.append(dict(phase=phase,labels=labels,previous=before.states,current=after.states,
                                  before_route=before.route,after_route=after.route))
    return dict(tiles=6,sites=n,inverted=invert,framed_labels=total,portfolio=public,metered_tile=shared,
                tile_then_interval=fallback,cases=cases)


def physical_panel(root,k,edit):
    letters = observed(root,k,edit)
    n = 4*len(letters)
    ph = phase_mask(tuple(v ^ c for c in letters for v in (0,0,1,1)))
    edges = geometry(n//2,'long cycle')
    masks,signs,rows = chart_input(n//2,edges)
    bg,chart = component_charts(rows,ph)[0]
    word = chart[2][0][0][1]
    old,new = (tile_word_plan(word,bg,0,Work(None),nested_tiles=True,edited_tiles=x) for x in (False,True))
    assert dict(old.profiles_and_weights()) == dict(new.profiles_and_weights())
    if n <= 64:
        width = 3*len(masks)*(n-2)-len(masks)-n-1
        expected = physical_cross_walk(n//2,n//2,edges,ph)[0]
        assert ((1 << width)-new.bias())//2 == expected
    return dict(tiles=len(letters),root=root,depth=k,edit=edit,selected_depth=new.edit_depth,
                old=old.states,new=new.states,search=new.search,setup=new.setup,evaluation=new.evaluation,
                formal=new.formal_steps,coefficients=new.trace_terms,formal_slots=new.formal_slots,
                physical_slots=new.expansion.live_slots,representatives=len(new.representatives),profiles=new.profiles)


def ambiguous_counts():
    word = (0,0,0,1)
    edges = geometry(8,'long cycle')
    candidates = [(None,word)]
    for r in recover_tile_edits(word,Work(None)):
        i = r.position
        candidates.append((i,word[:i]+(1-word[i],)+word[i+1:]))
    rows = []
    for position,letters in candidates:
        ph = phase_mask(tuple(v ^ c for c in letters for v in (0,0,1,1)))
        flat,_ = trace_polynomial(letters,Work(None))
        value = sum(c*3**(len(letters)-2*(i+j))*2**j for (i,j),c in flat.items())
        assert value == (7 if position is None else 2)  # p=3, d=1, q=2
        count = physical_cross_walk(8,8,edges,ph)[0]
        rows.append(dict(repaired_position=position,letters=letters,phase=ph,
                         terms=[[i,j,c] for (i,j),c in sorted(flat.items())],sha256=digest(count)))
    assert all(r['sha256']!=rows[0]['sha256'] for r in rows[1:])
    return rows


def marked_prefixes():
    """Use the same marked first block and the same four clean suffix queries at each size."""
    data = []
    point = (2,3,2)
    tile = (2,0,3,1)
    for k in (1,2,3,4):
        block = substitute((0,),k)
        def block_matrix(word):
            return matrix(tuple(v ^ c for c in word for v in tile),point)
        mark = block_matrix((1-block[0],)+block[1:])
        seeds = (block_matrix(block),block_matrix(tuple(1-v for v in block)))
        suffixes = [multiply(a,b) for a,b in product(seeds,repeat=2)]
        assert mark[0]*mark[3]-mark[1]*mark[2] != 0
        assert determinant(suffixes) != 0
        prefixes = [mark]
        for m in range(1,13):
            prefixes = [multiply(node,seed) for node in prefixes for seed in seeds]
            if m not in (2,4,8,12):
                continue
            vectors = set()
            values = set()
            for a,b,c,d in prefixes:
                answers = tuple(a*e+b*g+c*f+d*h for e,f,g,h in suffixes)
                vectors.add(answers)
                values.update(answers)
            assert len(vectors) == 1 << m
            data.append(dict(depth=k,free_letters=m,tiles=(m+3) << k,distinct_vectors=len(vectors),
                             closed_at_point=len(values),suffixes=len(suffixes)))
    return data


def fiber_certificate():
    """Three microseed lifts of one macroseed point, over the field of order 97."""
    field = 97
    clean = substitute((0,),2)
    flipped = (1,)+clean[1:]
    partner = tuple(1-v for v in clean)
    basis = ((),(0,),(1,),(0,1))
    micro_words = [flipped+suffix for suffix in ((),clean,partner,clean+partner)]
    def trace_at(word, square, d, q):
        poly = trace_polynomial(word,Work(None))[0]
        assert len(word)%2 == 0
        return sum(c*square**(len(word)//2-i-j)*d**i*q**j for (i,j),c in poly.items()) % field
    lifts = [(78,1,7),(86,1,-7),(22,22,9)]
    rows = []
    for square,d,q in lifts:
        p = (square*(q-2*d)+2*d*d) % field
        mix = (q*q*(p-2*d*d)+2*d**4) % field
        assert (p,d**4 % field,mix) == (4,1,3)
        rows.append([trace_at(w,square,d,q) for w in micro_words])
    kernel = [(-1)**j*determinant([r[:j]+r[j+1:] for r in rows]) % field for j in range(4)]
    assert kernel == [5,31,31,65]
    assert all(sum(a*b for a,b in zip(row,kernel)) % field == 0 for row in rows)
    def macro(word):
        poly = trace_polynomial(word,Work(None))[0]
        return sum(c*4**(len(word)-2*(i+j))*3**j for (i,j),c in poly.items()) % field
    trace = sum(a*macro(w) for a,w in zip(kernel,basis)) % field
    square_trace = sum(a*b*macro(u+v) for a,u in zip(kernel,basis) for b,v in zip(kernel,basis))
    det = ((trace*trace-square_trace)*pow(2,-1,field)) % field
    assert (trace,det) == (65,43)
    return dict(field=field,macro=[4,1,3],micro_square_det_mixed=lifts,rows=rows,kernel=kernel,
                trace=trace,determinant=det)


def failed_probe():
    pure = substitute((0,),3)
    observed = tuple(v ^ (i in (0,2)) for i,v in enumerate(pure))
    assert not recover_tile_edits(observed,Work(None))
    phase = phase_mask(tuple(v ^ c for c in observed for v in (0,0,1,1)))
    masks,_,rows = chart_input(16,geometry(16,'long cycle'))
    bg,chart = component_charts(rows,phase)[0]
    word = chart[2][0][0][1]
    old,new = (tile_word_plan(word,bg,0,Work(None),nested_tiles=True,edited_tiles=x) for x in (False,True))
    assert not new.edit_depth and new.states>old.states
    expected = physical_cross_walk(16,16,geometry(16,'long cycle'),phase)[0]
    width = 3*len(masks)*30-len(masks)-33
    assert old.bias() == new.bias() == (1 << width)-2*expected
    site_change = tuple(v ^ (i==0) for i,v in enumerate(word))
    assert tile_word(site_change,Work(None)) is None
    return dict(observed=observed,edits=[0,2],old=old.states,new=new.states,
                failed_search=new.search-old.search,physical_sha256=digest(expected))


def raw_case(phase,seed,transpose,invert):
    n = 24
    edges = geometry(n//2,'long cycle')
    names = Random(seed+13).sample(range(n),n)
    renamed = {tuple(sorted((names[i],names[j]))) for i,j in edges}
    mapped = sum(((phase >> i) & 1) << v for i,v in enumerate(names))
    start = perf_counter()
    f = pair_fixture(n,renamed,invert,mapped,0,seed,transpose=transpose)
    encoded = perf_counter()
    cap = 14072
    old = count_products(f.width,f.blocks,max_states=cap,edited_tiles=False)
    previous = perf_counter()
    new = count_products(f.width,f.blocks,max_states=cap)
    finished = perf_counter()
    expected = physical_cross_walk(n//2,n//2,edges,phase,invert=invert)[0]
    for v in (old,new):
        assert v.count == (expected if v.states_needed<=cap else None)
    assert old.count is None and new.count == expected and new.route=='marked_tile_weights'
    return dict(phase=phase,seed=seed,transpose=transpose,invert=invert,blocks=len(f.blocks),width=f.width,
                cap=cap,before=old.states_needed,after=new.states_visited,route=new.route,sha256=digest(expected),
                seconds=dict(encode=encoded-start,previous=previous-encoded,current=finished-previous,
                             independent=perf_counter()-finished))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    path = parser.parse_args().output
    result = dict(distance=distances(),neighbors=[neighborhoods(n) for n in range(2,17,2)],ambiguity=ambiguous_counts(),
                  failed_probe=failed_probe(),marked_prefixes=marked_prefixes(),fiber_certificate=fiber_certificate(),
                  scaling=[scaling(root,k,i) for root,depths in (((0,),range(2,10)),((0,0,1),range(1,7)))
                           for k in depths for i in (0,(len(root)<<k)//3)],
                  physical=[physical_panel(root,k,i) for root,k in (((0,),3),((0,),4),((0,),5),((0,0,1),1),
                                                                   ((0,0,1),2),((0,0,1),3)) for i in (0,1)],
                  budgets=[budget_panel(invert) for invert in (False,True)],
                  raw=[raw_case(p,seed,t,b) for p,seed,t,b in ((13846170,37,False,False),
                        (13846170,43,True,True),(11715990,53,True,False),(11715990,59,False,True))])
    result['peak_process_bytes'] = getrusage(RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
