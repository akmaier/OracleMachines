"""Cyclic substitution language, symbolic support, physical ablations and raw budgets."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from math import comb, prod
from pathlib import Path

from .cnf_cubic_block_counts import count_products
from .cnf_cubic_block_runs import block_run_plan
from .cnf_cubic_cross_components import Work, _LimitReached, component_charts, cross_component_plan
from .cnf_cubic_cycle_intervals import interval_plan
from .cnf_cubic_nested_expansion import PhysicalExpansion
from .cnf_cubic_pair_signs import pair_sign_plan
from .cnf_cubic_tile_substitutions import lift_nesting, recover_nesting
from .cnf_cubic_tile_words import expand_trace, tile_word, tile_word_plan, trace_polynomial
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_cycle_cuts import FLAGS, comparison, numeric_trace, subset_coefficients
from .measure_cnf_cubic_cycle_intervals import recognized
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import pair_fixture
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_shore_orbits import raw
from .measure_cnf_cubic_tile_words import determinant


def substitute(word, depth):
    for _ in range(depth):
        word = tuple(letter ^ i for letter in word for i in (0,1))
    return word


def language(n):
    by_depth = Counter()
    literal = {}
    for depth in range(1,n.bit_length()):
        scale = 1 << depth
        if n % scale:
            break
        words = set()
        for root in product((0,1),repeat=n//scale):
            grown = substitute(root,depth)
            words.update(grown[offset:]+grown[:offset] for offset in range(scale))
        assert len(words) == scale*(2**(n//scale)-1)
        literal[depth] = words
    for w in product((0,1),repeat=n):
        nest = recover_nesting(w,Work(None))
        depth = len(nest.offsets)
        by_depth[depth] += 1
        assert all((w in words) == (depth >= k) for k,words in literal.items())
        checked = nest.root
        for offset in reversed(nest.offsets):
            checked = substitute(checked,1)
            if offset:
                checked = checked[-1:]+checked[:-1]
        assert checked == w
    return dict(tiles=n,exact_depth=by_depth,at_least={k:len(words) for k,words in literal.items()})


def _mixed_power(power, work):
    """Terms of (p²q - 2p²d + 2d²)^power, with the forced p exponent omitted."""
    kernel = []
    choose = 1
    for paired in range(power+1):
        work.charge(4)
        weight = choose << (power-paired)
        for det in range(paired+1):
            work.charge(6)
            kernel.append((2*(power-paired)+det, paired-det, weight))
            weight = -2*weight*(paired-det)//(det+1)
        choose = choose*(power-paired)//(paired+1)
    return kernel


def direct_lift(terms, length, work):
    """Lift one closed parent polynomial from (q,d²,p²q-2p²d+2d²) to (p,d,q)."""
    out = Counter()
    groups = defaultdict(list)
    work.charge(2*len(terms))
    for (i,j), value in terms.items():
        if j == 0:
            work.charge(4)
            out[2*i,length-2*i] += value
        else:
            groups[j].append((2*i,length-2*i-2*j,value))
    peak_kernel = 0
    for j, entries in groups.items():
        kernel = _mixed_power(j,work)
        peak_kernel = max(peak_kernel,len(kernel))
        for i, power, value in entries:
            work.charge(1+4*len(kernel))
            for di,dj,weight in kernel:
                out[i+di,power+dj] += value*weight
        del kernel
    # Includes the input, grouped entries, temporary kernel and the zero-pruned result.
    peak = 2*len(terms)+peak_kernel+2*len(out)
    work.charge(len(out))
    return {key:v for key,v in out.items() if v}, peak


def seed_growth():
    rows = []
    tile = (2,0,3,1)
    for depth in range(10):
        letters = substitute((0,),depth)
        n = len(letters)
        work = Work(None)
        nest = recover_nesting(letters,work)
        search = work.steps
        terms,peak = trace_polynomial(nest.root,work)
        single = Work(None,steps=work.steps)
        direct_terms = terms
        length = len(nest.root)
        for _ in nest.offsets:
            direct_terms,_ = direct_lift(direct_terms,length,single)
            length *= 2
        terms,peak = lift_nesting(nest,terms,peak,work)
        assert terms == direct_terms
        assert len(nest.offsets) == depth
        assert all(value*(-1)**i > 0 for (i,j),value in terms.items())
        power = (2**(depth-2)+2*(-1)**depth)//3 if depth >= 3 else 0
        floor = comb(power+2,2)
        assert floor <= len(terms) <= comb(n//2+2,2)
        direct = None
        if n <= 256:
            flat = Work(None)
            assert trace_polynomial(letters,flat)[0] == terms
            direct = flat.steps
        sites = tuple(v ^ b for b in letters for v in tile)
        for x,y,z in ((2,3,2),(-1,2,-1),(1,3,1),(0,1,7)):
            p,d,q = numeric_trace(tile,x,y,z), x*x*y*y*(z-1)**4, numeric_trace(tile+tuple(v^1 for v in tile),x,y,z)
            val = sum(c*p**(n-2*i-2*j)*d**i*q**j for (i,j),c in terms.items())
            for _ in range(depth):
                p,d,q = q,d*d,p*p*q-2*p*p*d+2*d*d
            assert val == p == numeric_trace(sites,x,y,z)
            if (x,y,z) == (2,3,2):
                rank_det = -((q-2*d)*(q-p*p+2*d))**2
                assert rank_det
        rows.append(dict(depth=depth,tiles=n,root=nest.root,search=search,nested_steps=work.steps,
                         flat_steps=direct,unbatched_steps=single.steps,peak_slots=peak,terms=len(terms),support_floor=floor,
                         specialized_gram_determinant_bits=rank_det.bit_length()))
    return rows


def repair_control(depth, root_length):
    size = 1 << depth
    words = set()
    for root in product((0,1),repeat=root_length):
        w = substitute(root,depth)
        for cut in range(size):
            words.add(sum(v << i for i,v in enumerate(w[cut:]+w[:cut])))
    distance = min((a ^ b).bit_count() for a,b in combinations(words,2))
    neighbors = Counter(w ^ (1 << i) for w in words for i in range(size*root_length))
    assert not (set(neighbors) & words)
    return dict(depth=depth,root_length=root_length,min_distance=distance,
                ambiguous_edits=sum(v>1 for v in neighbors.values()), max_parents=max(neighbors.values()))


def transport_checks():
    point = (2,3,2)
    jacobians, checks = [], []
    for bit in (0,1):
        tile = (2,bit,3,1-bit)
        mixed = tile+tuple(v ^ 1 for v in tile)
        polys = [subset_coefficients(tile), {(2,2,k):(-1)**k*comb(4,k) for k in range(5)},
                 subset_coefficients(mixed)]
        jacobian = []
        for poly in polys:
            row = []
            for j in range(3):
                derivative = sum(value*degrees[j]*prod(x**(power-int(i==j))
                    for i,(x,power) in enumerate(zip(point,degrees)))
                    for degrees,value in poly.items() if degrees[j])
                row.append(derivative)
            jacobian.append(row)
        det = determinant(jacobian)
        assert det != 0
        jacobians.append(dict(sign=1-2*bit,point=point,rows=jacobian,determinant=det))
        for n in (4,8,12):
            traces = {}
            for root in product((0,1),repeat=n):
                values = []
                for depth in (0,1,2):
                    letters = substitute(root,depth)
                    sites = tuple(v ^ b for b in letters for v in tile)
                    values.append(numeric_trace(sites,*point))
                assert traces.setdefault(values[0],values) == values
            for depth in (1,2):
                assert len({v[depth] for v in traces.values()}) == len(traces)
            checks.append(dict(sign=1-2*bit,root_tiles=n,depths=[0,1,2],classes=len(traces)))
    return dict(jacobians=jacobians,closed_classes=checks)


def strict(word, span, bg, search, phase, clique, cap, nested):
    """Same full-width selector and same remaining allowance across both counters."""
    work = Work(cap,steps=search)
    try:
        work.charge(1)
        if span.width == len(word)//2:
            plan = block_run_plan(word,bg,0,work,point_phase=phase,clique=clique,nested_tiles=nested)
            if plan is not None:
                return plan if plan.states <= cap else None
        work.charge(2)
        split = 5 <= span.width <= 8
        plan = None
        if len(word)%8 or span.changes%2 == 0:
            plan = interval_plan(word,span,bg,0,work,split=split,square=True,choose_cut=True)
        if plan is None:
            plan = interval_plan(word,span,bg,0,work,split=split)
    except _LimitReached:
        return None
    return plan if plan.states <= cap else None


def census(n,inverted=False):
    edges = geometry(n//2,'long cycle')
    if inverted:
        edges = set(combinations(range(n),2))-edges
    masks,signs,rows = chart_input(n//2,edges)
    spectrum = physical_spectrum(n//2,edges)
    shift = (1 << n)-1 if (comb(n,2)-n+1)%2 else 0
    width = 3*len(masks)*(n-2)-len(masks)-n-1
    caps = (3300,4096)
    totals = {cap:Counter() for cap in caps}
    shared = {cap:Counter() for cap in caps}
    cases = []
    checked = 0
    for orbit in cycle_phases(n//2):
        phase,labels = orbit[0],len(orbit)
        checked += labels
        z = spectrum[phase ^ shift]
        assert all(spectrum[v ^ shift] == z for v in orbit)
        expected = (1 << width)-2*physical_answer(n,z)
        args = len(masks),n,(signs << 1) | (phase << (len(masks)+1)),masks
        bg,chart = component_charts(rows,phase)[int(inverted)]
        word = chart[2][0][0][1]
        span,search = recognized(word)
        for cap in caps:
            flags = dict(**FLAGS,cycle_cuts=True,run_powers=True,tile_words=True,compile_limit=cap)
            old,new = (pair_sign_plan(*args,**flags,nested_tiles=v) for v in (False,True))
            for p in (old,new):
                if p.states <= cap:
                    assert p.bias() == expected
            totals[cap].update(comparison(old.states <= cap,new.states <= cap,labels))
            if cap == 4096 and new.route == 'substitution_seed_weights' and new.states <= cap:
                cases.append(dict(phase=phase,labels=labels,previous=old.states,states=new.states,
                                  search=new.search,setup=new.setup,evaluation=new.evaluation,products=new.products))
            if span is not None:
                before,after = (strict(word,span,bg,search,phase,chart[0],cap,v) for v in (False,True))
                for p in (before,after):
                    if p is not None:
                        assert p.bias() == expected
                shared[cap].update(comparison(before is not None,after is not None,labels))
    assert checked == 2**n
    return dict(sites=n,inverted=inverted,checked=checked,portfolio=totals,shared_interval=shared,cases=cases)


def profile_case(root,depth,edit=False):
    letters = substitute(root,depth)
    if edit:
        letters = (1-letters[0],)+letters[1:]
    n = len(letters)
    phase = phase_mask(tuple(v ^ c for c in letters for v in (0,0,1,1)))
    edges = geometry(2*n,'long cycle')
    rows = chart_input(2*n,edges)[2]
    bg,chart = component_charts(rows,phase)[0]
    word = chart[2][0][0][1]
    frame = tile_word(word,Work(None))
    previous,current = (tile_word_plan(word,bg,0,Work(None),nested_tiles=v) for v in (False,True))
    sequential = cross_component_plan(rows,phase,0,charts=((bg,chart),))
    assert dict(previous.profiles_and_weights()) == dict(current.profiles_and_weights()) == sequential.terms
    if 4*n <= 24:
        width = 3*comb(4*n,2)*(4*n-2)-comb(4*n,2)-4*n-1
        assert ((1 << width)-current.bias())//2 == physical_cross_walk(2*n,2*n,edges,phase)[0]
    base = Work(None)
    flat,_ = trace_polynomial(frame.letters,base)
    formal_base = base.steps
    table,_,stats = expand_trace(flat,n,frame.sign,base)
    maximum = recover_nesting(frame.letters,Work(None))
    assert len(maximum.offsets) == (0 if edit else depth)
    ablations = []
    for limit in range(len(maximum.offsets)+1):
        work = Work(None)
        nesting = recover_nesting(frame.letters,work,limit if limit < len(maximum.offsets) else None)
        search = work.steps
        top,peak = trace_polynomial(nesting.root,work)
        initial = work.steps
        complete,peak = lift_nesting(nesting,top,peak,work)
        assert complete == flat
        # Stop dense physical alternatives after twice the cost of the old expansion on larger words.
        allowance = 2*base.steps if n > 16 else None
        physical_work = Work(allowance,steps=initial)
        try:
            compiler = PhysicalExpansion(n,frame.sign,physical_work)
            assert compiler.evaluate(top,len(nesting.root),len(nesting.offsets)) == table
            direct = physical_work.steps
        except _LimitReached:
            direct = None
        ablations.append(dict(depth=len(nesting.offsets),root=len(nesting.root),search=search,
                              formal_steps=work.steps,formal_slots=peak,direct_physical=direct,
                              allowance=allowance,probes=compiler.probes))
    return dict(sites=4*n,root=root,depth=depth,edit=edit,phase=phase,recovered=len(maximum.offsets),
                terms=len(flat),flat_formal=formal_base,flat_expand=base.steps-formal_base,
                expansion_slots=stats.live_slots,previous=previous.states,current=current.states,
                sequential=sequential.states,ablations=ablations)


def dispatch_control(root,depth,cap):
    letters = substitute(root,depth)
    n = 4*len(letters)
    phase = phase_mask(tuple(v ^ c for c in letters for v in (0,0,1,1)))
    masks,signs,rows = chart_input(n//2,geometry(n//2,'long cycle'))
    args = len(masks),n,(signs << 1) | (phase << (len(masks)+1)),masks
    expected = cross_component_plan(rows,phase,0).bias()
    before,after = (pair_sign_plan(*args,**FLAGS,cycle_cuts=True,run_powers=True,tile_words=True,
                                   nested_tiles=v,compile_limit=cap) for v in (False,True))
    for p in (before,after):
        if p.states <= cap:
            assert p.bias() == expected
    return dict(sites=n,cap=cap,before=before.states,after=after.states,route=after.route)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    path = parser.parse_args().output
    flags = dict(cycle_windows=True,cycle_intervals=True,split_intervals=True,half_squares=True,
                 cycle_cuts=True,run_powers=True,tile_words=True,nested_tiles=True)
    cases = [raw(8,p,traced=p == 11565,**flags) for p in (11565,11625,11565^1,13158)]
    recodings = [raw(8,11565,seed=seed,rename=names,transpose=t,invert=b,**flags)
                 for seed,names in ((37,None),(43,919)) for b,t in product((False,True),repeat=2)]
    for bg in (False,True):
        assert len({(v['current'],v['sha256']) for v in recodings if v['inverted']==bg}) == 1
    larger = profile_case((0,0,1),1)
    edges = geometry(12,'long cycle')
    f = pair_fixture(24,edges,False,larger['phase'],0,733,transpose=True)
    expected = physical_cross_walk(12,12,edges,larger['phase'])[0]
    old,new = (count_products(f.width,f.blocks,max_states=13060,nested_tiles=v) for v in (False,True))
    assert old.count == new.count == expected
    panels = [profile_case((0,),d) for d in (1,2,3,4,5)]
    panels += [larger,profile_case((0,0,1),2),profile_case((0,0,1),3),profile_case((0,0,0,1,1),1),
               profile_case((0,),3,True),profile_case((0,0,1),2,True)]
    result = dict(language=[language(n) for n in range(1,17)],growth=seed_growth(),profiles=panels,
                  transport=transport_checks(),
                  dispatch=[dispatch_control((0,),3,36238),dispatch_control((0,0,1),1,13060)],
                  one_tile_controls=[repair_control(k,m) for k in (1,2,3,4) for m in (1,2,3,4)],
                  census=[census(n) for n in (8,10,12,14,16)],inverted=census(16,True),raw=cases,
                  recodings=recodings,larger_raw=dict(sites=24,cap=13060,previous=old.states_needed,
                                                      current=new.states_visited,route=new.route,sha256=digest(expected)))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
