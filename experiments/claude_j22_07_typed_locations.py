"""J22-07: I22-05's location list as typed records, usable without filename heuristics (stored files; copies for tests).
I22-05 writes a location as a string: '<path>!<member>' (an archive member), '<path>' or '<path> (gzip)' (a file); the
'(gzip)' suffix is optional and the file's type is otherwise implied by its name. Here every distinct (location, role
digest) of I22-05's index is turned into an explicit record:
  kind             'file' or 'archive member';
  container        the tracked path, its byte size and the sha256 of its raw bytes (so a recompression is visible);
  layers           the compression / container layers found from the bytes themselves (gzip magic, tar header, zip
                   magic), outermost first: [] plain, ['gzip'] gzip file, ['gzip', 'tar'] member of a .tar.gz, ...;
  digest_covers    what the role digest is computed over: the file's raw bytes, the gunzipped content of a gzip file,
                   or the member's content after all layers are removed;
  i22_05           the original string, whether it carried '(gzip)', and whether that suffix agrees with the bytes.
Each location is then checked once (every container opened once): ok / missing member / duplicate member name /
digest mismatch / unreadable, and the container's raw sha256 is compared with the record (unchanged / changed).
A changed container with an ok content digest is a recompression (content intact); a changed container with a failing
content digest is a content change.
Copies (temporary): a gzip file recompressed at another level, a .tar.gz recompressed, a .tar.gz with one listed member
removed, and one with a listed member's bytes altered -- each must be reported as such; the stored files as ok.
Output: experiments/results/j22-07-typed-locations/locations.json (records) and check.json (results, tests).
Run from the repository root: python3 -m experiments.claude_j22_07_typed_locations
Written by Opus (Claude Opus 5.5) for todo.md task J22-07.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
import zipfile

R = Path('experiments/results')
OUT = R / 'j22-07-typed-locations'
INDEX = R / 'i22-05-aggregate-index/index.json'


def parse(s):
    gz = s.endswith(' (gzip)')
    s0 = s[:-len(' (gzip)')] if gz else s
    path, _, member = s0.partition('!')
    return path, (member or None), gz


def layers_of(raw):
    """outermost first, from the bytes only"""
    if raw[:2] == b'\x1f\x8b':
        inner = gzip.decompress(raw)
        return ['gzip'] + (['tar'] if inner[257:262] == b'ustar' else []), inner
    if raw[:4] == b'PK\x03\x04':
        return ['zip'], raw
    if raw[257:262] == b'ustar':
        return ['tar'], raw
    return [], raw


def members_of(layers, inner):
    """name -> list of contents (duplicates kept)"""
    out = defaultdict(list)
    if layers[-1:] == ['tar']:
        with tarfile.open(fileobj=io.BytesIO(inner), mode='r:') as tf:
            for m in tf.getmembers():
                if m.isfile():
                    out[m.name].append(tf.extractfile(m).read())
    elif layers[-1:] == ['zip']:
        with zipfile.ZipFile(io.BytesIO(inner)) as z:
            for i in z.infolist():
                out[i.filename].append(z.read(i))
    return out


def records():
    idx = json.loads(INDEX.read_bytes())
    pairs = {}
    for r in idx['rows']:
        for x in r['refs']:
            for role, locs in x['deposits'].items():
                for s in locs:
                    pairs.setdefault((s, x['roles'][role]), set()).add(role)
    cont = {}
    recs = []
    for (s, digest), roles in sorted(pairs.items()):
        path, member, gz = parse(s)
        if path not in cont:
            raw = Path(path).read_bytes()
            lay, _ = layers_of(raw)
            cont[path] = dict(size=len(raw), sha256=sha256(raw).hexdigest(), layers=lay)
        c = cont[path]
        if member is None:
            covers = 'raw file bytes' if not c['layers'] else 'gunzipped content of the gzip file' if c['layers'] == ['gzip'] else 'unsupported'
            kind = 'file'
        else:
            covers = 'member content after removing ' + ' + '.join(c['layers'])
            kind = 'archive member'
        recs.append(dict(kind=kind, container=path, container_size=c['size'], container_sha256=c['sha256'], layers=c['layers'] if member is None else c['layers'],
                         member=member, digest=digest, digest_covers=covers, roles=sorted(roles),
                         i22_05=dict(string=s, gzip_suffix=gz, suffix_agrees_with_bytes=(gz == (c['layers'] == ['gzip'])) if member is None else not gz)))
    return recs


def check(recs, root='.', remap=None):
    """each location once; every container opened once."""
    remap = remap or {}
    by_c = defaultdict(list)
    for i, r in enumerate(recs):
        by_c[remap.get(r['container'], r['container'])].append(i)
    out = [None] * len(recs)
    for path, ii in by_c.items():
        try:
            raw = (Path(root) / path).read_bytes()
            lay, inner = layers_of(raw)
            mem = members_of(lay, inner) if any(recs[i]['member'] for i in ii) else {}
        except (OSError, EOFError, ValueError, tarfile.TarError, zipfile.BadZipFile, gzip.BadGzipFile) as e:
            for i in ii:
                out[i] = dict(content='unreadable', container='unreadable', error=type(e).__name__)
            continue
        same_container = sha256(raw).hexdigest()
        for i in ii:
            r = recs[i]
            if r['member'] is None:
                body = inner if lay == ['gzip'] else raw
                content = 'ok' if sha256(body).hexdigest() == r['digest'] else 'digest mismatch'
            else:
                got = mem.get(r['member'], [])
                content = ('missing member' if not got else 'duplicate member name' if len(got) > 1 else
                           'ok' if sha256(got[0]).hexdigest() == r['digest'] else 'digest mismatch')
            cs = 'unchanged' if same_container == r['container_sha256'] else 'changed'
            out[i] = dict(content=content, container=cs, layers_now=lay,
                          verdict=('ok' if content == 'ok' and cs == 'unchanged' else 'recompressed (content intact)' if content == 'ok' else content))
    return out


def main():
    recs = records()
    res = check(recs)
    counts = dict(locations=len(recs), by_kind=dict(Counter(r['kind'] for r in recs)), by_layers=dict(Counter('+'.join(r['layers']) or 'plain' for r in recs)),
                  by_digest_covers=dict(Counter(r['digest_covers'] for r in recs)), containers=len({r['container'] for r in recs}),
                  archives=len({r['container'] for r in recs if r['kind'] == 'archive member'}),
                  files=len({r['container'] for r in recs if r['kind'] == 'file'}),
                  gzip_files_without_suffix=sorted({r['container'] for r in recs if r['kind'] == 'file' and r['layers'] == ['gzip'] and not r['i22_05']['gzip_suffix']}),
                  suffix_disagrees=sum(not r['i22_05']['suffix_agrees_with_bytes'] for r in recs),
                  verdicts=dict(Counter(x['verdict'] for x in res)))
    assert counts['verdicts'] == {'ok': len(recs)}
    # copies
    gz_file = next(r for r in recs if r['kind'] == 'file' and r['layers'] == ['gzip'])
    test_archive = 'experiments/results/g22-11-aj5-replication/bundles.tar.gz'   # 11 listed members: the others show the side effect
    tar_rec = next(r for r in recs if r['container'] == test_archive)
    tests = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        def copy_case(name, rec, mutate):
            d = tmp / name
            p = d / rec['container']
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rec['container'], p)
            mutate(p, rec)
            sub = [x for x in recs if x['container'] == rec['container']]
            got = check(sub, d)
            target = got[sub.index(rec)]
            others = Counter(g['verdict'] for x, g in zip(sub, got) if x is not rec)
            return dict(container=rec['container'], member=rec['member'], target=target, other_locations_in_container=dict(others))
        def regz(p, rec, level=1):
            inner = gzip.decompress(p.read_bytes())
            p.write_bytes(gzip.compress(inner, compresslevel=level, mtime=0))
        def tar_edit(p, rec, drop=False, alter=False):
            inner = gzip.decompress(p.read_bytes())
            src = tarfile.open(fileobj=io.BytesIO(inner), mode='r:')
            bio = io.BytesIO()
            with tarfile.open(fileobj=bio, mode='w:gz') as dst:
                for m in src.getmembers():
                    data = src.extractfile(m).read() if m.isfile() else None
                    if m.name == rec['member']:
                        if drop:
                            continue
                        if alter:
                            data = data + b'\n'
                            m.size = len(data)
                    dst.addfile(m, io.BytesIO(data) if data is not None else None)
            p.write_bytes(bio.getvalue())
        tests['gzip file recompressed'] = copy_case('t1', gz_file, regz)
        tests['tar.gz recompressed'] = copy_case('t2', tar_rec, regz)
        tests['tar.gz member removed'] = copy_case('t3', tar_rec, lambda p, r: tar_edit(p, r, drop=True))
        tests['tar.gz member altered'] = copy_case('t4', tar_rec, lambda p, r: tar_edit(p, r, alter=True))
        tests['gzip file content altered'] = copy_case('t5', gz_file, lambda p, r: p.write_bytes(gzip.compress(gzip.decompress(p.read_bytes()) + b'\n', mtime=0)))
    expect = {'gzip file recompressed': 'recompressed (content intact)', 'tar.gz recompressed': 'recompressed (content intact)',
              'tar.gz member removed': 'missing member', 'tar.gz member altered': 'digest mismatch', 'gzip file content altered': 'digest mismatch'}
    for k, v in tests.items():
        v['expected'] = expect[k]
        v['detected'] = v['target']['verdict'] == expect[k]
    assert all(v['detected'] for v in tests.values()), tests
    rev = json.loads((R / 'cnf-opus-dec22-noon-review/audit.json').read_bytes())['deposits']
    comparison = dict(review_locations=rev['locations'], review_archives=rev['archives'], review_members=rev['members'],
                      locations=len(recs), archives=counts['archives'], members=counts['by_kind']['archive member'], files=counts['by_kind']['file'])
    comparison['agree'] = (rev['locations'], rev['archives'], rev['members']) == (len(recs), counts['archives'], counts['by_kind']['archive member'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'locations.json').write_text(json.dumps(recs, indent=1) + '\n')
    (OUT / 'check.json').write_text(json.dumps(dict(summary=counts, tests=tests, comparison=comparison,
                                                     results=[dict(path=r['container'], member=r['member'], digest=r['digest'], **x) for r, x in zip(recs, res)]), indent=1) + '\n')
    print(json.dumps(dict(summary=counts, tests={k: (v['target']['verdict'], v['detected'], v['other_locations_in_container']) for k, v in tests.items()},
                          comparison=comparison), indent=1))


if __name__ == '__main__':
    main()
