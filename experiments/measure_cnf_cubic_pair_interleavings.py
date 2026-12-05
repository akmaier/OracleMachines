"""Classify complete marked profiles inside diagonals with independently variable scales."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
from resource import RUSAGE_SELF, getrusage
import sys
from time import perf_counter

from .cnf_cubic_cross_components import Work
from .cnf_cubic_pair_mark_decoder import pair_letters, reverse_complement
from .cnf_cubic_pair_run_lengths import marked_runs, primitive_suffix, suffix_from_runs
from .cnf_cubic_tile_algebra import trace_polynomial
from .measure_cnf_cubic_pair_fibers import scan_seed_diagonal
from .measure_cnf_cubic_pair_mark_decoder import three_traces


def interleave(fine, coarse):
    return fine+tuple(bit for v in coarse for bit in (v, *fine))


def balanced_coarse(p):
    half = (p-1)//2
    for ones in combinations(range(half), half//2):
        prefix = tuple(int(i in ones) for i in range(half))
        if prefix[0] == 0:
            yield prefix+prefix[::-1]


def classify_word(word, expected):
    work = Work(None)
    candidates = []
    stats = scan_seed_diagonal(word, work, candidates.append)
    size = len(word)+1
    canonical = {min(w, reverse_complement(w)) for w in candidates}
    assert len(canonical) == len(candidates) and expected <= canonical
    groups = defaultdict(list)
    inventories = set()
    for candidate in sorted(canonical):
        runs = marked_runs(candidate)
        inventory = tuple(sorted(runs))
        inventories.add(inventory)
        work.charge(13*size+len(runs)*len(runs).bit_length())
        groups[inventory, three_traces(candidate)[:2]].append(candidate)
    histogram = Counter()
    formal = Work(None)
    witnesses = []
    for group in groups.values():
        if len(group) == 1:
            histogram[1] += 1
            continue
        exact = defaultdict(list)
        for w in group:
            terms, _ = trace_polynomial(pair_letters(w), formal)
            formal.charge(len(terms)*(len(terms).bit_length()+1))
            exact[tuple(sorted(terms.items()))].append(''.join(map(str, w)))
        for members in exact.values():
            histogram[len(members)] += 1
            if len(members) > 1:
                witnesses.append(members)
    return dict(n=size, diagonal_orbits=stats['diagonal_orbits'], inventories=len(inventories),
                known_construction_orbits=len(expected), peak_fold_states=stats['peak_sign_vectors'],
                filter_steps=work.steps, formal_steps=formal.steps, histogram=dict(histogram),
                witnesses=witnesses)


def deform_catalog(bases):
    start = perf_counter()
    seen = set()
    totals = defaultdict(Counter)
    examples = {}
    generated = generation_slots = 0
    for data in bases:
        for pair in data['collision_classes']:
            for bits in pair:
                runs = marked_runs(tuple(map(int, bits)))
                lengths = sorted(set(runs))
                for a in lengths:
                    for b in [None, *lengths]:
                        if b == a:
                            continue
                        changes = {-8, -4, -2, 2, 4, 8}
                        changes.update(v-a for v in lengths if v != a and (v-a) % 2 == 0)
                        for delta in sorted(changes):
                            if a+delta <= 0 or (b is not None and b-delta <= 0):
                                continue
                            weights = tuple(v+delta if v == a else v-delta if v == b else v for v in runs)
                            word = suffix_from_runs(weights)
                            generated += 1
                            generation_slots += len(weights)+len(word)
                            word = min(word, reverse_complement(word))
                            if word in seen or primitive_suffix(word)[0] > 1:
                                continue
                            seen.add(word)
                            row = classify_word(word, {word})
                            stats = totals[row['n']]
                            stats['seeds'] += 1
                            stats['max_diagonal'] = max(stats['max_diagonal'], row['diagonal_orbits'])
                            size = max(row['histogram'])
                            stats['max_complete'] = max(stats['max_complete'], size)
                            stats['seeds_with_a_collision_in_diagonal'] += int(size > 1)
                            stats['formal_steps'] += row['formal_steps']
                            stats['filter_steps'] += row['filter_steps']
                            if size >= 2 and (row['n'] not in examples or len(examples[row['n']]) < size):
                                examples[row['n']] = max(row['witnesses'], key=len)
    peak = getrusage(RUSAGE_SELF).ru_maxrss*(1 if sys.platform == 'darwin' else 1024)
    return dict(proposed_orders=generated, generated_run_and_word_entries=generation_slots,
                unique_primitive_seeds=len(seen), seconds_including_generation=perf_counter()-start,
                process_peak_rss_bytes=peak, by_circumference=dict(sorted(totals.items())),
                exact_examples=dict(sorted(examples.items())))


def main(path, nested, deform):
    source = Path(__file__).parent/'results/cnf-cubic-pair-continuation/census.json'
    bases = [r for r in json.loads(source.read_text()) if r['n'] in (24, 27)]
    if deform:
        result = deform_catalog(bases)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2)+'\n')
        return
    rows = []
    for data in bases:
        for index, pair in enumerate(data['collision_classes']):
            words = [tuple(map(int, bits)) for bits in pair]
            if nested:
                if index not in (0, len(data['collision_classes'])-1):
                    continue
                coarse, = balanced_coarse(5)
                fine = words[0]
                frontier = set(words)
                for level in range(1, 4):
                    expected = set()
                    for w in frontier:
                        for separator in (coarse, reverse_complement(coarse)):
                            child = interleave(w, separator)
                            expected.add(min(child, reverse_complement(child)))
                    assert len(expected) == 2**(level+1)
                    result = classify_word(interleave(fine, coarse), expected)
                    rows.append(dict(base_n=data['n'], base_class=index, level=level, **result))
                    fine, frontier = interleave(fine, coarse), expected
                continue
            for p in (5, 9):
                for coarse in balanced_coarse(p):
                    expected = set()
                    for fine in words:
                        for level in (coarse, reverse_complement(coarse)):
                            w = interleave(fine, level)
                            expected.add(min(w, reverse_complement(w)))
                    assert len(expected) == 4
                    result = classify_word(interleave(words[0], coarse), expected)
                    rows.append(dict(base_n=data['n'], base_class=index,
                                     coarse=''.join(map(str, coarse)), **result))
        print(data['n'], len(rows), max(max(row['histogram']) for row in rows), flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, indent=2)+'\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--nested', action='store_true')
    modes.add_argument('--deform', action='store_true')
    args = parser.parse_args()
    main(args.output, args.nested, args.deform)
