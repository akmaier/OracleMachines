"""A25-06: what each of U24-06's ten tracked files supports on its own.
Inputs (read only, pinned): T24-02's table (252 matched positions, their role digests, the I22-05 reference); A25-05's
boundary (every stored copy of the 487 digests, by content, in the 45 tracked deposit files); I22-05's index (the
deposit locations, in order); the Dec 23 evening audit's 252 verified records (the existing replay, run through the Dec
23 noon replay's verify(), which asserts ACCEPT / verified / rc 0 and reads each role from the last listed location).
  sets       the 220 complete file sets (distinct role-digest tuples): model (cnf + model.json), self-contained
             certificate (cnf + cert.json) and certificate with an external proof (cnf + cert.json + rup);
  one file   for each of the ten files, the sets whose every role is a member (or the file itself) there; sets that no
             single file completes;
  originals  per original: at least one of its sets complete in one file, or evidence needed from several files;
  replay     for every set, the existing verified record(s) and the file(s) that replay actually read per role;
  examples   one of each kind complete in a single file, and the cases needing several files.
No producer, solver or checker is run; no file is opened except the pinned records.
Output: experiments/results/a25-06-single-file/single_file.json
Run from the repository root: python3 -m experiments.claude_a25_06_single_file
Written by Opus (Claude Opus 5.5) for todo.md task A25-06.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

R = Path('experiments/results')
OUT = R / 'a25-06-single-file'
PINS = {'t24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'a25-05-storage-boundary/boundary.json': '77d9a64e7b6a46a8db60871bec16d3d1ccb193889753fde7fc4943a185bcb916',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2'}
PREFIX = 'experiments/results/'


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def kind(roles):
    if 'model.json' in roles:
        return 'model'
    return 'certificate with external proof' if 'rup' in roles else 'self-contained certificate'


def main():
    table = [r for r in js('t24-02-positions-table/positions.json')['table'] if r['roles']]
    assert len(table) == 252
    bnd = js('a25-05-storage-boundary/boundary.json')
    ten = bnd['boundary']['u24_06_ten']
    copies = {d: [(c.split('!')[0], c.split('!')[1] if '!' in c else None) for c in v] for d, v in bnd['copies'].items()}
    assert all(f in ten for v in copies.values() for f, _ in v)
    index = js('i22-05-aggregate-index/index.json')['rows']
    verified = js('cnf-opus-dec23-evening-review/audit.json')['verified']
    assert len(verified) == 252

    sets = defaultdict(list)             # set -> positions
    for r in table:
        sets[tuple(sorted(r['roles'].items()))].append(r)
    assert len(sets) == 220

    by_hashes = defaultdict(list)
    for v in verified:
        by_hashes[tuple(sorted(v['hashes'].items()))].append(v)
    assert set(by_hashes) == set(sets)

    rows = []
    for s, ps in sorted(sets.items(), key=lambda x: (x[1][0]['source'], x[0])):
        roles = dict(s)
        files_with = {role: {f for f, _ in copies[d]} for role, d in roles.items()}
        complete_in = sorted(set.intersection(*files_with.values()))
        # what the existing replay read: I22-05's last listed location per role (verify() reads locs[-1])
        read = set()
        for p in ps:
            i, j = map(int, re.fullmatch(r'\$\.rows\[(\d+)\]\.refs\[(\d+)\]', p['index_ref']).groups())
            ref = index[i]['refs'][j]
            for role, locs in ref['deposits'].items():
                read.add((role, locs[-1].replace(' (gzip)', '').split('!')[0].removeprefix(PREFIX)))
        read_files = sorted({f for _, f in read})
        rows.append(dict(source=ps[0]['source'], verdict=ps[0]['verdict'], kind=kind(roles), roles=roles,
                         positions=[p['position'] for p in ps], complete_in=complete_in,
                         files_per_role={k: sorted(v) for k, v in files_with.items()},
                         replay=[dict(run=v['run'], call=v['call'], verifier=v['verifier']) for v in by_hashes[s]],
                         replay_read=read_files, replay_read_one_file=len(read_files) == 1))

    per_file = {}
    for f in ten:
        mine = [r for r in rows if f in r['complete_in']]
        per_file[f] = dict(sets=len(mine), by_kind=dict(Counter(r['kind'] for r in mine)),
                           originals=len({r['source'] for r in mine}),
                           verdicts=dict(Counter(v for v in {r['source']: r['verdict'] for r in mine}.values())))
    several = [r for r in rows if not r['complete_in']]
    origs = defaultdict(list)
    for r in rows:
        origs[r['source']].append(r)
    orig_cls = {h: 'one file suffices' if any(r['complete_in'] for r in rs) else 'several files needed' for h, rs in origs.items()}
    verdict = {h: rs[0]['verdict'] for h, rs in origs.items()}
    split = defaultdict(Counter)
    for h, c in orig_cls.items():
        split[c][verdict[h]] += 1
    assert sum(sum(c.values()) for c in split.values()) == len(origs) == 215

    def example(k):
        r = next(r for r in rows if r['kind'] == k and r['complete_in'])
        return dict(source=r['source'], verdict=r['verdict'], roles={a: d[:16] for a, d in r['roles'].items()},
                    complete_in=r['complete_in'],
                    members={role: sorted(f'{f}!{m}' if m else f for f, m in copies[d] if f in r['complete_in'])
                             for role, d in r['roles'].items()},
                    replay=r['replay'][0], replay_read=r['replay_read'])
    examples = {k: example(k) for k in ('model', 'self-contained certificate', 'certificate with external proof')}

    out = dict(
        sets=dict(total=220, by_kind=dict(Counter(r['kind'] for r in rows)),
                  complete_in_one_file=len(rows) - len(several), several_files=len(several),
                  by_number_of_files_completing=dict(Counter(len(r['complete_in']) for r in rows))),
        per_file=per_file,
        several_files=[dict(source=r['source'], verdict=r['verdict'], kind=r['kind'], files_per_role=r['files_per_role'],
                            positions=r['positions'], replay=r['replay']) for r in several],
        originals=dict(total=len(origs), by_class={k: dict(v) for k, v in sorted(split.items())}),
        replay=dict(records=252, sets_with_a_record=len(by_hashes),
                    read_from_one_file=sum(r['replay_read_one_file'] for r in rows),
                    read_from_several_files=sum(not r['replay_read_one_file'] for r in rows),
                    files_read=dict(Counter(f for r in rows for f in r['replay_read']))),
        examples=examples,
        rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'single_file.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
