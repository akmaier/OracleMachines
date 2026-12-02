"""Replay archived two-row candidates against the raw training CNF. Run from repo root."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments import measure_cnf_anonymous_rows as archive

PANEL = ROOT / 'experiments/results/cnf-anonymous-rows'


def image(clause, mapping):
    return tuple(sorted(archive.signed_image(v, mapping) for v in clause))


def distinguishing_pairs(signature, swap):
    """Order the two-clause orbits using only the donor. Include absent mates."""
    pairs = []
    for clause, copies in signature.items():
        if not any(abs(v) in swap for v in clause):
            continue
        mate = image(clause, swap)
        if copies > signature[mate]:
            pairs.append((clause, mate, copies, signature[mate]))
    return sorted(pairs)


def compare(donor, template, candidate, raw):
    changed = [(a, b) for a, b in zip(template, candidate, strict=True) if a != b]
    assert len(changed) == 2
    swap = archive.row_swap(changed[0][0], changed[1][0])
    direct = {abs(v): y if v > 0 else -y for a, b in changed for v, y in zip(a, b, strict=True)}
    pairs = distinguishing_pairs(donor, swap)
    target = archive.clause_multiset(raw)
    scores = [0, 0]
    prefixes = {}
    first = None
    for index, (c, mate, a, b) in enumerate(pairs):
        x, y = target[image(c, direct)], target[image(mate, direct)]
        scores[0] += abs(x-a) + abs(y-b)
        scores[1] += abs(y-a) + abs(x-b)
        if index == 0:
            first = dict(clause=c, mate=mate, donor=[a,b], target=[x,y], scores=scores.copy())
        if index+1 in (1, 2, 4, 8):
            prefixes[index+1] = scores.copy()
    for cap in (1, 2, 4, 8):
        if cap > len(pairs):
            prefixes[cap] = scores.copy()
    return dict(pairs=len(pairs), separation=2*sum(a-b for _,_,a,b in pairs),
                first=first, prefixes=prefixes, scores=scores), direct, swap, target


def edited_witness_control():
    template = [[1,2,3], [4,5,6], [7,8,9]]
    training = template + [[-1,-7]]
    rename = {1:-10, 2:11, 3:12, 4:13, 5:14, 6:-15}
    candidate = archive.old.renamed(template, rename)
    scores = {}
    for label, extra in [('retain',[[-1,-7]]), ('delete',[]), ('replace',[[-4,-7]])]:
        target = archive.old.renamed(template+extra, rename)
        comparison, _, _, _ = compare(archive.clause_multiset(training), template, candidate, target)
        scores[label] = comparison['scores']
    assert scores == {'retain':[0,2], 'delete':[1,1], 'replace':[2,0]}
    return dict(training=training, renaming=rename, scores=scores)


def main():
    io = archive.io
    checkpoint = io.load(PANEL/'checkpoint.json')
    assert all(io.sha(PANEL/f) == h for f, h in checkpoint['artifacts'].items())
    assert all(io.sha(f) == h for f, h in checkpoint['sources'].items())
    protocol = io.load(PANEL/'protocol.json')
    donors = io.bound(protocol['build'])['training']
    templates = io.bound(io.bound(protocol['protocol'])['parent_templates'])
    cases = io.load(PANEL/'build.json')['cases']
    patches = io.load(PANEL/'patches.json')
    replay = io.load(PANEL/'replay.json')

    @lru_cache(maxsize=1)
    def donor(index):
        rec = donors[str(index)]
        raw = archive.old.parent.training_source(rec['family'], rec['seed'])
        assert archive.old.rectangles.digest(raw) == rec['source']
        return archive.clause_multiset(raw)

    checked = {}
    for key, original, raw, changes, _, _, _, _ in archive.controls(protocol):
        if not key.endswith(('/distinguished-pair','/symmetric-pair')):
            continue
        rec = cases[key]
        assert archive.old.rectangles.digest(raw) == rec['source']
        patch = patches[rec['patch']]
        assert archive.old.rectangles.digest(patch) == rec['patch']
        index = patch['template']
        template = templates[index]['matrix']
        candidate = archive.rule.prior.decode(templates, patch)['matrix']
        audit, direct, swap, target = compare(donor(index), template, candidate, raw)
        # Hidden data enter only here, after the two scores have been computed.
        flipped = {v: archive.signed_image(swap[v], direct) for v in direct}
        assert changes in (direct, flipped)
        actual = int(changes != direct)
        assert replay[key]['signed_matches'][0] == (0 if actual else len(changes))
        # An independent whole-CNF distance check exercises every discarded orbit.
        distances = []
        for mapping in (direct, flipped):
            inverse = {abs(y): v if y > 0 else -v for v, y in mapping.items()}
            aligned = Counter({image(c, inverse): n for c,n in target.items()})
            training = donor(index)
            distances.append((aligned-training).total() + (training-aligned).total())
            if mapping == changes:
                assert aligned == archive.clause_multiset(original)
        assert distances[1]-distances[0] == audit['scores'][1]-audit['scores'][0]
        checked[key] = dict(audit, historical_order=actual, full_distances=distances)
    assert len(checked) == 72
    return dict(checkpoint=io.sha(PANEL/'checkpoint.json'), cases=checked,
                edited_witness_control=edited_witness_control())


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True, indent=2))
