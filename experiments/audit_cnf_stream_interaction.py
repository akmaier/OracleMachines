"""Recompute the cost of e009's next complete bipartite resolution step."""
from collections import Counter
from pathlib import Path
import sys

from experiments import cnf_stream_subsumption as method
from experiments import measure_cnf_stream_subsumption as bench


def audit(directory):
    case = next(c for c in bench.io.load(directory/'stream-0.json')['cases'] if c['id']=='e009')
    prefix = bench.io.read_certificate(case['prefix'])
    suffix = bench.io.read_certificate(case['suffix'])
    source = next(row['source'] for row in bench.panel() if row['id']=='e009')
    verified = method.check(source, dict(format=method.FORMAT, prefix=prefix, suffix=suffix))
    assert verified['answer'] is None
    order = prefix['order']
    msgs = prefix['messages'] + [dict(kind='clause',data=rows) for rows in suffix]
    i = len(msgs)
    pivot = order[i]
    clauses, graph = method.base.boolean.layout(source, Counter())
    seps, children, buckets = method.base.boolean.prepare(clauses, graph, order, Counter())
    stop = case['diag']['attempts'][-1]
    parts, error = method.inputs(i, pivot, buckets, children, msgs, method.lazy.MESSAGE_LIMIT-stop['stored_before'])
    assert error is None
    pos, neg, neutral = parts[:3]
    neg_tails = [set(row)-{-pivot} for row in neg]
    occurrences = {}
    for j, tail in enumerate(neg_tails):
        for v in tail:
            occurrences[v] = occurrences.get(v, 0) | (1 << j)
    witnesses = [set(w) for w in parts[3]]
    def keep(literals):
        return len(literals) <= method.SHORT or not any(w <= literals for w in witnesses)

    neutrals = {tuple(c) for c in neutral}
    kept_neutral = [c for c in neutrals if keep(set(c))]
    available = method.lazy.MESSAGE_LIMIT - stop['stored_before']
    # Give all neutral output free sharing. Accumulate just enough distinct
    # surviving non-neutral clauses to test whether the new payload still fits.
    novel = set()
    novel_units = 0
    survivors = surviving_work = unions = 0
    for row in pos:
        forbidden = 0
        tail = set(row)-{pivot}
        for v in tail:
            forbidden |= occurrences.get(-v, 0)
            unions += 1
        # Independent direct literal-intersection check for every partner.
        opposite = {-v for v in tail}
        for j, other in enumerate(neg_tails):
            conflicts = not opposite.isdisjoint(other)
            assert bool(forbidden & (1 << j)) == conflicts
            if not conflicts:
                survivors += 1
                surviving_work += 1 + len(tail) + len(other)
                if novel_units <= available:
                    merged = tail | other
                    candidate = tuple(sorted(merged))
                    if candidate not in neutrals and candidate not in novel and keep(merged):
                        novel.add(candidate)
                        novel_units += 1 + len(candidate)
    pairs = len(pos)*len(neg)
    neutral_units = sum(1+len(row) for row in neutral)
    inputs = sum(1+len(row) for group in parts[:3] for row in group)
    return dict(prefix=case['prefix'],suffix=case['suffix'],index=i,pivot=pivot,
                positive=len(pos),negative=len(neg),neutral=len(neutral),pairs=pairs,
                tautological_pairs=pairs-survivors,non_tautological_pairs=survivors,
                mask_count=len(occurrences),bits_per_mask=len(neg),mask_unions=unions,
                input_units=inputs,neutral_units=neutral_units,surviving_pair_work=surviving_work,
                candidate_work_before_index_cost=inputs+neutral_units+surviving_work,
                remaining_work=method.lazy.WORK_LIMIT-stop['work_spent_before'],
                stored_before=stop['stored_before'], available=available,
                retained_distinct_neutrals=len(kept_neutral),
                retained_neutral_units=sum(1 + len(row) for row in kept_neutral),
                novel_unit_lower_bound=novel_units, novel_clauses_counted=len(novel),
                scope='Post hoc count. Every mask bit cross-checked against tails. No further resolution message built.')


if __name__ == '__main__':
    directory, out = map(Path,sys.argv[1:])
    result = audit(directory)
    out.mkdir()
    bench.io.write(out/'interaction.json',result)
    cp = bench.io.load(directory/'checkpoint.json')
    cp['parent_checkpoint'] = bench.io.binding(directory/'checkpoint.json')
    source = str(Path(__file__).relative_to(Path.cwd()))
    cp['source_fingerprints'][source] = bench.io.sha(source)
    cp['next_stream_interaction'] = dict(audit=bench.io.binding(out/'interaction.json'),
                                         parent_manifest=bench.io.binding(directory/'manifest.json'))
    bench.io.write(out/'checkpoint.json',cp)
    bench.io.write(out/'manifest.json',dict(artifacts={str(f):bench.io.sha(f) for f in sorted(out.iterdir())}))
