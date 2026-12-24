"""A25-07: missing-file effects in the index, one deposit omitted at a time, on a disposable copy of the metadata.
Inputs (read only, pinned): A25-05's boundary (45 tracked deposit files; every stored copy of the 487 digests, by
content) and A25-06's 220 complete file sets (roles, original, verdict, kind, positions).
  copy       the location metadata (digest -> stored locations) is written to a temporary file and only that copy is
             edited; no deposit file is opened, moved or deleted;
  omission   for each of the 45 files in turn, every location in that file is removed from the copy. A set is lost when
             some role has no remaining location (it cannot be assembled from the other 44 files); the loss is of the
             source (cnf), of the witness (model.json / cert.json / rup), or of both. A set that stays assemblable but
             is no longer complete in any one file is counted separately;
  originals  an original is lost when every one of its sets is lost; affected when some are; split by SAT / UNSAT;
  restore    after each omission every removed location is put back, and the restored copy must equal the baseline
             byte for byte; the baseline itself must reproduce A25-06 (216 sets in one file, 4 in two).
No producer, solver or checker is run.
Output: experiments/results/a25-07-missing-file/missing.json
Run from the repository root: python3 -m experiments.claude_a25_07_missing_file
Written by Opus (Claude Opus 5.5) for todo.md task A25-07.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile

R = Path('experiments/results')
OUT = R / 'a25-07-missing-file'
PINS = {'a25-05-storage-boundary/boundary.json': '77d9a64e7b6a46a8db60871bec16d3d1ccb193889753fde7fc4943a185bcb916',
        'a25-06-single-file/single_file.json': '9428483138f2705b6419c12a5fb9099da0e1740264ea7fedb352b916308579f2'}


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def dump(meta):
    return json.dumps(meta, indent=1, sort_keys=True).encode()


def evaluate(meta, sets):
    """per set: assemblable from the listed locations, and the files that complete it alone"""
    files = {d: {loc.split('!')[0] for loc in locs} for d, locs in meta.items()}
    out = []
    for s in sets:
        missing = sorted(role for role, d in s['roles'].items() if not files.get(d))
        alone = set.intersection(*(files.get(d, set()) for d in s['roles'].values()))
        out.append(dict(missing=missing, one_file=bool(alone)))
    return out


def main():
    bnd = js('a25-05-storage-boundary/boundary.json')
    files = sorted([*bnd['boundary']['u24_06_ten'], *bnd['boundary']['other_tracked']])
    assert len(files) == 45
    sets = js('a25-06-single-file/single_file.json')['rows']
    assert len(sets) == 220

    tmp = Path(tempfile.mkdtemp())
    try:
        meta_path = tmp / 'locations.json'
        meta_path.write_bytes(dump(bnd['copies']))            # the disposable copy
        baseline_bytes = meta_path.read_bytes()
        meta = json.loads(baseline_bytes)
        base = evaluate(meta, sets)
        assert not any(b['missing'] for b in base)
        assert sum(b['one_file'] for b in base) == 216        # A25-06
        by_orig = defaultdict(list)
        for i, s in enumerate(sets):
            by_orig[s['source']].append(i)
        verdict = {s['source']: s['verdict'] for s in sets}
        assert len(by_orig) == 215

        results = []
        for f in files:
            removed = {d: [l for l in locs if l.split('!')[0] == f] for d, locs in meta.items()}
            removed = {d: v for d, v in removed.items() if v}
            for d, v in removed.items():
                meta[d] = [l for l in meta[d] if l not in v]
            meta_path.write_bytes(dump(meta))
            ev = evaluate(json.loads(meta_path.read_bytes()), sets)
            lost = [i for i, e in enumerate(ev) if e['missing']]
            why = Counter()
            for i in lost:
                m = set(ev[i]['missing'])
                why['source and witness' if 'cnf' in m and m - {'cnf'} else 'source' if 'cnf' in m else 'witness'] += 1
            one_file_lost = [i for i, e in enumerate(ev) if not e['missing'] and base[i]['one_file'] and not e['one_file']]
            lost_set = set(lost)
            o_lost = [h for h, ix in by_orig.items() if all(i in lost_set for i in ix)]
            o_aff = [h for h, ix in by_orig.items() if any(i in lost_set for i in ix) and h not in o_lost]
            results.append(dict(
                file=f, locations_removed=sum(len(v) for v in removed.values()), digests_touched=len(removed),
                sets_lost=len(lost), sets_lost_by_kind=dict(Counter(sets[i]['kind'] for i in lost)),
                sets_lost_by_cause=dict(why),
                sets_no_longer_in_one_file=len(one_file_lost),
                originals_lost=dict(Counter(verdict[h] for h in o_lost)),
                originals_lost_ids=sorted(h[:16] for h in o_lost),
                originals_with_some_sets_lost=dict(Counter(verdict[h] for h in o_aff))))
            # restore every removed location and require the baseline exactly
            for d, v in removed.items():
                meta[d] = sorted(meta[d] + v)
            meta_path.write_bytes(dump(meta))
            assert meta_path.read_bytes() == baseline_bytes, f
            assert evaluate(json.loads(meta_path.read_bytes()), sets) == base
    finally:
        shutil.rmtree(tmp)

    effect = [r for r in results if r['sets_lost'] or r['sets_no_longer_in_one_file']]
    none = [r['file'] for r in results if not r['locations_removed']]
    single = defaultdict(list)          # originals that one omission removes, and which omissions do
    for r in results:
        for h in r['originals_lost_ids']:
            single[h].append(r['file'])
    full = {h[:16]: h for h in by_orig}
    at_risk = dict(n=len(single), verdicts=dict(Counter(verdict[full[h]] for h in single)),
                   survive_any_single_omission=dict(Counter(verdict[h] for h in by_orig if h[:16] not in single)),
                   originals={h: sorted(v) for h, v in sorted(single.items())})
    summary = dict(
        files=45, files_without_any_of_the_487=len(none), originals_lost_by_some_single_omission=at_risk,
        files_with_an_effect=len(effect),
        any_set_lost_by_one_omission=sum(r['sets_lost'] for r in results),
        table=[{k: v for k, v in r.items() if k != 'originals_lost_ids'} for r in effect],
        restore='every omission restored; the copy equalled the baseline byte for byte 45 times')
    out = dict(summary=summary, omissions=results)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'missing.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
