"""A25-05: the physical storage boundary of the 487 matched digests (U24-06), across every tracked deposit I22-05 names.
Inputs (read only, pinned): T24-02's table (the 252 matched positions, 560 role references, 487 digests); I22-05's index
(every deposit location of every role); U24-06's storage.json (the ten files it read and its copy counts); every one of
the 45 tracked deposit files I22-05 names, read in memory (each container member and each loose file hashed by content,
gzip members decompressed, recognised by their magic bytes rather than their names).
  boundary   the ten U24-06 files against the other 35 tracked deposit files that I22-05 names;
  copies     for each of the 487 digests, every stored copy found by content in the 45 files: in the ten, outside them,
             and whether I22-05 lists that copy; members whose name does not carry their digest are counted separately
             (a name-only search would miss them);
  kinds      repeated references (560 role references over 487 digests: no bytes stored), duplicate physical members
             (one digest stored as several members or files) and shared Git objects (several tracked paths with one
             blob, stored once by Git);
  intact     every one of the 45 files has the same sha256 and Git blob before and after the run; nothing is written
             outside the output directory.
No producer, solver or checker is run.
Output: experiments/results/a25-05-storage-boundary/boundary.json
Run from the repository root: python3 -m experiments.claude_a25_05_storage_boundary
Written by Opus (Claude Opus 5.5) for todo.md task A25-05.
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
OUT = R / 'a25-05-storage-boundary'
PINS = {'t24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'u24-06-storage/storage.json': 'b7427f9943ef641a2084a1c5c7c3d125376019f525000e8afff878ca4420a26d'}
PREFIX = 'experiments/results/'


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], (p, sha256(b).hexdigest())
    return json.loads(b)


def logical(b):
    """content digest: gzip streams (by magic bytes) are decompressed"""
    return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b


def blobs(paths):
    spec = ''.join(f'HEAD:{p}\n' for p in paths)
    out = subprocess.run(['git', 'cat-file', '--batch-check=%(objectname) %(objectsize)'], input=spec, capture_output=True,
                         text=True, check=True).stdout.split('\n')
    return {p: line.split()[0] for p, line in zip(paths, out)}


def read(path):
    """[(member, content digest, logical bytes)] for a container, or one entry for a loose file"""
    if path.endswith(('.tar.gz', '.tgz', '.tar')):
        out = []
        with tarfile.open(path) as t:
            for x in t.getmembers():
                if x.isfile():
                    lb = logical(t.extractfile(x).read())
                    out.append((x.name, sha256(lb).hexdigest(), len(lb)))
        return out
    lb = logical(Path(path).read_bytes())
    return [(None, sha256(lb).hexdigest(), len(lb))]


def main():
    table = [r for r in js('t24-02-positions-table/positions.json')['table'] if r['roles']]
    assert len(table) == 252
    refs = [(r['position'], role, d) for r in table for role, d in r['roles'].items()]
    digests = {d for _, _, d in refs}
    role_of = {d: role for _, role, d in refs}
    assert len(refs) == 560 and len(digests) == 487

    # every location I22-05 lists, for every role it indexes
    listed = defaultdict(set)          # digest -> {(file, member or None)}
    files = set()
    for row in js('i22-05-aggregate-index/index.json')['rows']:
        for x in row['refs']:
            for role, ls in x.get('deposits', {}).items():
                for l in ls:
                    l = l.replace(' (gzip)', '')
                    f, _, m = l.partition('!')
                    files.add(f)
                    listed[x['roles'][role]].add((f, m or None))
    files = sorted(files)
    tracked = subprocess.run(['git', 'ls-files', '--', *files], capture_output=True, text=True, check=True).stdout.split()
    assert sorted(tracked) == files and len(files) == 45
    u06 = js('u24-06-storage/storage.json')
    ten = sorted(PREFIX + k for k in u06['per_container'])
    assert len(ten) == 10 and set(ten) <= set(files)
    others = [f for f in files if f not in ten]

    before = {f: sha256(Path(f).read_bytes()).hexdigest() for f in files}
    blob = blobs(files)

    # every member of every file, by content
    copies = defaultdict(list)         # digest -> [(file, member)]
    size = {}
    per_file = {}
    content = defaultdict(set)         # (file, member) -> content digest, for the positive control
    for f in files:
        ms = read(f)
        for m, d, n in ms:
            content[(f, m)].add(d)
        hits = [(m, d) for m, d, n in ms if d in digests]
        for m, d, n in ms:
            if d in digests:
                copies[d].append((f, m))
                size.setdefault(d, n)
                assert size[d] == n
        per_file[f[len(PREFIX):]] = dict(group='U24-06 ten' if f in ten else 'other tracked deposit', members=len(ms),
                                         members_matching_487=len(hits),
                                         distinct_of_487=len({d for _, d in hits}),
                                         logical_bytes_matching=sum(size[d] for _, d in hits),
                                         blob=blob[f][:12])
    after = {f: sha256(Path(f).read_bytes()).hexdigest() for f in files}
    assert before == after
    assert set(copies) == digests                       # every matched digest is stored somewhere

    # the ten: U24-06's copy counts reproduced
    in_ten = {d: [c for c in v if c[0] in ten] for d, v in copies.items()}
    assert Counter(len(v) for v in in_ten.values()) == {2: 451, 1: 36}
    assert sum(size[d] * len(v) for d, v in in_ten.items()) == u06['stored']['logical_bytes_of_stored_copies']

    # copies outside the ten
    outside = {d: [c for c in v if c[0] not in ten] for d, v in copies.items()}
    extra = {d: v for d, v in outside.items() if v}
    by_file = Counter(f for v in extra.values() for f, _ in v)
    by_role = Counter(role_of[d] for d in extra)
    named = lambda d, f, m: d in (m or f)
    unnamed = [(d, f, m) for d, v in copies.items() for f, m in v if not named(d, f, m)]
    unlisted = [(d, f, m) for d, v in copies.items() for f, m in v
                if (f, m) not in listed.get(d, set()) and (f, None) not in listed.get(d, set())]

    # positive control: every location I22-05 lists in the other 35 files is found by this scan with its digest
    lo = [(d, f, m) for d, ls in listed.items() for f, m in ls if f in others]
    found = sum(d in content.get((f, m), ()) for d, f, m in lo)
    assert found == len(lo) > 0

    dup_members = {d: v for d, v in copies.items() if len(v) > 1}
    # shared Git objects among the 45 files
    by_blob = defaultdict(list)
    for f in files:
        by_blob[blob[f]].append(f[len(PREFIX):])
    shared = {b[:12]: v for b, v in by_blob.items() if len(v) > 1}

    out = dict(
        boundary=dict(files=45, u24_06_ten=[f[len(PREFIX):] for f in ten], other_tracked=[f[len(PREFIX):] for f in others],
                      all_tracked=True, all_unchanged=True),
        repeated_references=dict(references=560, digests=487, extra_references=560 - 487,
                                 note='a reference is a pointer in a record; it stores no bytes'),
        stored_copies=dict(
            in_the_ten=dict(Counter(f'{len(v)} copies' for v in in_ten.values())),
            outside_the_ten=dict(digests_with_extra_copies=len(extra), extra_copies=sum(len(v) for v in extra.values()),
                                 logical_bytes=sum(size[d] * len(v) for d, v in extra.items()),
                                 by_file={k[len(PREFIX):]: n for k, n in sorted(by_file.items())},
                                 by_role=dict(sorted(by_role.items()))),
            all_45=dict(Counter(f'{n} copies' for n in [len(v) for v in copies.values()])),
            logical_bytes_all_copies=sum(size[d] * len(v) for d, v in copies.items()),
            logical_bytes_distinct=sum(size.values())),
        duplicate_physical_members=dict(
            digests=len(dup_members), members=sum(len(v) for v in dup_members.values()),
            surplus_members=sum(len(v) - 1 for v in dup_members.values()),
            surplus_logical_bytes=sum(size[d] * (len(v) - 1) for d, v in dup_members.items()),
            within_one_file=sum(1 for v in dup_members.values() if len({f for f, _ in v}) < len(v))),
        shared_git_objects=dict(groups=len(shared), paths=shared,
                                note='Git stores one blob per distinct file content; members inside a container are not separate objects'),
        controls=dict(
            listed_locations_in_the_other_35_found_by_content=dict(listed=len(lo), found=found,
                                                                   digests=len({d for d, _, _ in lo})),
            copies_not_named_by_digest=dict(n=len(unnamed), examples=[dict(digest=d[:16], file=f[len(PREFIX):], member=m)
                                                                         for d, f, m in sorted(unnamed)[:10]],
                                            reading='a search by file name would miss these; content hashing finds them'),
            copies_not_listed_by_i22_05=dict(n=len(unlisted), by_file=dict(Counter(f[len(PREFIX):] for _, f, _ in unlisted)))),
        per_file=per_file,
        copies={d: sorted(f'{f[len(PREFIX):]}{"!" + m if m else ""}' for f, m in v) for d, v in sorted(copies.items())})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'boundary.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k not in ('copies', 'per_file')}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
