"""B25-07: single-file omissions across all 312 checked originals, using B25-03's inventory and the accepted replay records.
Checked answer sets (each a role -> digest map whose check is recorded as accepted):
  replay     the 324 checks of the Dec 24 noon replay, re-derived by B25-03's follow() (unchanged import; its printed
             outputs must again equal the committed replay.json and extra.json);
  timed      the Dec 23 evening audit's 252 verified records (the 220 timed sets of A25-06);
  alternate  the early review's six checked alternates (B25-01).
Locations: every one of I22-05's 45 files is read by content (B25-03's bodies_of(), unchanged import); a role can be read
without file F when some other file holds its bytes. A set survives the omission of F when every role survives.
For each of the 45 omissions, in memory only (no file is opened for writing, moved or deleted), and per original:
  a particular replay lost   at least one of its replay checks can no longer be assembled;
  every replay lost          none of its replay checks can be assembled;
  every checked answer lost  no checked set of any kind can be assembled;
  every timed set lost       for the 215 timed originals, none of its timed sets can be assembled (must equal A25-07).
Unresolved roles: any role of a checked set whose bytes are in none of the 45 files, and the roles B25-03 found read at
paths and digests that I22-05 does not list.
No producer, solver or checker is run.
Output: experiments/results/b25-07-wider-omissions/omissions.json
Run from the repository root: python3 -m experiments.claude_b25_07_wider_omissions
Written by Opus (Claude Opus 5.5) for todo.md task B25-07.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

import experiments.claude_b25_03_replay_inventory as B03

R = Path('experiments/results')
OUT = R / 'b25-07-wider-omissions'
PINS = {'b25-03-replay-inventory/inventory.json': '76eed5607d96f215fc3fbd45eb4460e54acae76fea8ebc142d3eb483fdf0e0b4',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'a25-07-missing-file/missing.json': '400f7f830b4545a9a0da5540475e841aa0a82063e22c0adb34685cc827b62ad5',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba'}


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def key(roles):
    return tuple(sorted(roles.items()))


def main():
    archive = {r['source']: r for r in js('u24-08-archive-table/archive_table.json')['rows']}
    verdict = {h: r['verdict'] for h, r in archive.items()}
    name = {h: r['id'] for h, r in archive.items()}
    inventory = js('b25-03-replay-inventory/inventory.json')

    # the checked sets
    dec23, extra, proofs = B03.follow()                    # asserts replay.json and extra.json byte for byte
    sets = defaultdict(lambda: defaultdict(set))           # source -> set key -> kinds
    for r in dec23 + extra + proofs:
        sets[r['source']][key({k: v['sha256'] for k, v in r['roles'].items()})].add('replay')
    for r in js('cnf-opus-dec23-evening-review/audit.json')['verified']:
        sets[r['hashes']['cnf']][key(r['hashes'])].add('timed')
    for a in js('cnf-opus-dec25-early-review/audit.json')['checked_alternatives']:
        sets[a['source']][key(a['checked']['hashes'])].add('alternate')
    assert sets.keys() == archive.keys() and len(sets) == 312
    timed = {h for h, ks in sets.items() if any('timed' in v for v in ks.values())}
    assert len(timed) == 215 and sum(sum('timed' in v for v in ks.values()) for ks in sets.values()) == 220

    # every byte of the 45 files, by content
    index = js('i22-05-aggregate-index/index.json')['rows']
    files = sorted({B03.rel(loc.removesuffix(' (gzip)').split('!')[0]) for r in index for x in r['refs']
                    for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45
    holders = defaultdict(set)
    for f in files:
        for _, b in B03.bodies_of(f):
            holders[sha256(b).hexdigest()].add(f)
    digests = {d for ks in sets.values() for k in ks for _, d in k}
    unresolved = sorted(d for d in digests if not holders[d])
    assert not unresolved

    def survives(k, omit):
        return all(holders[d] - {omit} for _, d in k)

    for h, ks in sets.items():                             # nothing is lost before any omission
        assert all(survives(k, None) for k in ks)

    a07 = {o['file']: o for o in js('a25-07-missing-file/missing.json')['omissions']}
    table, per_original = [], defaultdict(lambda: defaultdict(list))
    for f in files:
        res = defaultdict(set)
        for h, ks in sets.items():
            rep = [k for k, v in ks.items() if 'replay' in v]
            tim = [k for k, v in ks.items() if 'timed' in v]
            lost_rep = [k for k in rep if not survives(k, f)]
            if lost_rep:
                res['a particular replay'].add(h)
                if len(lost_rep) == len(rep):
                    res['every replay'].add(h)
            if not any(survives(k, f) for k in ks):
                res['every checked answer'].add(h)
            if tim and not any(survives(k, f) for k in tim):
                res['every timed set'].add(h)
        assert sorted(h[:16] for h in res['every timed set']) == a07[f]['originals_lost_ids'], f
        assert res['every checked answer'] <= res['every replay'] <= res['a particular replay']
        for kind, hs in res.items():
            for h in hs:
                per_original[h][kind].append(f)
        row = dict(file=f)
        for kind in ('a particular replay', 'every replay', 'every checked answer', 'every timed set'):
            c = Counter(verdict[h] for h in res[kind])
            row[kind] = dict(n=len(res[kind]), SAT=c['SAT'], UNSAT=c['UNSAT'])
        table.append(row)

    def at_risk(kind):
        hs = [h for h, v in per_original.items() if v.get(kind)]
        c = Counter(verdict[h] for h in hs)
        return dict(n=len(hs), SAT=c['SAT'], UNSAT=c['UNSAT'], timed=sum(h in timed for h in hs),
                    untimed=sum(h not in timed for h in hs))
    answer_loss = sorted(((name[h], verdict[h], 'timed' if h in timed else 'untimed', sorted(v['every checked answer']))
                          for h, v in per_original.items() if v.get('every checked answer')), key=lambda x: x[0])
    by_file = Counter(f for _, _, _, fs in answer_loss for f in fs)
    early = js('cnf-opus-dec25-early-review/audit.json')['details']   # the early review's answer losses, 215 timed only
    assert sorted((d['id'], sorted(d['answer_loss'])) for d in early if d['answer_loss']) == \
        sorted((i, fs) for i, _, t, fs in answer_loss if t == 'timed')
    unindexed = inventory['summary']['unindexed']
    summary = dict(
        originals=312, checked_sets=sum(len(ks) for ks in sets.values()),
        sets_by_kind=dict(Counter(kind for ks in sets.values() for v in ks.values() for kind in v)),
        files=45, files_with_any_effect=sum(any(r[k]['n'] for k in r if k != 'file') for r in table),
        at_risk={k: at_risk(k) for k in ('a particular replay', 'every replay', 'every checked answer', 'every timed set')},
        answer_loss_by_file=dict(sorted(by_file.items())),
        unresolved_roles=dict(not_in_45=len(unresolved),
                              read_at_paths_and_digests_not_in_i22_05=dict(originals=unindexed['originals'],
                                                                         paths=len(unindexed['roles']),
                                                                         digests=len({r['sha256'] for r in unindexed['roles']}))),
        early_review_timed_answer_losses_reproduced=True,
        a25_07_timed_losses_reproduced=True)
    out = dict(summary=summary, table=[r for r in table if any(r[k]['n'] for k in r if k != 'file')],
               answer_loss=[dict(id=i, verdict=v, timing=t, lost_when_omitting=fs) for i, v, t, fs in answer_loss],
               originals={name[h]: {k: sorted(v) for k, v in per_original[h].items()} for h in sorted(per_original, key=lambda h: name[h])})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'omissions.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, table=out['table']), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
