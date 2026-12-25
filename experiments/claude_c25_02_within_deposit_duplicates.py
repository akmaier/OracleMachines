"""C25-02: the replay digests that occur at several paths inside one deposit only (the morning review's 80).
Independent identification: every member of I22-05's 45 deposit files is read with this script's own tarfile reader
(gzip members decompressed, as the checkers read them) and hashed. A replay digest is one read by the Dec 24 noon replay
(B25-03's 714 reads, 694 digests). It is a within-deposit duplicate when all its copies are in one file and there are at
least two member paths. Roles, originals and the member each replay read are taken from B25-03.
The list must equal the morning review's duplicate_paths_in_one_deposit (80), and the totals 694 / 545 / 465 must hold.
Tabulated by deposit and role, with the member naming pattern, the members the replay reads and the unread aliases.
Controls (temporary copies only):
  (1) genuine second deposit: 02737's cnf is held by both D21-05 objects.tar.gz and E21-01 k20-22-y2018.tar.gz; it must be
      classed as a second-deposit copy, not as a within-deposit duplicate, and must survive the omission of either file;
  (2) a temporary copy of ripple-replays.tar.gz without one alias member: that digest must leave the list (79), and become
      a single copy;
  (3) a temporary copy of ripple-replays.tar.gz with one alias member's bytes changed: that digest must leave the list too,
      so the classification is by content, not by name.
No producer, solver or checker is run. No deposit is opened for writing.
Output: experiments/results/c25-02-within-deposit-duplicates/duplicates.json
Run from the repository root: python3 -m experiments.claude_c25_02_within_deposit_duplicates
Written by Opus (Claude Opus 5.5) for todo.md task C25-02.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'c25-02-within-deposit-duplicates'
PINS = {'b25-03-replay-inventory/inventory.json': '76eed5607d96f215fc3fbd45eb4460e54acae76fea8ebc142d3eb483fdf0e0b4',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111'}
RIPPLE = 'cnf-opus-dec16-review/ripple-replays.tar.gz'


def js(p):
    b = (R / p).read_bytes()
    assert PINS[p] is None or sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def scan(path):
    """[(member or None, sha256 of the (decompressed) bytes)] for one deposit file"""
    def h(b):
        return sha256(gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b).hexdigest()
    if path.name.endswith(('.tar.gz', '.tar', '.tgz')):
        with tarfile.open(path) as t:
            return [(m.name, h(t.extractfile(m).read())) for m in t if m.isfile()]
    return [(None, h(path.read_bytes()))]


def locate(files, override=None):
    """digest -> {deposit: [member paths]}; override maps a deposit to a temporary copy"""
    where = defaultdict(lambda: defaultdict(list))
    for f in files:
        for m, d in scan((override or {}).get(f, R / f)):
            where[d][f].append(m)
    return where


def classify(where, digests):
    within = sorted(d for d in digests if len(where[d]) == 1 and len(next(iter(where[d].values()))) > 1)
    several = sorted(d for d in digests if len(where[d]) > 1)
    return within, several


def pattern(member, ident):
    """the member name with the original's name or digest abstracted, e.g. s18__v7k22.model.json -> <s>__v7k22.model.json"""
    m = re.sub(r'^[0-9a-f]{64}', '<digest>', member)
    m = re.sub(r'^s\d+__', '<s>__', m)
    return m.replace(ident + '__', '<id>__')


def main():
    inventory = js('b25-03-replay-inventory/inventory.json')
    index = js('i22-05-aggregate-index/index.json')['rows']
    morning = js('cnf-opus-dec25-morning-review/audit.json')
    roles, ids, verdict, read = defaultdict(set), defaultdict(set), {}, defaultdict(set)
    n_reads = 0
    for r in inventory['rows']:
        for x in r['reads']:
            n_reads += 1
            roles[x['sha256']].add(x['role'])
            ids[x['sha256']].add(r['id'])
            verdict[r['id']] = r['verdict']
            read[x['sha256']].add((x['file'], x['member']))
    digests = set(roles)
    assert n_reads == 714 and len(digests) == 694

    files = sorted({str(Path(loc.removesuffix(' (gzip)').split('!')[0]).relative_to(R)) for r in index for x in r['refs']
                    for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45
    where = locate(files)
    assert all(where[d] for d in digests)
    several_paths = [d for d in digests if sum(map(len, where[d].values())) > 1]
    within, several = classify(where, digests)
    assert (len(several_paths), len(several), len(within)) == (545, 465, 80)
    assert within == morning['duplicate_paths_in_one_deposit']

    rows = []
    for d in within:
        (f, ms), = where[d].items()
        (i,) = ids[d]
        reads = sorted(m for g, m in read[d] if g == f)
        assert {g for g, _ in read[d]} == {f}
        rows.append(dict(sha256=d, deposit=f, role=sorted(roles[d]), id=i, verdict=verdict[i], members=sorted(ms),
                         read_by_replay=reads, unread_aliases=sorted(set(ms) - set(reads)),
                         patterns=sorted(pattern(m, i) for m in ms)))
    table = Counter((r['deposit'], '/'.join(r['role']), r['verdict'], len(r['members']), len(r['read_by_replay']),
                     ' + '.join(r['patterns'])) for r in rows)
    by_deposit_role = [dict(deposit=f, role=ro, verdict=v, digests=n, paths_each=k, read_by_replay_each=rd, members=p)
                       for (f, ro, v, k, rd, p), n in sorted(table.items())]
    cert = [r for r in rows if r['role'] == ['cert.json']]
    assert len(cert) == 1 and cert[0]['id'] == '02582' and len(cert[0]['members']) == 3

    # control 1: a genuine second deposit
    g = next(r for r in inventory['rows'] if r['id'] == '02737')
    gd = next(x['sha256'] for x in g['reads'] if x['role'] == 'cnf')
    gdeps = sorted(where[gd])
    assert gd in several and gd not in within
    assert gdeps == ['d21-05-y2018-deposit/objects.tar.gz', 'e21-01-timer-deposit/k20-22-y2018.tar.gz']
    assert all(set(where[gd]) - {f} for f in gdeps)

    # controls 2 and 3: temporary copies of the ripple container
    target = next(r for r in rows if r['deposit'] == RIPPLE)
    alias = target['members'][0]
    ripple_before = (R / RIPPLE).read_bytes()
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for kind in ('member removed', 'member bytes changed'):
            buf = io.BytesIO()
            with tarfile.open(R / RIPPLE) as src, tarfile.open(fileobj=buf, mode='w:gz') as dst:
                for m in src:
                    b = src.extractfile(m).read() if m.isfile() else None
                    if m.name == alias:
                        if kind == 'member removed':
                            continue
                        b = b + b'c changed\n'
                        m.size = len(b)
                    dst.addfile(m, io.BytesIO(b) if b is not None else None)
            copy = Path(tmp) / f'{len(results)}.tar.gz'
            copy.write_bytes(buf.getvalue())
            w = locate(files, {RIPPLE: copy})
            wi, _ = classify(w, digests)
            results[kind] = dict(within=len(wi), dropped=sorted(set(within) - set(wi)), added=sorted(set(wi) - set(within)),
                                 paths_left=sum(map(len, w[target['sha256']].values())))
            assert results[kind]['dropped'] == [target['sha256']] and not results[kind]['added']
            assert results[kind]['paths_left'] == 1
    assert (R / RIPPLE).read_bytes() == ripple_before

    summary = dict(
        replay_reads=n_reads, replay_digests=len(digests), at_several_paths=len(several_paths),
        in_several_deposits=len(several), within_one_deposit=len(within), equals_morning_review=True,
        by_deposit={f: n for f, n in sorted(Counter(r['deposit'] for r in rows).items())},
        by_role={k: n for k, n in sorted(Counter('/'.join(r['role']) for r in rows).items())},
        member_paths=sum(len(r['members']) for r in rows),
        unread_aliases=sum(len(r['unread_aliases']) for r in rows),
        originals=len({r['id'] for r in rows}),
        cert_02582=dict(sha256=cert[0]['sha256'], members=cert[0]['members'], read_by_replay=cert[0]['read_by_replay']),
        controls=dict(genuine_second_deposit=dict(id='02737', role='cnf', sha256=gd, deposits=gdeps,
                                                  classified='several deposits', survives_either_omission=True),
                      temporary_copy=dict(deposit=RIPPLE, alias=alias, **results)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'duplicates.json').write_text(json.dumps(dict(summary=summary, by_deposit_role=by_deposit_role, digests=rows),
                                                    indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, by_deposit_role=by_deposit_role), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
