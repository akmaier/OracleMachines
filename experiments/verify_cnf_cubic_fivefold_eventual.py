"""Certify a depth-by-depth quartic range order followed by an infinite tail."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

from .cnf_cubic_cross_components import Work
from .cnf_cubic_fivefold_order import eventual_order, root_interval
from .cnf_cubic_fivefold_quartic import MARK, child, child_blocks, run_matrix, trace_rows, word_runs
from .cnf_cubic_pair_mark_decoder import band_from_word
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import quartic_at_two
from .measure_cnf_cubic_pair_interleavings import interleave
from .verify_cnf_cubic_fivefold_residues import small_fibers


def range_order(left, right):
    if left[1] < right[0]:
        return 1
    if right[1] < left[0]:
        return -1
    return 0


def exact_range(word, depth, work):
    def visit(matrix, remaining):
        if not remaining:
            return (trace_rows(MARK, matrix, work)[2],)*2
        blocks = child_blocks(matrix, work)
        a, b = [visit(child(matrix, blocks, sign, work), remaining-1) for sign in (1, -1)]
        return min(a[0], b[0]), max(a[1], b[1])
    return visit(run_matrix(word_runs(word, work), work), depth)


def certify_pair(words, work):
    """Compare two candidate orbits already certified to share a band."""
    charts = [root_interval(word, work) for word in words]
    if any(chart is None for chart in charts):
        return dict(tail=0, reason='circumference below interval bound')
    order, start = eventual_order(*charts)
    children = None

    def child_charts():
        nonlocal children
        if children is None:
            children = [[root_interval(interleave(word, sep), work)
                         for sep in ((0, 1, 1, 0), (1, 0, 0, 1))] for word in words]
        return children

    if not order:
        tails = [eventual_order(a, b) for a, b in product(*child_charts())]
        signs = {v for v, _ in tails}
        if signs == {1} or signs == {-1}:
            order = signs.pop()
            start = 1+max(d for _, d in tails)
        else:
            if 1 in signs and -1 in signs:
                first = 1+max(min(d for s, d in tails if s == sign) for sign in (-1, 1))
                return dict(tail=0, interleaved_from=first, prefix_tails=tails)
            return dict(tail=0, prefix_tails=tails)
    refined_tail = children is not None
    early = []
    enumerated = []
    for depth in range(1, start):
        bounds = [chart.bounds(5**depth) for chart in charts]
        sign = range_order(*bounds)
        if not sign and depth > 1:
            bounds = []
            for side in child_charts():
                values = [c.bounds(5**(depth-1)) for c in side]
                bounds.append((min(v[0] for v in values), max(v[1] for v in values)))
            sign = range_order(*bounds)
        if not sign:
            sign = range_order(*(exact_range(word, depth, work) for word in words))
            enumerated.append(depth)
        early.append(sign)
    while early and early[-1] == order:
        early.pop()
    return dict(tail=order, first_fixed_depth=1+len(early), early=early, refined_tail=refined_tail,
                analytic_tail_from=start, exact_range_depths=enumerated)


def check_examples(examples, work):
    """Rebuild the signed band and literal quartics independently on archived witnesses."""
    measurements = 0
    for example in examples.values():
        roots = [tuple(map(int, key)) for key in example['words']]
        assert band_from_word(roots[0], 1, work) == band_from_word(roots[1], 1, work)
        sides = [[root] for root in roots]
        for depth in (1, 2, 3):
            sides = [[interleave(word, sep) for word in side for sep in ((0, 1, 1, 0), (1, 0, 0, 1))]
                     for side in sides]
            quartics = [[quartic_at_two(marked_runs(word), work) for word in side] for side in sides]
            measurements += sum(map(len, sides))
            actual = range_order(*[(min(values), max(values)) for values in quartics])
            expected = example['early'][depth-1] if depth < example['first_fixed_depth'] else example['tail']
            assert actual == expected
    return measurements


def census(limit):
    rows = []
    for m in range(2, limit+1):
        work = Work(None)
        population, groups = small_fibers(m)
        counts, thresholds, changes = Counter(), Counter(), Counter()
        digest = sha256()
        unresolved, interleaved, witnesses = [], [], {}
        for group in groups:
            for a, b in combinations(group, 2):
                result = certify_pair((a, b), work)
                words = [''.join(map(str, w)) for w in (a, b)]
                digest.update(json.dumps([words, result], sort_keys=True).encode()+b'\n')
                counts['pairs'] += 1
                if not result['tail']:
                    outcomes = interleaved if 'interleaved_from' in result else unresolved
                    outcomes.append(dict(words=words, **result))
                    continue
                thresholds[result['first_fixed_depth']] += 1
                counts['refined_tail'] += result['refined_tail']
                counts['literal_range_queries'] += len(result['exact_range_depths'])
                sequence = result['early']+[result['tail']]
                changes[sum(a != b for a, b in zip(sequence, sequence[1:]))] += 1
                if 0 in sequence:
                    counts['overlapping_ranges'] += 1
                label = str(result['first_fixed_depth'])
                witnesses.setdefault(label, dict(words=words, **result))
        rows.append(dict(root_pairs=m, orbits=population['orbits'], ambiguous_bands=len(groups),
                         counts=dict(counts), first_fixed_depths=dict(sorted(thresholds.items())),
                         order_changes=dict(sorted(changes.items())), unresolved=unresolved,
                         **({'persistent_interleaving': interleaved} if interleaved else {}),
                         examples=witnesses, independent_literal_quartics=check_examples(witnesses, work),
                         digest=digest.hexdigest()))
    return rows


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--max-pairs', type=int, default=28)
    args = parser.parse_args()
    data = census(args.max_pairs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2)+'\n')
