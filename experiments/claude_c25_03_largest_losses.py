"""C25-03: what recovery of the two largest single losses needs.
The two omissions are Dec 16 noon paired-evidence.tar.gz (37 SAT originals lose every checked answer) and G22-04
k2013-objects.tar.gz (29 UNSAT). For each affected original this script lists, from the missing deposit, the exact source
(cnf) and witness members that a recovery must bring back, as follows:
  checked sets   the original's checked answer sets (replay, timed, alternate), built exactly as in B25-07;
  required       for each set, the roles whose bytes are held by the missing deposit and by none of the other 44 files;
                 a recovery needs every required role of at least one set. The list gives, per role, the digest, every
                 member path in the missing deposit (aliases included) and the roles available elsewhere;
  bytes          unique uncompressed bytes by role, each digest counted once, plus the stored member sizes.
Verification against the intact deposits, in memory only (nothing is extracted to disk or written into Git):
  (1) each listed member read from the deposit hashes to its digest;
  (2) no listed digest is held by any of the other 44 files;
  (3) restoring only the listed digests to an otherwise omitted deposit completes a checked set for every affected
      original, and every other original's state is unchanged;
  (4) control: leaving out one required digest of one original leaves exactly that original without a checked set.
No producer, solver or checker is run.
Output: experiments/results/c25-03-largest-losses/recovery.json
Run from the repository root: python3 -m experiments.claude_c25_03_largest_losses
Written by Opus (Claude Opus 5.5) for todo.md task C25-03.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile

import experiments.claude_b25_03_replay_inventory as B03

R = Path('experiments/results')
OUT = R / 'c25-03-largest-losses'
LOSSES = {'cnf-opus-dec16-noon/paired-evidence.tar.gz': ('SAT', 37), 'g22-04-k2013-retention/k2013-objects.tar.gz': ('UNSAT', 29)}
PINS = {'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'b25-07-wider-omissions/omissions.json': 'fec6cbe284bd4fa5412bae7fcc186b06e75671330ad757213912ded57f83789a',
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
    name = {h: r['id'] for h, r in archive.items()}

    # the checked sets, as in B25-07
    dec23, extra, proofs = B03.follow()
    sets = defaultdict(lambda: defaultdict(set))
    for r in dec23 + extra + proofs:
        sets[r['source']][key({k: v['sha256'] for k, v in r['roles'].items()})].add('replay')
    for r in js('cnf-opus-dec23-evening-review/audit.json')['verified']:
        sets[r['hashes']['cnf']][key(r['hashes'])].add('timed')
    for a in js('cnf-opus-dec25-early-review/audit.json')['checked_alternatives']:
        sets[a['source']][key(a['checked']['hashes'])].add('alternate')
    assert len(sets) == 312

    index = js('i22-05-aggregate-index/index.json')['rows']
    files = sorted({B03.rel(loc.removesuffix(' (gzip)').split('!')[0]) for r in index for x in r['refs']
                    for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45
    holders = defaultdict(set)
    for f in files:
        if f in LOSSES:
            continue
        for _, b in B03.bodies_of(f):
            holders[sha256(b).hexdigest()].add(f)

    omissions = js('b25-07-wider-omissions/omissions.json')['originals']
    out, totals = {}, {}
    for dep, (verdict, n) in LOSSES.items():
        # the missing deposit's members, read straight from the intact file
        members, stored = defaultdict(list), {}
        with tarfile.open(R / dep) as t:
            for m in t:
                if m.isfile():
                    raw = t.extractfile(m).read()
                    body = gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
                    d = sha256(body).hexdigest()
                    members[d].append(m.name)
                    stored[m.name] = (len(raw), len(body), d)
        others = {d: fs - {dep} for d, fs in holders.items()}

        def available(k, restored):
            return all(others.get(d) or d in restored for _, d in k)

        affected = sorted((h for h in sets if dep in omissions.get(name[h], {}).get('every checked answer', [])), key=name.get)
        assert len(affected) == n and all(archive[h]['verdict'] == verdict for h in affected)
        assert all(not any(available(k, set()) for k in sets[h]) for h in affected)
        rows, need = [], {}
        for h in affected:
            options = []
            for k, kinds in sorted(sets[h].items()):
                req = [(role, d) for role, d in k if not others.get(d)]
                assert all(d in members for _, d in req)           # (1) via (2): the missing deposit holds each one
                options.append(dict(kinds=sorted(kinds),
                                    required=[dict(role=role, sha256=d, members=sorted(members[d]), bytes=stored[members[d][0]][1])
                                              for role, d in req],
                                    elsewhere=[dict(role=role, sha256=d, files=sorted(others[d])) for role, d in k if others.get(d)]))
            best = min(options, key=lambda o: (len(o['required']), sum(x['bytes'] for x in o['required'])))
            need[h] = {x['sha256']: x['role'] for x in best['required']}
            rows.append(dict(id=name[h], original=h, verdict=archive[h]['verdict'], checked_sets=len(options), options=options,
                             minimal=[dict(role=x['role'], sha256=x['sha256'], member=x['members'][0], aliases=x['members'][1:])
                                      for x in best['required']]))

        # (1) every listed member hashes to its digest (re-read)
        listed = {(x['sha256'], m) for r in rows for o in r['options'] for x in o['required'] for m in x['members']}
        with tarfile.open(R / dep) as t:
            for d, m in listed:
                raw = t.extractfile(m).read()
                assert sha256(gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw).hexdigest() == d
        # (2) none is held elsewhere
        assert not any(others.get(d) for d, _ in listed)
        # (3) restoring only the listed (minimal) digests completes every affected original; others unchanged
        restored = {d for v in need.values() for d in v}
        assert all(any(available(k, restored) for k in sets[h]) for h in affected)
        before = {h: any(available(k, set()) for k in ks) for h, ks in sets.items() if h not in affected}
        assert before == {h: any(available(k, restored) for k in ks) for h, ks in sets.items() if h not in affected}
        # (4) leave out one required digest of the first affected original
        h0 = affected[0]
        d0 = sorted(need[h0])[0]
        partial = restored - {d0}
        still = [name[h] for h in affected if not any(available(k, partial) for k in sets[h])]
        assert still == [name[h0]]

        by_role = defaultdict(lambda: dict(digests=0, bytes=0, members=0, stored_bytes=0))
        for d, role in {d: r for v in need.values() for d, r in v.items()}.items():
            s = by_role[role]
            s['digests'] += 1
            s['bytes'] += stored[members[d][0]][1]
            s['members'] += 1
            s['stored_bytes'] += stored[members[d][0]][0]
        all_listed = defaultdict(lambda: dict(digests=0, bytes=0, member_paths=0))
        for d, role in {(x['sha256']): x['role'] for r in rows for o in r['options'] for x in o['required']}.items():
            s = all_listed[role]
            s['digests'] += 1
            s['bytes'] += stored[members[d][0]][1]
            s['member_paths'] += len(members[d])
        totals[dep] = dict(
            verdict=verdict, originals=len(affected), deposit_members=len(stored),
            deposit_unique_digests=len(members), minimal_by_role=dict(sorted(by_role.items())),
            minimal_unique_bytes=sum(s['bytes'] for s in by_role.values()),
            all_required_by_role=dict(sorted(all_listed.items())),
            elsewhere_roles=sorted({(x['role'], f) for r in rows for o in r['options'] for x in o['elsewhere'] for f in x['files']}),
            sets_per_original=sorted({r['checked_sets'] for r in rows}),
            verified=dict(members_rehashed=len(listed), held_elsewhere=0, restore_completes=len(affected),
                          others_unchanged=len(before)),
            control=dict(id=name[h0], left_out=d0, role=need[h0][d0], originals_left_without_answer=still))
        out[dep] = rows

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'recovery.json').write_text(json.dumps(dict(summary=totals, originals=out), indent=1, sort_keys=True) + '\n')
    print(json.dumps(totals, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
