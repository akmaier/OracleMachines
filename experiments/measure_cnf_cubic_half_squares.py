"""Measure recognition and signed half-trace squares on closed cubic cycle charts."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
from itertools import combinations, product
import json
from math import comb
from pathlib import Path

from .cnf_cubic_cross_components import Work, _LimitReached, _segment_trace, component_charts, cross_component_plan
from .cnf_cubic_cycle_intervals import interval_plan
from .cnf_cubic_half_squares import half_relation, sector_square
from .cnf_cubic_pair_signs import pair_sign_plan
from .measure_cnf_cubic_cross_components import chart_input, cycle_phases, geometry
from .measure_cnf_cubic_cycle_intervals import recognized
from .measure_cnf_cubic_marked_cycles import phase_mask
from .measure_cnf_cubic_matched_pairs import physical_answer, physical_cross_walk, physical_spectrum
from .measure_cnf_cubic_pair_signs import CAP
from .measure_cnf_cubic_point_classes import digest
from .measure_cnf_cubic_shore_orbits import raw
from .measure_cnf_cubic_split_intervals import resources


def details(plan):
    return dict(**resources(plan), relation=asdict(plan.half_relation),
                relation_steps=plan.relation_steps, square_products=plan.square_products)


def single_pass(word, span, background, search, *, reuse, choose_cut=False):
    """Run one interval policy with a common meter for recognition, fallback and evaluation."""
    work = Work(CAP, steps=search)
    split = 5 <= span.width <= 8
    plan = None
    try:
        if reuse:
            work.charge(2)
            if len(word) % 8 or span.changes % 2 == 0:
                plan = interval_plan(word, span, background, 0, work, split=split, square=True, choose_cut=choose_cut)
        if plan is None:
            plan = interval_plan(word, span, background, 0, work, split=split)
    except _LimitReached:
        return None
    return plan if plan.states <= CAP else None


def census(h, inverted=False):
    n = 2*h
    edges = geometry(h, "long cycle")
    if inverted:
        edges = set(combinations(range(n), 2))-edges
    masks, signs, rows = chart_input(h, edges)
    foreground = physical_spectrum(h, edges)
    shift = (1 << n)-1 if (comb(n, 2)-n+1) % 2 else 0
    physical_width = 3*len(masks)*(n-2)-len(masks)-n-1
    flags = dict(point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
                 two_mark_cycles=True, shore_orbits=True, cycle_windows=True, cycle_intervals=True,
                 split_intervals=True, compile_limit=CAP)
    totals, groups, cuts, checksum = Counter(), {}, [], sha256()
    for orbit in cycle_phases(h):
        phase, labels = orbit[0], len(orbit)
        z = foreground[phase ^ shift]
        assert all(foreground[p ^ shift] == z for p in orbit)
        answer = physical_answer(n, z)
        expected = (1 << physical_width)-2*answer
        args = len(masks), n, (signs << 1) | (phase << (len(masks)+1)), masks
        old, new = (pair_sign_plan(*args, **flags, half_squares=b) for b in (False, True))
        for plan in (old, new):
            if plan.states <= CAP:
                assert plan.bias() == expected
        assert old.states > CAP or new.states <= CAP
        totals.update(dict(verified=labels, orbits=1, before=labels*(old.states <= CAP),
                           after=labels*(new.states <= CAP), increased=labels*(old.states < new.states <= CAP)))
        bg, chart = component_charts(rows, phase)[int(inverted)]
        word = chart[2][0][0][1]
        span, search = recognized(word)
        prices = None
        if span is not None:
            split = 5 <= span.width <= 8
            accepted = new.states <= CAP
            group = groups.setdefault(span.width, dict(counts=Counter(), minimum=None))
            counts = group["counts"]
            counts.update(dict(labels=labels, before=labels*(old.states <= CAP), after=labels*accepted))
            baseline, routed = (single_pass(word, span, bg, search, reuse=reuse) for reuse in (False, True))
            for plan in (baseline, routed):
                if plan is not None:
                    assert plan.bias() == expected
            counts.update(dict(single_pass_before=labels*(baseline is not None),
                               single_pass_after=labels*(routed is not None),
                               single_pass_gained=labels*(baseline is None and routed is not None),
                               single_pass_lost=labels*(baseline is not None and routed is None)))
            if baseline is not None and routed is None:
                group.setdefault("single_pass_losses", []).append(
                    dict(phase=phase, labels=labels, changes=span.changes, baseline=baseline.states))
            probe = Work(None, steps=search)
            square = interval_plan(word, span, bg, 0, probe, split=split, square=True)
            if square is None:
                if h % 4 or span.changes % 2 == 0:
                    overhead = probe.steps-search
                    counts["rejected_recognition_steps"] += labels*overhead
                    counts["old_fit_exceeding_cap_with_probe"] += labels*(old.states <= CAP < old.states+overhead)
                else:
                    counts["excluded_by_parity"] += labels
            else:
                forward = interval_plan(word, span, bg, 0, Work(None, steps=search), split=split)
                shallow = interval_plan(word, span, bg, 0, Work(None, steps=search),
                                        split=split, square=True, recursive=False)
                sequential = cross_component_plan(rows, phase, 0, charts=((bg, chart),))
                for plan in (forward, square, shallow):
                    assert dict(plan.profiles_and_weights()) == sequential.terms
                    assert plan.bias() == expected
                prices = [forward.states, square.states, shallow.states, sequential.states]
                counts.update(dict(related=labels, square_fit=labels*(square.states <= CAP),
                                   shallow_fit=labels*(shallow.states <= CAP),
                                   new=labels*(old.states > CAP >= new.states)))
                if group["minimum"] is None or group["minimum"]["prices"][1] > square.states:
                    group["minimum"] = dict(phase=phase, prices=prices, resources=details(square))
                if h == 8 and span.changes == h:
                    alternatives = []
                    for cut in range(h):
                        plan = interval_plan(word, replace(span, cut=cut), bg, 0, Work(None, steps=search),
                                             split=split, square=True)
                        assert dict(plan.profiles_and_weights()) == sequential.terms and plan.bias() == expected
                        alternatives.append(plan.states)
                    cuts.append(dict(phase=phase, labels=labels, current=square.states, prices=alternatives))
        checksum.update((json.dumps([phase, labels, old.states, new.states, prices, digest(answer)])+'\n').encode())
    assert totals["verified"] == 1 << n
    return dict(points=n, inverted=inverted, totals=totals, groups=[dict(width=w, **v) for w,v in sorted(groups.items())],
                maximal_cuts=cuts, sha256=checksum.hexdigest())


def half_word(h, mask):
    return tuple(2*int(i%2 == 0)+(mask >> i & 1) for i in range(h))


def site_orbit(mask, h):
    full = (1 << h)-1
    reverse = int(format(mask, f'0{h}b')[::-1], 2)
    reverse = ((reverse << 1) & full) | (reverse >> (h-1))
    result = set()
    for word in (mask, reverse):
        for _ in range(h//2):
            for flips in (0, full//3, 2*(full//3), full):
                result.add(word ^ flips)
            word = ((word << 2) & full) | (word >> (h-2))
    return result


def spectrum_partition(h):
    """Partition standalone half words by formal signed trace, allowing shore flips."""
    seen = set()
    sizes = Counter()
    orbits = related_pairs = 0
    radix = 1 << (4*h).bit_length()
    for phase in range(1 << h):
        if phase in seen:
            continue
        orbit = site_orbit(phase, h)
        seen.update(orbit)
        related_pairs += len(orbit)**2
        orbits += 1
        trace = _segment_trace(half_word(h, phase), radix, Work(None))
        keys = tuple(sorted(trace))
        transforms = []
        for dx, dy in product((0, 1), repeat=2):
            values = []
            for key in keys:
                a, b = divmod(key//radix**2, radix)
                values.append(trace[key]*(-1)**(dx*(h//2-a)+dy*(h//2-b)))
            transforms.append(tuple(values))
        sizes[keys, min(transforms)] += len(orbit)
    assert sum(sizes.values()) == 1 << h
    return dict(half=h, site_orbits=orbits, spectra=len(sizes), site_pairs=related_pairs,
                spectral_pairs=sum(size**2 for size in sizes.values()))


def product_growth():
    rows = []
    for m in (1, 2, 3, 4):
        h = 12*m
        radix = 1 << (4*h).bit_length()
        left, right = half_word(h, 0), half_word(h, (1 << h)-1)
        work = Work(None)
        rel = half_relation(left, right, h, work)
        table = _segment_trace(left, radix, Work(None))
        for a,b,t in product(range(m+1), repeat=3):
            x,y = a+t,b+t
            assert table[x*radix**3+y*radix**2+2*(x+y)*radix+t] > 0
        result, pairs = sector_square(table, rel, h, radix, work)
        lower = ((m+1)**3+1)//2
        assert pairs >= lower*(lower+1)//2
        rows.append(dict(half=h, input_terms=len(table), retained_pairs=pairs, output_slots=len(result),
                         nonzero=sum(v!=0 for v in result.values()), steps=work.steps))
    return rows


def motions(left, right):
    """Literal comparison with every site motion and both pair partitions."""
    h = len(left)
    answers = set()
    for origin in (0, 1):
        a, b = left[origin:]+left[:origin], right[origin:]+right[:origin]
        binary = len(set(zip(a[::2], a[1::2]))) <= 2
        for direction, offset in product((1, -1), range(0,h,2)):
            for block in (False, True):
                if block and (not binary or direction == 1):
                    continue
                if block:
                    perm = [(offset-2*(i//2)+i%2) % h for i in range(h)]
                else:
                    perm = [(offset+direction*i) % h for i in range(h)]
                flips = [a[j] ^ v for j,v in zip(perm,b)]
                if all(t == flips[i%2] for i,t in enumerate(flips)):
                    answers.add('blocks' if block else 'sites')
    return answers


def obstruction():
    examples = []
    for h in (12, 14, 16, 20, 32, 48, 64):
        left, right = half_word(h,207), half_word(h,243)
        rel = half_relation(left, right, 4, Work(None))
        assert rel is not None
        if h >= 14:
            assert rel.block_reversal and motions(left, right) == {'blocks'}
        radix = 1 << (4*h).bit_length()
        trace = _segment_trace(left,radix,Work(None))
        assert trace == _segment_trace(right,radix,Work(None))
        examples.append(dict(half=h, terms=len(trace), relation=asdict(rel)))
    base_left, base_right = half_word(12,315), half_word(12,567)
    # Independent exhaustive enumeration of selected subsets for the two seeds.
    seeds = []
    for word in (base_left, base_right):
        table = Counter()
        for mask in range(1 << 12):
            selected = [mask >> i & 1 for i in range(12)]
            a, b = sum(selected[::2]), sum(selected[1::2])
            t = sum(v*selected[i-1] for i,v in enumerate(selected))
            sign = (-1)**sum((1-u)*(v & 1) for u,v in zip(selected,word))
            table[a,b,t] += sign
        seeds.append({k:v for k,v in table.items() if v})
    assert seeds[0] == seeds[1] and len(seeds[0]) == 28
    repeats = []
    for r in (1, 2, 3, 4):
        left, right = base_left*r, base_right*r
        radix = 1 << (4*len(left)).bit_length()
        assert not motions(left,right)
        assert half_relation(left,right,sum(a != b for a,b in zip(left,right)),Work(None)) is None
        table = _segment_trace(left,radix,Work(None))
        assert table == _segment_trace(right,radix,Work(None))
        repeats.append(dict(copies=r, terms=len(table)))
    third = []
    for letters in ((0,1,2),(2,1,0)):
        word = tuple(2*int(i==0)+(letter >> i & 1) for letter in letters for i in (0,1))
        table = _segment_trace(word,64,Work(None))
        third.append(sum(v*2**(k//64**3)*3**(k//64**2%64)*2**(k%64) for k,v in table.items()))
    assert third == [15960,16800]
    mismatch = []
    for mask in (3, 9):
        table = _segment_trace(half_word(8, mask), 64, Work(None))
        mismatch.append(table.get(64**3+64**2+4*64+1, 0))
    assert mismatch == [4, 0]
    return dict(binary_reversal=examples, three_letter_reversal=third, same_totals_edge=mismatch,
                missed_seeds=[315,567],
                seed_table=[[*k,v] for k,v in sorted(seeds[0].items())], repeats=repeats)


def scaling():
    records = []
    for h in (8, 12, 14, 16, 20, 24, 32):
        edges = geometry(h, "long cycle")
        rows = chart_input(h, edges)[2]
        for kind in ('complement','binary reversal'):
            left, right = (half_word(h,207), half_word(h,243)) if kind == 'binary reversal' else (
                half_word(h,117), half_word(h,117 ^ ((1<<h)-1)))
            for offset in range(h):
                bits = [t & 1 for t in (left[offset:]+left[:offset]+right[offset:]+right[:offset])]
                phase = phase_mask(bits)
                bg, chart = component_charts(rows,phase)[0]
                word = chart[2][0][0][1]
                span, search = recognized(word)
                if span is None:
                    continue
                square = interval_plan(word,span,bg,0,Work(None,steps=search),split=5 <= span.width <= 8,square=True)
                if square is not None and (kind != 'binary reversal' or h < 14 or square.half_relation.block_reversal):
                    break
            else:
                continue
            forward = interval_plan(word,span,bg,0,Work(None,steps=search),split=5 <= span.width <= 8)
            sequential = cross_component_plan(rows,phase,0,charts=((bg,chart),))
            assert dict(square.profiles_and_weights()) == dict(forward.profiles_and_weights()) == sequential.terms
            if h <= 16:
                assert square.bias() == sequential.bias()
            if h <= 12:
                physical = physical_cross_walk(h,h,edges,phase)[0]
                width = 3*comb(2*h,2)*(2*h-2)-comb(2*h,2)-2*h-1
                assert ((1 << width)-square.bias())//2 == physical
            records.append(dict(points=2*h,kind=kind,phase=phase,resources=details(square),
                                forward=forward.states,sequential=sequential.states))
    return records


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    flags = dict(cycle_windows=True,cycle_intervals=True,split_intervals=True,half_squares=True)
    cases = [raw(8,p,traced=p == 11745,**flags) for p in (11745,3945,6951,1309,9644,6101,37)]
    recodes = [raw(8,11745,seed=seed,rename=names,transpose=t,invert=s,**flags)
               for seed,names in ((37,None),(43,919)) for t,s in product((False,True),repeat=2)]
    for sign in (False,True):
        assert len({(v['current'],v['sha256']) for v in recodes if v['inverted']==sign})==1
    report = dict(cap=CAP,census=[census(h) for h in range(4,9)],inverted=census(8,True),raw=cases,
                  recodes=recodes,scaling=scaling(),obstruction=obstruction(),product_growth=product_growth(),
                  partition=[spectrum_partition(h) for h in range(4,17,2)])
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
