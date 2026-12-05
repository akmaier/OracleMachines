"""Enumerate whole primitive run inventories and certify ties between observed trace rows."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations_with_replacement
import json
from math import gcd
from pathlib import Path
from resource import RUSAGE_SELF, getrusage
import sys
from time import perf_counter

from .cnf_cubic_cross_components import Work
from .cnf_cubic_pair_run_lengths import RunInventory, marked_runs, suffix_from_runs
from .cnf_cubic_pair_mark_decoder import pair_letters, six_multiple_words
from .cnf_cubic_tile_algebra import trace_polynomial
from .cnf_cubic_pair_runs import run_candidates
from .cnf_cubic_pair_trace_rows import RunTraceRows, interval_probe, quartic_at_two


def inventory_of(runs):
    return RunInventory(tuple(sorted(x for x in runs if x % 2)), tuple(sorted(x for x in runs if not x % 2)))


def inventories():
    prior = Path(__file__).parent/'results/cnf-cubic-pair-continuation/census.json'
    chosen = {inventory_of(marked_runs(six_multiple_words(m)[0])) for m in range(2, 81)}
    for data in json.loads(prior.read_text()):
        for members in data['collision_classes']:
            runs = marked_runs(tuple(map(int, members[0])))
            chosen.add(inventory_of(runs))
            # Perturb one length class, preserving all its occurrences.
            for length in set(runs):
                chosen.add(inventory_of(tuple(ell+12 if ell == length else ell for ell in runs)))
    # Explore repeated short runs independently of the archived collisions.
    # Enumerate every multiset in the grid, including its endpoint flavors.
    for count in (4, 6, 8, 10, 12, 14):
        for even in combinations_with_replacement((2, 4, 6), count):
            for odd in ((1, 1), (1, 3), (3, 5)):
                chosen.add(RunInventory(odd, even))
    return sorted((inv for inv in chosen if gcd(*inv.odd,*inv.even)==1),
                  key=lambda inv:(sum(inv.odd+inv.even), inv.odd, inv.even))


def split(groups, chart):
    for group in groups:
        bins = defaultdict(list)
        for order in group:
            bins[chart.trace(order)].append(order)
        yield from bins.values()


def classify(inv):
    probe_bins = {}
    ties = defaultdict(list)
    work = Work(None)
    count = 0
    for order in run_candidates(inv, work):
        count += 1
        key = interval_probe(order)
        if key in probe_bins:
            if key not in ties:
                ties[key].append(probe_bins[key])
            ties[key].append(order)
        else:
            probe_bins[key] = order
    assert count == inv.candidate_orbits
    one = RunTraceRows.for_inventory(inv, 1)
    two = RunTraceRows.for_inventory(inv, 2)
    full = RunTraceRows.for_inventory(inv, one.count//2)
    reduced = RunTraceRows.sufficient_for_equality(inv)
    probe_ties = sum(map(len, ties.values()))
    reference_work = Work(None)
    reference_tables = 0
    scalar_work = Work(None)
    first, scalar, fourth, complete = (Counter({1: count-probe_ties}) for _ in range(4))
    witnesses = {}
    for same_interval in split(ties.values(), one):
        first[len(same_interval)] += 1
        if len(same_interval) == 1:
            scalar[1] += 1
            fourth[1] += 1
            complete[1] += 1
            continue
        by_scalar = Counter(quartic_at_two(order, scalar_work) for order in same_interval)
        scalar.update(by_scalar.values())
        quartic = list(split([same_interval], two))
        if len(by_scalar) < len(quartic) and 'scalar_misses' not in witnesses:
            seen_values = {}
            for group in quartic:
                value = quartic_at_two(group[0], scalar_work)
                if value in seen_values:
                    witnesses['scalar_misses'] = [seen_values[value], group[0]]
                    break
                seen_values[value] = group[0]
        if len(quartic)>1 and 'quartic_separates' not in witnesses:
            witnesses['quartic_separates'] = [quartic[0][0],quartic[1][0]]
        for same_quartic in quartic:
            fourth[len(same_quartic)] += 1
            if len(same_quartic)==1:
                complete[1] += 1
                continue
            exact = list(split([same_quartic], full))
            assert list(split([same_quartic], reduced)) == exact
            # Independently expand the original homogeneous trace for every
            # tied quartic candidate in the small census. Larger cases use
            # the injective packed transfer; their full bit width is recorded.
            if one.total <= 64:
                keys = set()
                for same_profile in exact:
                    tables = []
                    for order in same_profile:
                        terms, _ = trace_polynomial(pair_letters(suffix_from_runs(order)), reference_work)
                        tables.append(tuple(sorted(terms.items())))
                    assert len(set(tables)) == 1 and tables[0] not in keys
                    keys.add(tables[0])
                    reference_tables += len(tables)
            if len(exact)>1 and 'quartic_misses' not in witnesses:
                witnesses['quartic_misses'] = [exact[0][0],exact[1][0]]
            for same_profile in exact:
                complete[len(same_profile)] += 1
                if len(same_profile) > max(1, len(witnesses.get('complete_collision', ()))):
                    witnesses['complete_collision'] = same_profile
    assert all(sum(k*v for k,v in hist.items())==count for hist in (first,scalar,fourth,complete))
    return dict(pairs=one.total//2, odd=inv.odd, even=inv.even, orbits=count, probe_tied_orders=probe_ties,
                interval=dict(+first), scalar_after_interval=dict(+scalar), quartic=dict(+fourth), full=dict(+complete),
                witnesses=witnesses, enumeration_steps=work.steps, full_code_bits=full.mask.bit_length(),
                small_reference_tables=reference_tables, small_reference_steps=reference_work.steps,
                scalar_steps=scalar_work.steps)


def main(path, limit, large):
    start = perf_counter()
    known = set()
    if large:
        prior = Path(__file__).parent/'results/cnf-cubic-pair-continuation/census.json'
        for data in json.loads(prior.read_text()):
            if data['n'] in (24,27):
                for pair in data['collision_classes']:
                    known.add(inventory_of(marked_runs(tuple(map(int,pair[0])))))
    collection = [inv for inv in inventories() if inv.candidate_orbits<=limit or inv in known]
    rows = [classify(inv) for inv in collection]
    peak = getrusage(RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    summary = dict(order_limit=limit, include_24_27_collision_inventories=large,
                  inventories=len(rows), orbits=sum(r['orbits'] for r in rows),
                  process_peak_bytes=peak, seconds=perf_counter()-start)
    path.parent.mkdir(parents=True, exist_ok=True)
    records = ',\n'.join(json.dumps(row, separators=(',', ':')) for row in rows)
    path.write_text('{"summary": '+json.dumps(summary)+',\n"rows": [\n'+records+'\n]}\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--limit',type=int,default=2000)
    parser.add_argument('--include-large',action='store_true')
    args=parser.parse_args()
    main(args.output,args.limit,args.include_large)
