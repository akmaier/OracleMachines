"""G26-04: a portable list of the bytes needed for the selected serial evidence.
For the 16 serial calls of the reviewed F25-08 companion, the selected set of each (C25-07 manifest) is listed role
by role: input (cnf), witness (model or certificate) and, where the certificate names a proof file, the external
proof (rup). Each digest is counted once. For every digest, every holder in the compact option (43 deposits) and the
complete archive (45 files) is read and rehashed:
  holder    a file of the collection that holds the digest, with every member path in it (several paths in one file
            are aliases, C25-02), each member's stored bytes and stored sha256 (= E25-01's members.tsv where it
            indexes the file);
  independent deposits  distinct holder files; a file is checked not to be a symlink, not to share an inode and not
            to equal another holder byte for byte, so that it is not only an alias of another path;
  decoded bytes  the content length after gunzip, equal for all holders (the content sha256 is the digest).
The holder files equal the Dec 25 morning review's copy index (its audit.py run unchanged, stdout equal to its pin).
Each call also carries its chosen receipt (F25-08: receipt run, call and path in the Dec 23 noon replay), resolved
here and checked to hold exactly the listed digests. Nothing is copied: the list names bytes, it does not hold them.
Outputs: experiments/results/g26-04-serial-bytes/{bytes.tsv, calls.tsv, serial_bytes.json}
Run from the repository root: python3 -B -m experiments.claude_g26_04_serial_bytes
Written by Opus (Claude Opus 5.5) for todo.md task G26-04.
"""
from collections import defaultdict
import contextlib
import csv
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import runpy
import tarfile

R = Path('experiments/results')
OUT = R / 'g26-04-serial-bytes'
PINS = {'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'g26-03-serial-spof/serial_spof.json': '5a51b9225bcbc9c7f31066d18d062e3faebba79e6cde04e5924ede83d7c65e4c'}
KIND = {'cnf': 'input', 'model.json': 'witness (model)', 'cert.json': 'witness (certificate)',
        'rup': 'external proof'}


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows(p, delimiter):
    return list(csv.DictReader(io.StringIO(pinned(p).decode()), delimiter=delimiter))


def decode(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def morning():
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with contextlib.redirect_stdout(io.StringIO()) as out:
        ns = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert out.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    return ns


def members(f):
    """name -> stored bytes for every member of a collection file ('-' for a loose file)."""
    p = R / f
    if p.name.endswith('.tar.gz'):
        with tarfile.open(p, 'r|*') as t:
            return {i.name: t.extractfile(i).read() for i in t if i.isfile()}
    return {'-': p.read_bytes()}


def external(cert):
    """As F25-03: a certificate names an external proof by file name; oracle-cert-13 carries its proof inline."""
    return isinstance(cert.get('proof'), str) and cert['proof'].endswith('.rup')


def main():
    am = morning()
    copies = am['copies']
    manifest = {m['source']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    serial = [r for r in rows('f25-08-companion/companion.csv', ',') if r['pooled'].startswith('serial')]
    assert len(serial) == 16
    small = {str(Path(d['path']).relative_to(R)) for d in rows('e25-01-backup-index/deposits.tsv', '\t')}
    full = {str(p.relative_to(R)) for p in am['paths']}
    assert len(small) == 43 and len(full) == 45 and small < full
    index = defaultdict(dict)
    for r in rows('e25-01-backup-index/members.tsv', '\t'):
        index[str(Path(r['deposit']).relative_to(R))][r['member']] = r
    replay = json.loads(pinned('cnf-opus-dec23-noon-review/replay.json'))['records']

    need = defaultdict(lambda: dict(roles=set(), calls=[]))
    calls = []
    for c in sorted(serial, key=lambda r: r['id']):
        m = manifest[c['source']]
        assert m['id'] == c['id'] and m['verdict'] == c['verdict']
        sel = {k: v['sha256'] for k, v in m['set']['roles'].items()}
        rec = replay[re.fullmatch(r"\$\.records\['([0-9a-f]{64})'\]", c['receipt_path'])[1]]
        assert rec['hashes'] == sel and (rec['run'], rec['call']) == (c['receipt_run'], c['receipt_call'])
        assert c['roles_needed'] == '+'.join(sorted(sel))
        for role, d in sel.items():
            need[d]['roles'].add(role)
            need[d]['calls'].append(c['id'])
        calls.append(dict(id=c['id'], verdict=c['verdict'], position=c['position'], match=c['match'],
                          input=sel['cnf'], witness=sel.get('model.json') or sel['cert.json'],
                          witness_role='model.json' if 'model.json' in sel else 'cert.json',
                          external_proof=sel.get('rup', ''),
                          receipt=f"cnf-opus-dec23-noon-review/replay.json {c['receipt_path']}",
                          receipt_run=rec['run'], receipt_call=rec['call'], receipt_verifier=rec['verifier']))

    # every holder of every needed digest, read and rehashed
    holders = {d: {} for d in need}
    content = {}
    stat = {}
    for f in sorted(full):
        p = R / f
        st = os.stat(p)
        stat[f] = dict(symlink=p.is_symlink(), inode=(st.st_dev, st.st_ino), sha256=None)
        if not any(f in copies[d] for d in need):
            continue
        stat[f]['sha256'] = sha256(p.read_bytes()).hexdigest()
        for name, b in members(f).items():
            body = decode(b)
            d = sha256(body).hexdigest()
            if d not in need:
                continue
            content.setdefault(d, body)
            assert content[d] == body
            pin = index.get(f, {}).get(name)
            if f in small:
                assert pin and int(pin['stored_bytes']) == len(b) and pin['stored_sha256'] == sha256(b).hexdigest() \
                    and pin['content_sha256'] == d, (f, name)
            holders[d].setdefault(f, []).append(dict(member=name, stored_bytes=len(b),
                                                     stored_sha256=sha256(b).hexdigest(),
                                                     indexed_in_members_tsv=bool(pin)))
    for d in need:
        assert set(holders[d]) == copies[d] & full, d       # = the morning review's copy index
    # a holder file is never a symlink, a hard link or a byte copy of another holder file
    hold_files = sorted({f for h in holders.values() for f in h})
    assert not any(stat[f]['symlink'] for f in hold_files)
    assert len({stat[f]['inode'] for f in hold_files}) == len(hold_files)
    assert len({stat[f]['sha256'] for f in hold_files}) == len(hold_files)

    # external proofs: exactly the certificates that name a proof file
    for c in calls:
        if c['witness_role'] == 'cert.json':
            assert external(json.loads(content[c['witness']])) == bool(c['external_proof']), c['id']

    entries = []
    for d, n in need.items():
        (role,) = n['roles']
        h = holders[d]
        entries.append(dict(
            digest=d, role=role, kind=KIND[role], calls=sorted(n['calls']), decoded_bytes=len(content[d]),
            holders={f: h[f] for f in sorted(h)},
            independent_43=len([f for f in h if f in small]), independent_45=len(h),
            member_paths_43=sum(len(h[f]) for f in h if f in small), member_paths_45=sum(len(v) for v in h.values()),
            aliases=sorted(f for f in h if len(h[f]) > 1)))
    entries.sort(key=lambda e: (e['calls'][0], e['role']))

    # against G26-03: a digest with one holder is exactly a role lost by a single omission
    spof = json.loads(pinned('g26-03-serial-spof/serial_spof.json'))['originals']
    for coll, key in (('43', 'independent_43'), ('45', 'independent_45')):
        single = {(i, e['role'], f) for e in entries if e[key] == 1 for i in e['calls']
                  for f in e['holders'] if coll == '45' or f in small}
        lost = {(i, r['role'], x['file']) for i, p in spof.items() for x in p['collections'][coll]['critical']
                for r in x['roles']}
        assert single == lost, coll

    def totals(sel):
        es = [e for e in entries if sel(e)]
        return dict(digests=len(es), decoded_bytes=sum(e['decoded_bytes'] for e in es),
                    by_kind={k: len([e for e in es if e['kind'] == k]) for k in sorted({e['kind'] for e in es})})
    summary = dict(
        calls=len(calls), verdict={v: len([c for c in calls if c['verdict'] == v]) for v in ('SAT', 'UNSAT')},
        all=totals(lambda e: True),
        one_independent_deposit_43=totals(lambda e: e['independent_43'] == 1),
        one_independent_deposit_45=totals(lambda e: e['independent_45'] == 1),
        two_independent_deposits_43=totals(lambda e: e['independent_43'] >= 2),
        alias_only=[dict(digest=e['digest'], role=e['role'], calls=e['calls'], file=f,
                         members=[x['member'] for x in e['holders'][f]])
                    for e in entries for f in e['aliases'] if e['independent_45'] == 1],
        aliases_with_second_deposit=[dict(digest=e['digest'], role=e['role'], file=f)
                                     for e in entries for f in e['aliases'] if e['independent_45'] > 1],
        holder_files={f: sum(1 for e in entries if f in e['holders']) for f in hold_files},
        stored_bytes_by_holder={f: sum(x['stored_bytes'] for e in entries for x in e['holders'].get(f, []))
                                for f in hold_files})

    OUT.mkdir(parents=True, exist_ok=True)
    keys = ['digest', 'role', 'kind', 'calls', 'decoded_bytes', 'independent_43', 'independent_45', 'holder',
            'member', 'stored_bytes', 'stored_sha256', 'in_43']
    with (OUT / 'bytes.tsv').open('w', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(keys)
        for e in entries:
            for hf, ms in e['holders'].items():
                for x in ms:
                    w.writerow([e['digest'], e['role'], e['kind'], ','.join(e['calls']), e['decoded_bytes'],
                                e['independent_43'], e['independent_45'], hf, x['member'], x['stored_bytes'],
                                x['stored_sha256'], 'yes' if hf in small else 'no'])
    with (OUT / 'calls.tsv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(calls[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(calls)
    out = dict(task='G26-04', inputs=PINS, summary=summary, calls=calls, digests=entries,
               checks=['every receipt holds exactly the listed digests',
                       'holder files = the morning copy index; none is a symlink, hard link or byte copy of another',
                       'stored size and digest = members.tsv for every member of the 43 deposits',
                       'external proofs = the certificates that name a .rup file',
                       'digests with one holder = the roles G26-03 finds lost by a single omission (43 and 45)'])
    (OUT / 'serial_bytes.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
