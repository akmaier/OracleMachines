"""U24-06: do repeated file references save storage? The 252 matched timing positions.
Inputs (read only, pinned): T24-02's table (the 252 positions and their role digests); I22-05's index (each role's
stored locations); the tracked containers and loose files those locations name, read in memory; Git's object database
(blob size and on-disk size of each container / loose file at HEAD).
  logical     uncompressed bytes per role (cnf, model.json, cert.json, rup): summed over the 560 role references (with
              repetition) and over distinct digests (each byte string once); the bytes a digest-deduplicated store
              would hold;
  stored      every stored copy of those byte strings in the tracked containers: copies per digest, uncompressed
              member bytes, and the containers' share of members that are not among the 252;
  tracked     the containers' file sizes (gzip-compressed tar or gzip member as committed) and, for each, Git's blob size
              (git cat-file -s) and on-disk object size (%(objectsize:disk)): what Git compression adds;
  controls    in memory: (a) a duplicate reference (one position repeated) raises the with-repetition total by its bytes
              and leaves the distinct total unchanged; (b) a distinct file (one byte of one role changed) leaves the
              with-repetition total unchanged and raises the distinct total by that file's bytes;
  runtime     not measured here. Identical bytes in two positions say nothing about execution: each call ran and wrote
              its own file (T24-07); no execution saving is claimed.
No producer, solver or checker is run.
Output: experiments/results/u24-06-storage/storage.json
Run from the repository root: python3 -m experiments.claude_u24_06_storage
Written by Opus (Claude Opus 5.5) for todo.md task U24-06.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'u24-06-storage'
PINS = {'t24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        't24-07-digest-limits/limits.json': 'dc7409d3856f7302a79c1c88e9658862791b7aa233e2c023e332da01d49acb65'}
ROLES = ('cnf', 'model.json', 'cert.json', 'rup')


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def git_sizes(paths):
    spec = ''.join(f'HEAD:{p}\n' for p in paths)
    out = subprocess.run(['git', 'cat-file', '--batch-check=%(objectname) %(objectsize) %(objectsize:disk)'],
                         input=spec, capture_output=True, text=True, check=True).stdout.split('\n')
    res = {}
    for p, line in zip(paths, out):
        oid, size, disk = line.split()
        res[p] = dict(blob=oid[:12], blob_bytes=int(size), on_disk_bytes=int(disk))
    return res


def main():
    table = [r for r in js('t24-02-positions-table/positions.json')['table'] if r['roles']]
    assert len(table) == 252
    index = js('i22-05-aggregate-index/index.json')['rows']

    # every stored location of every role
    locs = defaultdict(set)
    refs = []
    for r in table:
        i, j = map(int, re.fullmatch(r'\$\.rows\[(\d+)\]\.refs\[(\d+)\]', r['index_ref']).groups())
        ref = index[i]['refs'][j]
        assert ref['roles'] == r['roles']
        for role, d in r['roles'].items():
            refs.append((r['position'], role, d))
            locs[d] |= set(ref['deposits'][role])
    assert len(refs) == 560

    # read containers once; every member's digest and uncompressed size
    containers = sorted({l.split('!')[0] for ls in locs.values() for l in ls if '!' in l})
    loose = sorted({l for ls in locs.values() for l in ls if '!' not in l})
    members = {}          # container -> {member: (digest, logical bytes, stored member bytes)}
    for c in containers:
        m = {}
        with tarfile.open(c) as t:
            for x in t.getmembers():
                if not x.isfile():
                    continue
                b = t.extractfile(x).read()
                lb = gzip.decompress(b) if x.name.endswith('.gz') else b
                m[x.name] = (sha256(lb).hexdigest(), len(lb), len(b))
        members[c] = m
    size = {}
    stored = defaultdict(list)
    for d, ls in locs.items():
        for l in sorted(ls):
            if '!' in l:
                c, name = l.split('!')
                dd, lb, sb = members[c][name]
            else:
                b = Path(l).read_bytes()
                lbytes = gzip.decompress(b) if l.endswith('.gz') else b
                dd, lb, sb = sha256(lbytes).hexdigest(), len(lbytes), len(b)
            assert dd == d, l
            size.setdefault(d, lb)
            assert size[d] == lb
            stored[d].append(dict(location=l.split('experiments/results/')[1], member_bytes=sb))

    # logical totals
    role_of = defaultdict(set)
    for _, role, d in refs:
        role_of[d].add(role)
    assert all(len(v) == 1 for v in role_of.values())

    def totals(rs):
        with_rep = Counter()
        distinct = defaultdict(set)
        for _, role, d in rs:
            with_rep[role] += size[d]
            distinct[role].add(d)
        dist = {role: sum(size[d] for d in ds) for role, ds in distinct.items()}
        return dict(references={k: sum(1 for x in rs if x[1] == k) for k in ROLES},
                    distinct_files={k: len(distinct[k]) for k in ROLES},
                    bytes_with_repetition={k: with_rep[k] for k in ROLES},
                    bytes_distinct={k: dist.get(k, 0) for k in ROLES},
                    all_with_repetition=sum(with_rep.values()), all_distinct=sum(dist.values()))
    logical = totals(refs)
    logical['saved_by_dedup'] = logical['all_with_repetition'] - logical['all_distinct']
    logical['saved_by_role'] = {k: logical['bytes_with_repetition'][k] - logical['bytes_distinct'][k] for k in ROLES}
    # which repetitions: the T24-07 shared sets and cnf repeats on the same original
    rep = Counter(d for _, _, d in refs)
    repeated = {d: n for d, n in rep.items() if n > 1}

    # stored copies
    copies = Counter(len(v) for v in stored.values())
    stored_total = sum(x['member_bytes'] for v in stored.values() for x in v)
    logical_copies = sum(size[d] * len(v) for d, v in stored.items())
    per_container = {}
    for c in containers:
        ck = c.split('experiments/results/')[1]
        mine = {x['location'].split('!')[1] for v in stored.values() for x in v if x['location'].split('!')[0] == ck}
        allm = members[c]
        per_container[c.split('experiments/results/')[1]] = dict(
            members=len(allm), members_among_252=len(mine),
            logical_bytes_all=sum(v[1] for v in allm.values()),
            logical_bytes_among_252=sum(allm[n][1] for n in mine),
            file_bytes=Path(c).stat().st_size)
    for l in loose:
        b = Path(l).read_bytes()
        n = len(gzip.decompress(b)) if l.endswith('.gz') else len(b)
        per_container[l.split('experiments/results/')[1]] = dict(members=1, members_among_252=1, logical_bytes_all=n,
                                                                logical_bytes_among_252=n, file_bytes=len(b))
    gs = git_sizes([*containers, *loose])
    host = {}
    for p, g in gs.items():
        k = p.split('experiments/results/')[1]
        per_container[k].update(blob=g['blob'], blob_bytes=g['blob_bytes'])
        host[k] = g['on_disk_bytes']
        assert g['blob_bytes'] == per_container[k]['file_bytes']
    tracked = dict(
        containers=len(containers), loose_files=len(loose),
        file_bytes=sum(v['file_bytes'] for v in per_container.values()),
        git_blob_bytes=sum(v['blob_bytes'] for v in per_container.values()),
        git_on_disk_bytes='host-dependent (packing); written to git_objects.json, not here',
        logical_bytes_in_these_files=sum(v['logical_bytes_all'] for v in per_container.values()),
        logical_bytes_of_the_252_files_stored=logical_copies,
        note='containers also hold members outside the 252 positions; a gzip stream has no per-member compressed size')

    # controls
    pos0 = [x for x in refs if x[0] == table[0]['position']]
    dup = totals(refs + pos0)
    ctl_dup = dict(added_references=len(pos0), with_repetition_delta=dup['all_with_repetition'] - logical['all_with_repetition'],
                   distinct_delta=dup['all_distinct'] - logical['all_distinct'],
                   expected_with_repetition_delta=sum(size[d] for _, _, d in pos0))
    assert ctl_dup['with_repetition_delta'] == ctl_dup['expected_with_repetition_delta'] and ctl_dup['distinct_delta'] == 0
    # distinct file: change one byte of the first position's witness, in memory
    p0, role0, d0 = next(x for x in pos0 if x[1] != 'cnf')
    l0 = sorted(locs[d0])[0]
    if '!' in l0:
        c0, n0 = l0.split('!')
        with tarfile.open(c0) as t:
            b = t.extractfile(n0).read()
    else:
        n0, b = l0, Path(l0).read_bytes()
    b = gzip.decompress(b) if n0.endswith('.gz') else b
    assert sha256(b).hexdigest() == d0
    changed = bytes([b[0] ^ 1]) + b[1:]
    d1 = sha256(changed).hexdigest()
    size[d1] = len(changed)
    mod = [(p, r, d1 if (p, r) == (p0, role0) else d) for p, r, d in refs]
    dist = totals(mod)
    # the original bytes are still referenced elsewhere only if the digest repeats
    still = rep[d0] > 1
    ctl_dist = dict(position=p0, role=role0, old=d0[:16], new=d1[:16], old_still_referenced=still,
                    with_repetition_delta=dist['all_with_repetition'] - logical['all_with_repetition'],
                    distinct_delta=dist['all_distinct'] - logical['all_distinct'], file_bytes=len(changed))
    assert ctl_dist['with_repetition_delta'] == 0
    assert ctl_dist['distinct_delta'] == (len(changed) if still else 0)
    del size[d1]

    # cross-check with T24-07: 220 complete file sets
    t07 = js('t24-07-digest-limits/limits.json')['summary']['multiplicities']['complete file set']
    assert t07['groups'] == 220
    sets = Counter(tuple(sorted(r['roles'].items())) for r in table)
    assert len(sets) == 220
    set_bytes_rep = sum(sum(size[d] for d in r['roles'].values()) for r in table)
    set_bytes_one = sum(sum(size[d] for _, d in s) for s in sets)
    assert set_bytes_rep == logical['all_with_repetition']

    out = dict(
        logical=logical, repeated_digests=dict(n=len(repeated), references=sum(repeated.values()),
                                               by_role=dict(Counter(next(iter(role_of[d])) for d in repeated))),
        file_sets=dict(sets=len(sets), bytes_one_per_set=set_bytes_one, bytes_per_position=set_bytes_rep,
                       saved_one_per_set=set_bytes_rep - set_bytes_one),
        stored=dict(distinct_digests=len(stored), copies_per_digest=dict(sorted(copies.items())),
                    stored_member_bytes=stored_total, logical_bytes_of_stored_copies=logical_copies),
        tracked=tracked, per_container=dict(sorted(per_container.items())),
        controls=dict(duplicate_reference=ctl_dup, distinct_file=ctl_dist),
        runtime='not measured; identical bytes in two positions are separate per-call files (T24-07): no execution saving is claimed')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'storage.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    # Git's on-disk object sizes depend on how this clone is packed; kept apart so storage.json stays reproducible
    (OUT / 'git_objects.json').write_text(json.dumps(dict(
        note='git cat-file %(objectsize:disk) at HEAD on the host that ran this script; changes with git gc / repack',
        on_disk_bytes=dict(sorted(host.items())), total=sum(host.values()),
        blob_bytes_total=sum(v['blob_bytes'] for v in per_container.values())), indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'per_container'}, indent=1, sort_keys=True))
    print(json.dumps(out['per_container'], indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
