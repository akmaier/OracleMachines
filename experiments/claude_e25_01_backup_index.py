"""E25-01: a compact, separate index of the two-file backup option.
The option is the 41 deposits of the C25-08 replay export plus D21-05 (y2018 objects) and G22-11 (AJ5 bundles),
43 deposit files in all. This script writes, next to the unchanged D25-02 lists:
  deposits.tsv  one row per deposit: path, group (export / backup), bytes, sha256, git blob, members, distinct digests;
  members.tsv   one row per file member of those deposits: deposit, member path (`-` for a loose file), stored bytes,
                stored sha256, content sha256 (after gunzip when stored gzip), and its use by the checked sets:
                `selected:<roles>` (read by the C25-07 manifest set), `alternate:<roles>` (only by another accepted set
                of the Dec 25 morning review) or `-`;
  support.tsv   the 103 files of D25-02's recovery list, each with its pins and one class: payload deposit (in the
                option, or outside it), manifest, receipt, companion, checker, comparison record, timing record or
                script; then the nine git history references (rev:path and blob) that the timing part reads.
The 103-file list itself is only read: its digest is pinned and every row of support.tsv must equal its D25-02 pin.
Reproduction from the index alone: members.tsv is read back, and with the manifest's selected sets and the morning
review's accepted sets it must give the afternoon review's row for the two added deposits (204 / 207 survivors,
worst 37, 118 loss pairs) and the export's row (2 / 4, worst 200). The two extra loss pairs against the 45-file
archive (116) are recounted from the morning review's content.
Verification: every deposit is re-read and compared with the index (bytes, sha256, members). Controls on temporary
copies: a deposit with one byte changed, and a tar copy with one member dropped, are both reported against the index.
No producer, solver or checker is run, and nothing outside this task's output directory is written.
Outputs: experiments/results/e25-01-backup-index/{deposits.tsv, members.tsv, support.tsv, index.json}
Run from the repository root: python3 -m experiments.claude_e25_01_backup_index
Written by Opus (Claude Opus 5.5) for todo.md task E25-01.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'e25-01-backup-index'
PINS = {'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44',
        'd25-02-recovery-export/recovery_files.txt': '334c94622b0d33a129aba92c97b2e6d2bf3480b43284833e25737174b5d5913d',
        'd25-02-recovery-export/replay_files.txt': 'd8afe0f705260adda3147aa60aa35198b822721f713b7ebea309f3b9b9907c81',
        'cnf-opus-dec25-afternoon-review/audit.json':
            '03e152615a90db92f6a9176d17f4b9a652a1a5f265359df189d110381e7061ca'}
BACKUP = ['d21-05-y2018-deposit/objects.tar.gz', 'g22-11-aj5-replication/bundles.tar.gz']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def scan(path):
    """(member, stored bytes) per file member; a loose file is one member named None."""
    if path.name.endswith(('.tar.gz', '.tar', '.tgz')):
        with tarfile.open(path, 'r|*') as t:
            for item in t:
                if item.isfile():
                    yield item.name, t.extractfile(item).read()
    else:
        yield None, path.read_bytes()


def content(data):
    return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data


def tsv(path, header, rows):
    lines = ['\t'.join(header)] + ['\t'.join(str(x) for x in r) for r in rows]
    path.write_text('\n'.join(lines) + '\n')


def read_tsv(path):
    head, *body = path.read_text().splitlines()
    keys = head.split('\t')
    return [dict(zip(keys, line.split('\t'))) for line in body]


def losses(copies, files, sets):
    """per original: survives every single omission; loss pairs (file, original) as in the afternoon review"""
    keep, pairs = set(), Counter()
    for h, keys in sets.items():
        sole = []
        for key in keys:
            holders = [copies.get(d, set()) & files for _, d in key]
            if all(holders):
                sole.append({next(iter(s)) for s in holders if len(s) == 1})
        assert sole, h
        critical = set.intersection(*sole)
        pairs.update(critical)
        if not critical:
            keep.add(h)
    return keep, pairs


def check(directory, deposits, members):
    """compare deposit files under directory with the index; return the differences"""
    by_dep = defaultdict(dict)
    for m in members:
        by_dep[m['deposit']][m['member']] = m
    diff = []
    for d in deposits:
        p = directory / d['path']
        if not p.exists():
            diff.append([d['path'], 'missing file'])
            continue
        b = p.read_bytes()
        if len(b) != int(d['bytes']) or sha256(b).hexdigest() != d['sha256']:
            diff.append([d['path'], 'file size or sha256 differs from the index'])
        seen = {}
        for name, data in scan(p):
            seen[name or '-'] = data
        want = by_dep[d['path']]
        for name in sorted(want.keys() - seen.keys()):
            diff.append([d['path'], f'member absent: {name}'])
        for name in sorted(seen.keys() - want.keys()):
            diff.append([d['path'], f'member not in the index: {name}'])
        for name in sorted(want.keys() & seen.keys()):
            data = seen[name]
            if len(data) != int(want[name]['stored_bytes']) or sha256(data).hexdigest() != want[name]['stored_sha256']:
                diff.append([d['path'], f'member differs: {name}'])
    return diff


def main():
    stream = io.StringIO()
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with redirect_stdout(stream):
        morning = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    manifest = json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']
    rec = json.loads(pinned('d25-02-recovery-export/recovery_export.json'))
    recovery = pinned('d25-02-recovery-export/recovery_files.txt').decode().split()
    replay = set(pinned('d25-02-recovery-export/replay_files.txt').decode().split())
    afternoon = json.loads(pinned('cnf-opus-dec25-afternoon-review/audit.json'))
    assert len(recovery) == len(set(recovery)) == 103 and len(replay) == 59 and replay < set(recovery)

    ident = {e['source']: e['id'] for e in manifest}
    selected = {e['source']: {tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))} for e in manifest}
    accepted = {h: set(v) for h, v in morning['answers'].items()}
    assert selected.keys() == accepted.keys() and len(selected) == 312
    export = sorted({str(Path(x['deposit']).relative_to(R)) for e in manifest for x in e['set']['roles'].values()})
    archive = {str(p.relative_to(R)) for p in morning['paths']}
    option = export + BACKUP
    assert len(export) == 41 and set(option) < archive and len(option) == 43

    # role use per content digest
    use_sel, use_alt = defaultdict(set), defaultdict(set)
    for h in selected:
        for key in selected[h]:
            for role, d in key:
                use_sel[d].add(role)
        for key in accepted[h] - selected[h]:
            for role, d in key:
                use_alt[d].add(role)

    blobs = dict((line.split('\t')[1], line.split()[1]) for line in subprocess.run(
        ['git', 'ls-files', '-s', '--', *[str(R / f) for f in option]],
        capture_output=True, text=True, check=True).stdout.splitlines())
    deposit_rows, member_rows = [], []
    for f in option:
        p = R / f
        b = p.read_bytes()
        items = list(scan(p))
        digests = set()
        for name, data in items:
            c = sha256(content(data)).hexdigest()
            digests.add(c)
            if c in use_sel:
                use = 'selected:' + ','.join(sorted(use_sel[c]))
            elif c in use_alt:
                use = 'alternate:' + ','.join(sorted(use_alt[c]))
            else:
                use = '-'
            member_rows.append([str(p), name or '-', len(data), sha256(data).hexdigest(), c, use])
        assert digests == {d for d, fs in morning['copies'].items() if f in fs}, f
        deposit_rows.append([str(p), 'export' if f in export else 'backup', len(b), sha256(b).hexdigest(),
                             blobs[str(p)], len(items), len(digests)])
    names = Counter((r[0], r[1]) for r in member_rows)
    assert max(names.values()) == 1

    # the 103 files: payload versus what reproduces the comparison
    pins = {p['path']: p for p in rec['pins']}
    assert set(pins) == set(recovery)
    deposits45 = {str(R / f) for f in archive}
    manifest_file = str(R / 'c25-07-portable-manifest/manifest.json')
    companions = {e['companion']['file'] for e in manifest}

    def klass(path):
        reason = pins[path]['reason']
        if path in deposits45:
            return 'payload: deposit in the option' if str(Path(path).relative_to(R)) in option else \
                'payload: deposit outside the option'
        if path == manifest_file:
            return 'manifest'
        if path in companions:
            return 'companion'
        if reason == 'replay export':
            return 'checker' if path.endswith('.py') else 'receipt'
        return {'read by the archive comparison': 'comparison record',
                'read only by the noon audit (timing part)': 'timing record',
                'export script': 'script'}[reason]

    support_rows = [[p, klass(p), pins[p]['bytes'], pins[p]['sha256'], pins[p]['git_blob'], pins[p]['reason']]
                    for p in recovery]
    for r in rec['history_references']:
        support_rows.append([f"{r['rev']}:{r['path']}", 'history reference', '-', '-', r['blob'],
                             'git show by the noon audit (timing part)'])
    classes = Counter(r[1] for r in support_rows)
    assert classes['receipt'] == 4 and classes['checker'] == 12 and classes['payload: deposit in the option'] == 43
    for p in recovery:
        data = Path(p).read_bytes()
        assert len(data) == pins[p]['bytes'] and sha256(data).hexdigest() == pins[p]['sha256'], p
    for r in rec['history_references']:
        blob = subprocess.run(['git', 'rev-parse', f"{r['commit']}:{r['path']}"],
                              capture_output=True, text=True, check=True).stdout.strip()
        assert blob == r['blob'], r

    OUT.mkdir(parents=True, exist_ok=True)
    tsv(OUT / 'deposits.tsv', ['path', 'group', 'bytes', 'sha256', 'git_blob', 'members', 'distinct_digests'],
        deposit_rows)
    tsv(OUT / 'members.tsv', ['deposit', 'member', 'stored_bytes', 'stored_sha256', 'content_sha256', 'use'],
        member_rows)
    tsv(OUT / 'support.tsv', ['path', 'class', 'bytes', 'sha256', 'git_blob', 'd25_02_reason'], support_rows)
    assert (OUT / 'support.tsv').read_text().count('\n') == 1 + 103 + 9

    # reproduction from the written index alone
    deposits = read_tsv(OUT / 'deposits.tsv')
    members = read_tsv(OUT / 'members.tsv')
    copies = defaultdict(set)
    for m in members:
        copies[m['content_sha256']].add(m['deposit'])
    files43 = {d['path'] for d in deposits}
    files41 = {d['path'] for d in deposits if d['group'] == 'export'}
    rows = {tuple(r['added']): r for r in afternoon['comparisons']}
    repro = {}
    for label, files, added in (('export', files41, ()), ('option', files43, tuple(sorted(BACKUP)))):
        ref = rows[added]
        got = {}
        for kind, sets in (('selected', selected), ('any_checked', accepted)):
            keep, pairs = losses(copies, files, sets)
            c = Counter(morning['archive'][h]['verdict'] for h in keep)
            got[kind] = dict(surviving=dict(SAT=c['SAT'], UNSAT=c['UNSAT'], n=len(keep)),
                             worst=max(pairs.values()), loss_pairs=sum(pairs.values()))
            assert got[kind] == ref[kind], (label, kind, got[kind], ref[kind])
        repro[label] = got
    assert repro['option']['any_checked']['loss_pairs'] == 118 and repro['option']['any_checked']['worst'] == 37
    full = {d: {str(R / f) for f in fs} for d, fs in morning['copies'].items()}
    _, pairs43 = losses(full, files43, accepted)
    _, pairs45 = losses(full, {str(R / f) for f in archive}, accepted)
    assert sum(pairs45.values()) == 116 and sum(pairs43.values()) == 118
    extra = {f: n - pairs45[f] for f, n in pairs43.items() if n > pairs45[f]}
    assert {str(Path(k).relative_to(R)): v for k, v in extra.items()} == afternoon['two_deposit_extra_losses']

    # verification against the repository, and controls on temporary copies
    assert check(Path('.'), deposits, members) == []
    controls = {}
    tmp = Path(tempfile.mkdtemp(prefix='e25-01-'))
    try:
        loose = next(d for d in deposits if not d['path'].endswith(('.tar.gz', '.tar', '.tgz')))
        tar = next(d for d in deposits if d['path'] == str(R / BACKUP[1]))
        for d in (loose, tar):
            q = tmp / d['path']
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(d['path'], q)
        q = tmp / loose['path']
        b = bytearray(q.read_bytes())
        b[len(b) // 2] ^= 1
        q.write_bytes(bytes(b))
        drop = next(m['member'] for m in members if m['deposit'] == tar['path'] and m['use'].startswith('selected'))
        q = tmp / tar['path']
        src = tmp / 'source.tar.gz'
        q.rename(src)
        with tarfile.open(src, 'r|*') as s, tarfile.open(q, 'w:gz') as t:
            for item in s:
                data = s.extractfile(item).read() if item.isfile() else None
                if item.name != drop:
                    t.addfile(item, io.BytesIO(data) if data is not None else None)
        src.unlink()
        got = check(tmp, [loose, tar], members)
        assert [loose['path'], 'file size or sha256 differs from the index'] in got
        assert [tar['path'], 'file size or sha256 differs from the index'] in got
        assert [tar['path'], f'member absent: {drop}'] in got
        assert all(x[1].startswith('member differs') for x in got if x[0] == loose['path'] and
                   x[1] != 'file size or sha256 differs from the index')
        controls = dict(changed_byte=dict(deposit=loose['path'], reported=sorted(x[1] for x in got if x[0] == loose['path'])),
                        dropped_member=dict(deposit=tar['path'], member=drop,
                                            reported=sorted(x[1] for x in got if x[0] == tar['path'])))
    finally:
        shutil.rmtree(tmp)

    use = Counter(m['use'].split(':')[0] for m in members)
    group = defaultdict(lambda: dict(files=0, bytes=0, members=0))
    for d in deposits:
        g = group[d['group']]
        g['files'] += 1
        g['bytes'] += int(d['bytes'])
        g['members'] += int(d['members'])
    result = dict(
        task='E25-01',
        inputs={p: sha256((R / p).read_bytes()).hexdigest() for p in PINS},
        index={f: dict(sha256=sha256((OUT / f).read_bytes()).hexdigest(), rows=(OUT / f).read_text().count('\n') - 1)
               for f in ('deposits.tsv', 'members.tsv', 'support.tsv')},
        option=dict(deposits=len(deposits), by_group=dict(group), bytes=sum(int(d['bytes']) for d in deposits),
                    distinct_content_digests=len(copies), members_by_use=dict(use),
                    selected_digests_held=len({d for d in use_sel if d in copies}),
                    selected_digests=len(use_sel)),
        support_classes=dict(sorted(classes.items())),
        recovery_list=dict(files=103, sha256=sha256(pinned('d25-02-recovery-export/recovery_files.txt')).hexdigest(),
                           unchanged=True),
        reproduction_from_index=repro,
        extra_loss_pairs_against_45=dict(option=sum(pairs43.values()), archive=sum(pairs45.values()),
                                         by_file={str(Path(k).relative_to(R)): v for k, v in extra.items()}),
        verification=dict(repository='all 43 deposits equal the index'),
        controls=controls)
    (OUT / 'index.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
