"""H22-04: scope of G22-11's evidence search, checked against every tracked compressed deposit and manifest.
G22-11 searched plain *.cert.json / *.model.json files (scratch + experiments/results) for a cnf_sha256 naming one of the
208 X253 source digests; it did not look inside compressed files. Here every tracked compressed file (git ls-files:
*.gz, *.tgz, *.zip; tar.gz read member by member, plain .gz as one stream, zip member by member) is streamed (nothing is
extracted to disk) and every stream is:
  hashed (sha256 of its bytes)          -> 'source bytes' hit when it equals an X253 source digest;
  scanned for 64-hex strings            -> 'mention' hit when one is an X253 source digest (manifests, ledgers, witnesses);
  parsed as JSON when it is a JSON file under 64 MB and mentions a digest
                                        -> 'witness' hit when its top-level cnf_sha256 is an X253 digest and its 'format'
                                           is oracle-model-* (model) or oracle-cert-* (certificate; sidecar named in
                                           'proof'). Every complete candidate is replayed; a source is complete when one
                                           of them is accepted.
Every tracked uncompressed file is read the same way (hashed, scanned, small JSON parsed).
Per X253 source: complete replayable bundle (witness + source bytes + every named sidecar, all tracked, replayed on a
COPY with the unchanged verifier: v11 / verify_model) > partial witness (a witness whose bundle lacks a role, or does not
replay) > source-only hit (source bytes or digest mentions, no witness) > none. Unreadable archives are listed with the
error. Scan boundaries are recorded (what was and was not opened).
Tests on copies (scratch temp dir): a duplicated member in a copy of G22-11's bundle is detected (two members, one name)
and D21-14's check rejects the copy; a copy without the certificate's sidecar is classified partial, not complete.
Output: experiments/results/h22-04-x253-scope/scope.json.
Run from the repository root: python3 -m experiments.claude_h22_04_x253_scope [WORKERS]
Written by Opus (Claude Opus 5.5) for todo.md task H22-04.
"""
from collections import Counter, defaultdict
import gzip
import hashlib
import io
import json
from multiprocessing import Pool
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import zlib

R = Path('experiments/results')
OUT = R / 'h22-04-x253-scope'
HEX = re.compile(rb'[0-9a-f]{64}')
CHUNK = 1 << 22
X253 = None


def x253():
    return {json.loads(l)['sha256']: json.loads(l)['id'] for l in open(R / 'x253-heldout13/j3/run.jsonl')}


def init():
    global X253
    X253 = set(x253())


def stream(name, fobj, keep_json):
    """hash + digest scan of one stream; keep the bytes of small JSON streams that mention a wanted digest."""
    h, tail, hits, size = hashlib.sha256(), b'', set(), 0
    buf = [] if keep_json else None
    while True:
        b = fobj.read(CHUNK)
        if not b:
            break
        size += len(b)
        h.update(b)
        data = tail + b
        for m in HEX.finditer(data):
            s = m.group().decode()
            if s in X253:
                hits.add(s)
        tail = data[-63:]
        if buf is not None:
            if size > (64 << 20):
                buf = None
            else:
                buf.append(b)
    d = h.hexdigest()
    rec = dict(name=name, size=size, sha256=d)
    out = []
    if d in X253:
        out.append(dict(rec, hit='source bytes', digest=d))
    for s in sorted(hits):
        r = dict(rec, hit='mention', digest=s)
        if buf is not None:
            try:
                j = json.loads(b''.join(buf))
                fmt = j.get('format') if isinstance(j, dict) else None
                if isinstance(j, dict) and j.get('cnf_sha256') == s and isinstance(fmt, str) and fmt.startswith(('oracle-model', 'oracle-cert')):
                    r.update(hit='witness', kind='model' if fmt.startswith('oracle-model') else 'certificate', format=fmt,
                             proof=j.get('proof') if isinstance(j.get('proof'), str) else None, keys=sorted(j)[:12])
            except (ValueError, UnicodeDecodeError, MemoryError):
                pass
        out.append(r)
    return out


def scan_file(p):
    res = dict(path=p, streams=0, hits=[], error=None, kind=None)
    keep = lambda n: n.endswith('.json') or n.endswith('.json.gz')
    if not re.search(r'\.(gz|tgz|zip)$', p):
        res['kind'] = 'plain'
        try:
            with open(p, 'rb') as f:
                res['streams'] = 1
                res['hits'] = stream(Path(p).name, f, keep(p))
        except OSError as e:
            res['error'] = f'{type(e).__name__}: {e}'
        return res
    try:
        if p.endswith('.zip'):
            res['kind'] = 'zip'
            with zipfile.ZipFile(p) as z:
                for i in z.infolist():
                    if i.is_dir():
                        continue
                    with z.open(i) as f:
                        res['streams'] += 1
                        res['hits'] += stream(i.filename, f, keep(i.filename))
            return res
        try:
            tf = tarfile.open(p, 'r:*')
            res['kind'] = 'tar'
        except tarfile.TarError:
            tf = None
        if tf is not None:
            with tf:
                names = Counter()
                for m in tf:
                    if not m.isfile():
                        continue
                    names[m.name] += 1
                    res['streams'] += 1
                    res['hits'] += stream(m.name, tf.extractfile(m), keep(m.name) or len(Path(m.name).name) == 64)
                res['duplicate_members'] = sorted(n for n, c in names.items() if c > 1)
            return res
        res['kind'] = 'gzip'
        with gzip.open(p, 'rb') as f:
            res['streams'] = 1
            inner = p[:-3] if p.endswith('.gz') else p
            res['hits'] += stream(Path(inner).name, f, keep(inner))
    except (OSError, EOFError, zlib.error, tarfile.TarError, zipfile.BadZipFile, ValueError) as e:
        res['error'] = f'{type(e).__name__}: {e}'
    return res


def manifest_names(arch):
    """name -> sha256 from every tracked JSON next to a digest-named archive (D21-14 bundles name members by digest)."""
    out = {}
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get('name'), str) and isinstance(x.get('sha256'), str):
                out.setdefault(Path(x['name']).name, x['sha256'])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for q in sorted(Path(arch).parent.glob('*.json')):
        try:
            walk(json.loads(q.read_text()))
        except (ValueError, OSError):
            pass
    return out


def resolve_sidecar(w, tracked_set):
    """the file a certificate names in 'proof': a member of the same archive (by name, or by digest via the manifests
    next to a digest-named archive), or a tracked file (or .gz) next to an uncompressed witness."""
    if not w.get('proof'):
        return
    arch, member = w['where']
    name = Path(w['proof']).name
    w['sidecar'] = None
    if member is not None and not arch.endswith('.zip'):
        try:
            with tarfile.open(arch, 'r:*') as tf:
                members = {m.name for m in tf.getmembers()}
        except tarfile.TarError:
            return
        cand = [m for m in members if Path(m).name == name]
        if not cand and re.fullmatch(r'[0-9a-f]{64}', Path(member).name):
            dg = manifest_names(arch).get(name)
            cand = [m for m in members if Path(m).name == dg]
        w['sidecar'] = (arch, cand[0]) if cand else None
    else:
        p = Path(arch).parent / name
        for q in (p, Path(str(p) + '.gz')):
            if str(q) in tracked_set:
                w['sidecar'] = (str(q), None)


def bundle_for(src, witnesses, sources):
    """complete when the source bytes and every named sidecar are tracked; returns (status, roles)."""
    best = None
    for w in witnesses:
        roles = {'witness': w['where']}
        if src not in sources:
            status = 'partial (no tracked source bytes)'
        elif w.get('proof') and not w.get('sidecar'):
            status = 'partial (named sidecar not tracked)'
        else:
            roles['cnf'] = sources[src][0]
            if w.get('proof'):
                roles['sidecar'] = w['sidecar']
            status = 'complete'
        if best is None or status == 'complete':
            best = (status, roles, w)
    return best


def replay(b, w, src_where, side_where, tmp):
    """copy into tmp with the names the witness expects, run the unchanged verifier."""
    d = Path(tmp)
    def get(where):
        arch, member = where
        if member is None:
            return Path(arch).read_bytes()
        if arch.endswith('.zip'):
            with zipfile.ZipFile(arch) as z:
                return z.read(member)
        try:
            with tarfile.open(arch, 'r:*') as tf:
                return tf.extractfile(member).read()
        except tarfile.TarError:
            return gzip.decompress(Path(arch).read_bytes())
    wb = get(w['where'])
    j = json.loads(wb)
    stem = 'w'
    (d / 'w.cnf').write_bytes(get(src_where))
    if 'cnf' in j and isinstance(j['cnf'], str):
        (d / Path(j['cnf']).name).write_bytes(get(src_where))
    if side_where:
        (d / Path(w['proof']).name).write_bytes(get(side_where))
    wp = d / (stem + ('.cert.json' if w['kind'] == 'certificate' else '.model.json'))
    wp.write_bytes(wb)
    if w['kind'] == 'certificate':
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(wp)], capture_output=True, text=True, timeout=300)
        out = (pr.stdout.strip().splitlines() or [''])[-1]
        return dict(verifier='v11', rc=pr.returncode, out=out, ok=pr.returncode == 0 and out == 'ACCEPT')
    code = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'
    pr = subprocess.run([sys.executable, '-c', code, str(wp)], capture_output=True, text=True, timeout=300)
    return dict(verifier='verify_model', rc=pr.returncode, out=pr.stdout.strip()[-200:], ok=pr.returncode == 0)


def tests(tmp):
    """on copies in tmp: (1) a duplicated member; (2) G22-11's bundle copy with and without random3__200_22's .rup."""
    from experiments.claude_d21_14_deposit_portability import build, check
    dep = json.loads((R / 'g22-11-aj5-replication/deposit.json').read_text())
    src = R / 'g22-11-aj5-replication/bundles.tar.gz'
    with tarfile.open(src) as tf:
        mem = [(m, tf.extractfile(m).read()) for m in tf.getmembers()]
    sizes = {f['sha256']: f['size'] for e in dep['entries'] for f in e['files'].values()}
    dup = Path(tmp) / 'dup' / 'bundles.tar.gz'
    dup.parent.mkdir()
    ordered = sorted((m.name, b) for m, b in mem)
    i = next(k for k, (n, _) in enumerate(ordered) if n == mem[0][0].name)
    dup.write_bytes(build([(n, b, {}) for n, b in ordered[:i + 1] + [ordered[i]] + ordered[i + 1:]]))   # D21-14 canonical form
    canon = build([(n, b, {}) for n, b in ordered])
    ok_canon, _ = check(canon, sizes, None)
    r = scan_file(str(dup))
    ok_c, why = check(dup.read_bytes(), sizes, hashlib.sha256(dup.read_bytes()).hexdigest())
    t1 = dict(member=mem[0][0].name, duplicate_members=r.get('duplicate_members'), d21_14_check=ok_c, reason=why,
              same_copy_without_duplicate_passes=ok_canon,
              ok=r.get('duplicate_members') == [mem[0][0].name] and not ok_c and why == 'repeated member' and ok_canon)
    e = next(e for e in dep['entries'] if e['source'] == 'random3__200_22')
    h = e['files']['cnf']['sha256']
    out = {}
    for case, drop in (('full copy (positive control)', set()), ('rup removed', {e['files']['rup']['sha256']})):
        d = Path(tmp) / case.split()[0]
        d.mkdir()
        shutil.copy(R / 'g22-11-aj5-replication/deposit.json', d / 'deposit.json')
        arch = d / 'bundles.tar.gz'
        with tarfile.open(arch, 'w:gz') as tf:
            for m, b in mem:
                if m.name not in drop:
                    tf.addfile(m, io.BytesIO(b))
        hits = scan_file(str(arch))['hits']
        wit = [dict(where=(str(arch), x['name']), kind=x['kind'], proof=x.get('proof')) for x in hits if x['hit'] == 'witness' and x['digest'] == h]
        srcs = {h: [(str(arch), x['name'])] for x in hits if x['hit'] == 'source bytes' and x['digest'] == h}
        for w in wit:
            resolve_sidecar(w, set())
        status = bundle_for(h, wit, srcs)[0] if wit else 'no witness found'
        out[case] = status
    t2 = dict(source=e['source'], dropped_role='rup', status=out, ok=out['full copy (positive control)'] == 'complete' and out['rup removed'].startswith('partial'))
    return dict(duplicate_member=t1, missing_role=t2)


def main(workers=4):
    ids = x253()
    wanted = set(ids)
    tracked = subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True).stdout.split('\0')
    tracked = [p for p in tracked if p]
    comp = [p for p in tracked if re.search(r'\.(gz|tgz|zip)$', p)]
    other = [p for p in tracked if not re.search(r'\.(gz|tgz|zip)$', p)]
    with Pool(workers, initializer=init) as pool:
        results = pool.map(scan_file, comp + other, chunksize=16)
    init()
    per = defaultdict(lambda: dict(source_bytes=[], mentions=[], witnesses=[]))
    for r in results:
        for h in r['hits']:
            member = None if r['kind'] in ('plain', 'gzip') else h['name']
            where = (r['path'], member)
            e = per[h['digest']]
            if h['hit'] == 'source bytes':
                e['source_bytes'].append(where)
            elif h['hit'] == 'witness':
                e['witnesses'].append(dict(where=where, kind=h['kind'], proof=h.get('proof'), size=h['size'], sha256=h['sha256']))
            else:
                e['mentions'].append(where)
    sources = {d: e['source_bytes'] for d, e in per.items() if e['source_bytes']}
    rows = []
    tracked_set = set(tracked)
    with tempfile.TemporaryDirectory() as tmp:
        for d, sid in sorted(ids.items(), key=lambda x: x[1]):
            e = per.get(d, dict(source_bytes=[], mentions=[], witnesses=[]))
            for w in e['witnesses']:
                resolve_sidecar(w, tracked_set)
            status, roles, rep, cands = 'none', {}, None, []
            if e['witnesses']:
                for w in e['witnesses']:
                    st, rl, _ = bundle_for(d, [w], sources)
                    c = dict(witness=w['where'], kind=w['kind'], format=w.get('format'), status=st)
                    if st == 'complete':
                        sub = Path(tmp) / f"{sid}_{len(cands)}"
                        sub.mkdir()
                        c['replay'] = replay(rl, w, sources[d][0], rl.get('sidecar'), sub)
                        if c['replay']['ok'] and status != 'complete':
                            status, roles, rep = 'complete', rl, c['replay']
                    cands.append(c)
                if status != 'complete':
                    sts = [c['status'] for c in cands]
                    status = 'partial (does not replay)' if 'complete' in sts else sorted(sts)[0]
            elif e['source_bytes'] or e['mentions']:
                status = 'source-only hit'
            rows.append(dict(id=sid, sha256=d, status=status, roles=roles, replay=rep, candidates=cands,
                             source_bytes=e['source_bytes'], witnesses=e['witnesses'],
                             mention_files=sorted({m[0] for m in e['mentions']})))
        t = tests(tmp)
    unreadable = [dict(path=r['path'], error=r['error']) for r in results if r['error']]
    cls = lambda s: 'partial witness' if s.startswith('partial') else s
    summ = dict(x253_sources=len(ids),
                by_status=dict(sorted(Counter(cls(r['status']) for r in rows).items())),
                partial_detail=dict(Counter(r['status'] for r in rows if r['status'].startswith('partial'))),
                complete=[r['id'] for r in rows if r['status'] == 'complete'],
                partial=[r['id'] for r in rows if r['status'].startswith('partial')],
                source_only=[r['id'] for r in rows if r['status'] == 'source-only hit'],
                g22_11_deposit=[e['source'] for e in json.loads((R / 'g22-11-aj5-replication/deposit.json').read_text())['entries']],
                files_with_any_hit=sorted({r['path'] for r in results if r['hits']}),
                unreadable=unreadable,
                tests_ok=all(v['ok'] for v in t.values()))
    bounds = dict(tracked_files=len(tracked), compressed_opened=len(comp) - len(unreadable), compressed_unreadable=len(unreadable),
                  compressed_streams=sum(r['streams'] for r in results if r['kind'] in ('tar', 'gzip', 'zip')),
                  compressed_by_kind=dict(Counter(r['kind'] for r in results if r['kind'] in ('tar', 'gzip', 'zip'))),
                  uncompressed_scanned=len(other), uncompressed_with_digest=sum(1 for r in results if r['kind'] == 'plain' and r['hits']),
                  not_searched=['untracked files (scratch, archive/, ignored results)', 'git history (only HEAD tree)',
                                'nested archives inside archive members (not opened)', 'JSON streams over 64 MB (hashed and scanned, not parsed)',
                                'digests written in upper case or split across lines'])
    out = dict(summary=summ, scan_boundaries=bounds, tests=t, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(dict(summary={k: v for k, v in summ.items() if k != 'files_with_any_hit'}, scan_boundaries=bounds, tests=t), indent=1))


def bare():
    """Addendum (no rescan): bare proofs -- a source plus a raw RUP proof without an oracle certificate wrapper, which
    the witness rule above (a JSON with format oracle-*) cannot see. Read from scope.json and the tracked dec16-noon
    proofs/ directory with its review check record (proof-checks.json); no project verifier can replay them as they are."""
    sc = json.loads((OUT / 'scope.json').read_text())
    st = {r['id']: r['status'] for r in sc['rows']}
    ids = x253()
    byid = {v: k for k, v in ids.items()}
    aj5 = {}
    for l in open(R / 'aj5-hashseed-audit/run.jsonl'):
        r = json.loads(l)
        for a in ('v7k23r2', 'v7k23'):
            if r[a]['result'] == 'certified':
                aj5.setdefault(r['id'], set()).add(r[a]['answer'])
    d = R / 'cnf-opus-dec16-noon'
    rows = []
    for c in json.loads((d / 'proof-checks.json').read_text()):
        b = (d / 'proofs' / f"{c['id']}.cnf").read_bytes()
        rows.append(dict(id=c['id'], cnf_equals_original=hashlib.sha256(b).hexdigest() == byid[c['id']] == c['sha256'],
                         proof=f"proofs/{c['id']}.rup.gz", review_check=dict(positive=c['positive'], sat_control_rejected=c['sat_control_rejected'],
                                                                          bare_empty_rejected=c['bare_empty_rejected']),
                         scan_status=st[c['id']], only_bare=st[c['id']] != 'complete',
                         aj5_reported=sorted(map(str, aj5[c['id']])) if c['id'] in aj5 else None))
    out = dict(bare_proofs=len(rows), sources_with_only_a_bare_proof=[r['id'] for r in rows if r['only_bare']],
               of_which_aj5_reported=[r['id'] for r in rows if r['only_bare'] and r['aj5_reported']],
               checker='the review\'s own RUP check (cnf-opus-dec16-noon/random_proofs.py), not an unchanged project verifier', rows=rows)
    (OUT / 'bare.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['bare']:
        bare()
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
