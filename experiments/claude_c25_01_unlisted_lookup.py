"""C25-01: a separate lookup table for the replay reads that I22-05 does not list.
B25-03 found 25 reads by the Dec 24 noon replay at members of the Dec 14 container that I22-05 does not index: 14 distinct
(original, role, member path) keys with 11 distinct digests, on six originals (02185, 02387, 02389, 02403, 02405, 02582).
This script writes a lookup table keyed by (original digest, role, member path). Each row gives the container, its sha256
and git blob, the member's size and sha256, the replay reads that use it (part, verifier), and every alias:
  in-container  other members of the same container with identical bytes;
  elsewhere     members or files among I22-05's 45 deposit files with identical bytes (read by content).
Verification: every row is re-read straight from the deposited container with tarfile (not through B25-03's reader) and
its bytes must hash to the stated digest; the container must be the tracked blob at HEAD; I22-05's index is pinned and
must be unchanged since this task's base.
Controls, in memory or in a temporary copy only:
  (1) wrong member: each key is looked up with the member path of the next original's same-role key (cyclic shift; for the
      single cert.json key, the same original's cnf member); every one must be rejected by its digest;
  (2) tampered copy: a temporary copy of the container with one byte of 02387__v7k.model.json changed; exactly that row
      must be rejected and the other 13 accepted;
  (3) absent member: a key looked up in a different deposit that lacks the member must be unavailable, not accepted.
No producer, solver or checker is run.
Output: experiments/results/c25-01-unlisted-lookup/lookup.json and lookup.csv
Run from the repository root: python3 -m experiments.claude_c25_01_unlisted_lookup
Written by Opus (Claude Opus 5.5) for todo.md task C25-01.
"""
from collections import defaultdict
import csv
from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

import experiments.claude_b25_03_replay_inventory as B03

R = Path('experiments/results')
OUT = R / 'c25-01-unlisted-lookup'
BASE = '9a92a6948'
CONTAINER = 'cnf-opus-dec14-review/source-witnesses.tar.gz'
PINS = {'b25-03-replay-inventory/inventory.json': '76eed5607d96f215fc3fbd45eb4460e54acae76fea8ebc142d3eb483fdf0e0b4',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        CONTAINER: '3557cdfe7bb5c4e2ad22ea869e91283f1aeeba4d048a40c4ed45bdb8a8d76504'}


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, check=True).stdout


def members(path):
    """member name -> bytes, read directly with tarfile"""
    with tarfile.open(path) as t:
        return {m.name: t.extractfile(m).read() for m in t if m.isfile()}


def check(table, path):
    """re-read every row from the container at path; accepted / rejected (wrong bytes) / unavailable (no such member)"""
    try:
        got = members(path)
    except (OSError, tarfile.TarError):
        got = {}
    out = []
    for r in table:
        b = got.get(r['member'])
        out.append('unavailable' if b is None else 'accepted' if sha256(b).hexdigest() == r['sha256'] else 'rejected')
    return out


def main():
    inventory = js('b25-03-replay-inventory/inventory.json')
    index = js('i22-05-aggregate-index/index.json')
    archive = {r['source']: r for r in js('u24-08-archive-table/archive_table.json')['rows']}
    assert not git('diff', '--name-only', BASE, '--', str(R / 'i22-05-aggregate-index')), 'I22-05 changed'

    # the container is the tracked blob at HEAD
    cpath = R / CONTAINER
    cbytes = cpath.read_bytes()
    blob = sha1(b'blob %d\0' % len(cbytes) + cbytes).hexdigest()
    assert git('rev-parse', f'HEAD:{cpath}').decode().strip() == blob
    assert sha256(cbytes).hexdigest() == PINS[CONTAINER]

    # the 25 reads and their 14 keys
    reads = defaultdict(list)
    for r in inventory['rows']:
        for x in r['reads']:
            if x['where'] != 'I22-05 path':
                assert x['file'] == CONTAINER and not x['digest_in_i22_05_refs']
                reads[(r['source'], x['role'], x['member'])].append(dict(part=x['part'], verifier=x['verifier'], id=r['id']))
    assert sum(map(len, reads.values())) == 25 and len(reads) == 14
    stated = {(d['id'], d['role'], d['member'], d['sha256']) for d in inventory['summary']['unindexed']['roles']}

    # aliases: every member of the 45 files, by content
    files = sorted({B03.rel(loc.removesuffix(' (gzip)').split('!')[0]) for r in index['rows'] for x in r['refs']
                    for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45 and CONTAINER in files
    holders = defaultdict(list)
    for f in files:
        for m, b in B03.bodies_of(f):
            holders[sha256(b).hexdigest()].append(f if m is None else f'{f}!{m}')
    indexed_digests = {d for r in index['rows'] for x in r['refs'] for d in x.get('roles', {}).values()}

    got = members(cpath)
    table = []
    for (src, role, member), rs in sorted(reads.items(), key=lambda kv: (archive[kv[0][0]]['id'], kv[0][1], kv[0][2])):
        b = got[member]
        d = sha256(b).hexdigest()
        oid = archive[src]['id']
        assert (oid, role, member, d) in stated
        same = sorted(holders[d])
        table.append(dict(
            original=src, id=oid, verdict=archive[src]['verdict'], role=role, member=member,
            container=str(cpath), container_sha256=PINS[CONTAINER], container_git_blob=blob,
            sha256=d, size=len(b), gzip_member=b.startswith(b'\x1f\x8b'),
            role_matches_member_suffix=member.endswith('.' + role) or (role == 'cnf' and member.endswith('.cnf')),
            replay_reads=sorted((x['part'], x['verifier']) for x in rs),
            aliases_in_container=[p.split('!', 1)[1] for p in same if p.startswith(CONTAINER + '!') and p.split('!', 1)[1] != member],
            aliases_elsewhere=[p for p in same if not p.startswith(CONTAINER + '!')],
            digest_in_i22_05=d in indexed_digests))
    assert len({r['sha256'] for r in table}) == 11 and len({r['id'] for r in table}) == 6
    assert all(r['role_matches_member_suffix'] for r in table)

    # verification: every byte against the deposited container
    verdicts = check(table, cpath)
    assert verdicts == ['accepted'] * 14

    # control 1: wrong member (next original's same-role member)
    wrong = []
    for role in sorted({r['role'] for r in table}):
        rows = [r for r in table if r['role'] == role]
        ids = sorted({r['id'] for r in rows})
        for r in rows:
            if len(ids) < 2:
                other = next(m for m in sorted(got) if m.startswith(r['id']) and m != r['member'] and got[m] != got[r['member']])   # same original, other role
            else:
                nid = ids[(ids.index(r['id']) + 1) % len(ids)]
                other = next(x['member'] for x in rows if x['id'] == nid)
            v = check([dict(r, member=other)], cpath)[0]
            wrong.append(dict(id=r['id'], role=role, member=r['member'], looked_up_as=other, result=v))
    assert all(x['result'] == 'rejected' for x in wrong) and len(wrong) == 14

    # control 2: one byte changed in a temporary copy of the container
    target = '02387__v7k.model.json'
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / 'source-witnesses.tar.gz'
        buf = io.BytesIO()
        with tarfile.open(cpath) as src, tarfile.open(fileobj=buf, mode='w:gz') as dst:
            for m in src:
                b = src.extractfile(m).read() if m.isfile() else None
                if m.name == target:
                    b = b.replace(b'true', b'fals', 1) if b'true' in b else b[:-1] + bytes([b[-1] ^ 1])
                    m.size = len(b)
                dst.addfile(m, io.BytesIO(b) if b is not None else None)
        copy.write_bytes(buf.getvalue())
        tampered = check(table, copy)
    assert [r['member'] for r, v in zip(table, tampered) if v != 'accepted'] == [target]
    assert tampered[[r['member'] for r in table].index(target)] == 'rejected'

    # control 3: absent member (looked up in a different deposit)
    absent = check(table, R / 'd21-01-deposit/objects.tar.gz')
    assert absent == ['unavailable'] * 14
    assert cpath.read_bytes() == cbytes      # the deposit is unchanged

    summary = dict(
        keys=len(table), reads=25, digests=len({r['sha256'] for r in table}), originals=sorted({r['id'] for r in table}),
        by_role={k: sum(r['role'] == k for r in table) for k in sorted({r['role'] for r in table})},
        container=str(cpath), container_sha256=PINS[CONTAINER], container_git_blob=blob,
        verified=dict(accepted=verdicts.count('accepted'), rejected=0, unavailable=0),
        aliases=dict(keys_with_in_container_alias=sum(bool(r['aliases_in_container']) for r in table),
                     keys_with_alias_elsewhere=sum(bool(r['aliases_elsewhere']) for r in table)),
        digests_in_i22_05=sum(r['digest_in_i22_05'] for r in table), i22_05_unchanged_since=BASE,
        controls=dict(wrong_member=dict(n=len(wrong), rejected=sum(x['result'] == 'rejected' for x in wrong)),
                      tampered_copy=dict(member=target, rejected=[r['member'] for r, v in zip(table, tampered) if v == 'rejected'],
                                         accepted=tampered.count('accepted')),
                      absent_member=dict(container='d21-01-deposit/objects.tar.gz', unavailable=absent.count('unavailable'))))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'lookup.json').write_text(json.dumps(dict(summary=summary, lookup=table, wrong_member_control=wrong),
                                                indent=1, sort_keys=True) + '\n')
    cols = ['original', 'id', 'verdict', 'role', 'member', 'container', 'sha256', 'size', 'aliases_in_container', 'aliases_elsewhere']
    with open(OUT / 'lookup.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(cols)
        for r in table:
            w.writerow([';'.join(r[c]) if isinstance(r[c], list) else r[c] for c in cols])
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
