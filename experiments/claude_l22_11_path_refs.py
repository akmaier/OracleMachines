"""L22-11: proof references that rely only on a path -- K22-08's six unbound tar links, and inert header cases.
For each of K22-08's nine ledger references (archive, witness member, ledger proof member) the archive is read in memory
(tarfile headers and member bytes; nothing is written to disk):
  digests    the witness member's and the proof member's sha256, the certificate's own cnf_sha256 and proof name;
  records    every tracked text file that names the proof digest or the certificate digest (git grep), with the
             file's first commit, whether it lies in the archive's own directory, and its order against the archive's
             commit (git merge-base --is-ancestor):
               manifest beside the archive   a JSON object in the archive's directory with the member name and digest
                                             (K22-08's manifests() form: 'name' + 'sha256'),
               same-commit record            added in the archive's commit (the producer's own record),
               earlier record                added in an ancestor of the archive's commit: it could not have read the
                                             archive, so its digest has an independent origin,
               later record                  added after the archive (an index or note that may have read it);
  origin     the earliest commit of any record naming each digest, and of the archive;
  binding    bound by an earlier record, bound by a same-commit manifest only, named by a same-commit record only,
             named only by later records, or path only (no record names it).
Inert header cases (tar archives built in memory, never extracted): duplicate regular members at one path with
different bytes, the proof only inside a nested archive beside the witness, a directory named like the proof (with and
without a file of that name), a symlink, a hard link, a FIFO, a character device, and an absent proof. Each is
resolved by K22-08's resolve_k22 (unchanged) and by a header-only assessor here whose outcomes keep 'ambiguous'
(several regular members at the path) apart from 'absent' (none), with 'nested only' and 'nonregular' separate.
Output: experiments/results/l22-11-path-refs/path-refs.json.
Run from the repository root: python3 -m experiments.claude_l22_11_path_refs
Written by Opus (Claude Opus 5.5) for todo.md task L22-11.
"""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import posixpath
import subprocess
import tarfile
import tempfile

import experiments.claude_k22_08_resolver_fixtures as K8

R = Path('experiments/results')
OUT = R / 'l22-11-path-refs'


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout


def first_commit(path):
    ls = [l for l in git('log', '--diff-filter=A', '--format=%h %aI', '--', path).splitlines() if l.strip()]
    return ls[-1].split() if ls else [None, None]


def members(archive):
    with tarfile.open(archive) as tf:
        return [(m.name, m, tf.extractfile(m).read() if m.isfile() else None) for m in tf.getmembers()]


def records_naming(digest, archive, arch_commit):
    files = sorted(set(git('grep', '-l', '-F', digest, '--', '.').split()))
    out = []
    for f in files:
        fc = first_commit(f)
        beside = Path(f).parent == Path(archive).parent
        form = None
        if beside and f.endswith('.json'):
            try:
                found = []

                def walk(x):
                    if isinstance(x, dict):
                        if x.get('sha256') == digest and isinstance(x.get('name'), str):
                            found.append(x['name'])
                        for v in x.values():
                            walk(v)
                    elif isinstance(x, list):
                        for v in x:
                            walk(v)
                walk(json.loads(Path(f).read_text()))
                form = 'manifest beside the archive' if found else None
            except ValueError:
                pass
        same = fc[0] == arch_commit[0]
        earlier = not same and fc[0] is not None and subprocess.run(['git', 'merge-base', '--is-ancestor', fc[0], arch_commit[0]]).returncode == 0
        kind = form or ('same-commit record' if same else 'earlier record (before the archive)' if earlier else 'later record (after the archive)')
        out.append(dict(file=f, first_commit=fc, beside_archive=beside, same_commit_as_archive=same, earlier_than_archive=earlier, kind=kind))
    return out


def binding(recs):
    if any(r['earlier_than_archive'] for r in recs):
        return 'bound by an earlier record (written before the archive)'
    if any(r['kind'] == 'manifest beside the archive' for r in recs):
        return 'bound by a same-commit manifest only'
    if any(r['same_commit_as_archive'] for r in recs):
        return 'named by a same-commit record only'
    if recs:
        return 'named only by later records (after the archive)'
    return 'path only'


def assess(entries, witness, proof):
    """header-only: regular members exactly at dirname(witness)/proof, nonregular ones there, nested archives beside"""
    base = K8.norm(posixpath.join(posixpath.dirname(K8.norm(witness)), proof))
    at = [(K8.norm(n), m) for n, m, _ in entries if K8.norm(n).rstrip('/') == base]
    regular = [n for n, m in at if m.isfile()]
    nonreg = [f'{n} ({"dir" if m.isdir() else "symlink" if m.issym() else "hardlink" if m.islnk() else "fifo" if m.isfifo() else "chardev" if m.ischr() else "other"})'
              for n, m in at if not m.isfile()]
    nested = []
    for n, m, b in entries:
        if m.isfile() and b and posixpath.dirname(K8.norm(n)) == posixpath.dirname(base) and n.endswith(('.tar', '.tar.gz', '.tgz')):
            try:
                with tarfile.open(fileobj=io.BytesIO(b)) as inner:
                    nested += [f'{n}!{x.name}' for x in inner.getmembers() if posixpath.basename(x.name) == proof]
            except tarfile.TarError:
                pass
    if len(regular) > 1:
        return 'ambiguous (several regular members at the path)', regular + nonreg
    if nonreg and not regular:
        return 'nonregular', nonreg
    if nonreg:
        return 'ambiguous (regular and nonregular members at the path)', regular + nonreg
    if regular:
        return 'unique', regular
    if nested:
        return 'absent at the path; present only in a nested archive', nested
    return 'absent', []


def inert():
    cert = json.dumps(dict(format='oracle-cert-1', proof='w.rup')).encode()

    def tar(entries):
        bio = io.BytesIO()
        with tarfile.open(fileobj=bio, mode='w:gz') as tf:
            for n, kind, b in entries:
                ti = tarfile.TarInfo(n)
                ti.mtime = 0
                if kind == 'file':
                    ti.size = len(b)
                    tf.addfile(ti, io.BytesIO(b))
                else:
                    ti.type = dict(dir=tarfile.DIRTYPE, symlink=tarfile.SYMTYPE, hardlink=tarfile.LNKTYPE, fifo=tarfile.FIFOTYPE, chardev=tarfile.CHRTYPE)[kind]
                    ti.linkname = b or ''
                    tf.addfile(ti)
        return bio.getvalue()
    inner = tar([('w.rup', 'file', b'1 0\n')])
    cases = [
        ('duplicate regular members at one path, different bytes', [('w.cert.json', 'file', cert), ('w.rup', 'file', b'1 0\n'), ('w.rup', 'file', b'2 0\n')], 'ambiguous'),
        ('the same with a ./ prefix on the second', [('w.cert.json', 'file', cert), ('w.rup', 'file', b'1 0\n'), ('./w.rup', 'file', b'2 0\n')], 'ambiguous'),
        ('proof only inside a nested archive beside the witness', [('w.cert.json', 'file', cert), ('inner.tar.gz', 'file', inner)], 'absent at the path; present only in a nested archive'),
        ('a directory named w.rup, no file', [('w.cert.json', 'file', cert), ('w.rup', 'dir', None)], 'nonregular'),
        ('a directory named w.rup and a file w.rup', [('w.cert.json', 'file', cert), ('w.rup/', 'dir', None), ('w.rup', 'file', b'1 0\n')], 'ambiguous'),
        ('a symlink w.rup', [('w.cert.json', 'file', cert), ('x.rup', 'file', b'1 0\n'), ('w.rup', 'symlink', 'x.rup')], 'nonregular'),
        ('a hard link w.rup', [('w.cert.json', 'file', cert), ('x.rup', 'file', b'1 0\n'), ('w.rup', 'hardlink', 'x.rup')], 'nonregular'),
        ('a FIFO header w.rup', [('w.cert.json', 'file', cert), ('w.rup', 'fifo', None)], 'nonregular'),
        ('a character-device header w.rup', [('w.cert.json', 'file', cert), ('w.rup', 'chardev', None)], 'nonregular'),
        ('absent', [('w.cert.json', 'file', cert)], 'absent'),
        ('unique regular member (control)', [('w.cert.json', 'file', cert), ('w.rup', 'file', b'1 0\n')], 'unique'),
    ]
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, entries, expect) in enumerate(cases):
            p = Path(tmp) / f'c{i}' / 'b.tar.gz'
            p.parent.mkdir()
            p.write_bytes(tar(entries))
            with tarfile.open(p) as tf:
                ents = [(m.name, m, tf.extractfile(m).read() if m.isfile() else None) for m in tf.getmembers()]
            mine, cands = assess(ents, 'w.cert.json', 'w.rup')
            k = K8.resolve_k22(dict(proof='w.rup', where=(str(p), 'w.cert.json')), set())
            out.append(dict(case=name, assessor=mine, candidates=cands, k22_08=k['outcome'], expected=expect, ok=mine.startswith(expect)))
    return out


def main():
    refs = json.loads((R / 'k22-08-resolver-fixtures/fixtures.json').read_bytes())['ledger_references']
    rows = []
    for r in refs:
        a = r['archive']
        ac = first_commit(a)
        ents = members(a)
        by = {K8.norm(n): (m, b) for n, m, b in ents}
        wb = by[K8.norm(r['witness'])][1]
        pb = by[K8.norm(r['ledger_member'])][1]
        wd, pd = sha256(wb).hexdigest(), sha256(pb).hexdigest()
        try:
            cert = json.loads(wb)
        except ValueError:
            cert = {}
        state, cands = assess(ents, r['witness'], Path(r['ledger_member']).name)
        recs_p = records_naming(pd, a, ac)
        recs_w = records_naming(wd, a, ac)
        rows.append(dict(archive=a, archive_first_commit=ac, witness=r['witness'], proof_member=r['ledger_member'],
                         k22_08_binding=r['k22_binding'], witness_sha256=wd, proof_sha256=pd,
                         cert_proof_name=cert.get('proof'), cert_cnf_sha256=cert.get('cnf_sha256'),
                         header_assessment=state, proof_records=recs_p, witness_records=recs_w,
                         proof_binding=binding(recs_p), witness_binding=binding(recs_w),
                         proof_digest_origin=min((x['first_commit'] for x in recs_p), key=lambda c: c[1] or '', default=None),
                         witness_digest_origin=min((x['first_commit'] for x in recs_w), key=lambda c: c[1] or '', default=None)))
    ine = inert()
    assert all(c['ok'] for c in ine), [c for c in ine if not c['ok']]
    six = [x for x in rows if x['k22_08_binding'] == 'unbound']
    summ = dict(
        references=len(rows), k22_08=dict(Counter(x['k22_08_binding'] for x in rows)),
        header_assessment=dict(Counter(x['header_assessment'] for x in rows)),
        proof_binding_all=dict(Counter(x['proof_binding'] for x in rows)),
        identical_proof_bytes=dict(Counter(x['proof_sha256'][:16] for x in rows if sum(y['proof_sha256'] == x['proof_sha256'] for y in rows) > 1)),
        six_path_only=[dict(archive=x['archive'].split('/', 2)[2], proof=x['proof_member'][:40], proof_sha256=x['proof_sha256'][:16],
                            proof_binding=x['proof_binding'], witness_binding=x['witness_binding'],
                            proof_records=[(y['file'].split('/', 2)[-1], y['kind'], y['first_commit'][0]) for y in x['proof_records']],
                            archive_commit=x['archive_first_commit'][0]) for x in six],
        three_bound=[dict(archive=x['archive'].split('/', 2)[2], proof=x['proof_member'][:16], proof_binding=x['proof_binding'],
                          proof_records=[(y['file'].split('/', 2)[-1], y['kind'], y['first_commit'][0]) for y in x['proof_records']])
                     for x in rows if x['k22_08_binding'] == 'bound'],
        inert=[dict(case=c['case'], assessor=c['assessor'], k22_08=c['k22_08']) for c in ine])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'path-refs.json').write_text(json.dumps(dict(summary=summ, references=rows, inert=ine), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
