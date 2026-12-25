"""C25-08: test C25-07's manifest from an isolated export of tracked evidence.
Export: `git archive HEAD` of exactly the tracked files the manifest names (the manifest, its deposits, receipts and
companion CSV, the checker files) plus the checkers' import closure inside verifier/ (found by parsing their imports),
unpacked into a fresh temporary directory. Nothing else of the repository is present there.
In that directory a runner (this file's RUNNER, run as `python3 -I -c`, with the export as working directory) does:
  references  every role of all 312 entries: opens its deposit and member, checks the stored sha256, gunzips where
              stored gzip and checks the role digest; every receipt path resolves and its hashes equal the set; every
              companion line names the same source; every checker file exists;
  replays     with the existing checkers, as the receipts invoked them, each in its own temporary directory:
                SAT       00003  (verify_model.py)
                UNSAT     00054  (verify_certificate_v11.py with an external RUP proof)
                timeout   02498  (verify_certificate_v11.py; AJ11 timeout-only)
                proof     random3__200_1  (Dec 16 noon check_saved.check)
  controls    in temporary copies only:
                absent role     00054 without its RUP proof file, 00003 without its model -> unavailable
                wrong role      00054's certificate given to verify_model.py as the model of 00003 -> not accepted
                swapped source  00003's model with the cnf of another SAT original -> not accepted;
                                02498's certificate with 00054's cnf -> not accepted
                manifest        a copy of the manifest with two SAT entries' cnf roles swapped -> exactly those fail
Checker CPU readings in the outputs are masked so the output is reproducible.
An audit hook in the runner records every opened file; every one must lie in the export, the runner's temporary
directories or the Python installation.
Checkout and dependency limits are reported: export size and file count, the checker import closure, the Python version,
and check_saved.py's need for the export root on sys.path.
No producer or solver is run; no deposit is written.
Output: experiments/results/c25-08-isolated-manifest/isolated.json
Run from the repository root: python3 -m experiments.claude_c25_08_isolated_manifest
Written by Opus (Claude Opus 5.5) for todo.md task C25-08.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'c25-08-isolated-manifest'
MANIFEST = R / 'c25-07-portable-manifest/manifest.json'
MANIFEST_SHA = '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a'
CASES = {'SAT': '00003', 'UNSAT': '00054', 'timeout': '02498', 'proof': 'random3__200_1'}

RUNNER = r'''
import csv, gzip, io, json, os, re, subprocess, sys, tarfile, tempfile
from hashlib import sha256
from pathlib import Path
ROOT = Path.cwd().resolve()
opened = set()
sys.addaudithook(lambda ev, a: opened.add(os.path.abspath(os.fsdecode(a[0])))
                 if ev == 'open' and a and isinstance(a[0], (str, bytes, os.PathLike)) else None)
cases = json.loads(sys.argv[1])

def member(dep, m):
    p = ROOT / dep
    if m is None:
        return p.read_bytes()
    with tarfile.open(p) as t:
        return t.extractfile(m).read()

def body(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b

def references(entries):
    bad, n = [], 0
    receipts, csvs = {}, {}
    for e in entries:
        s = e['set']
        for role, x in s['roles'].items():
            n += 1
            try:
                b = member(x['deposit'], x['member'])
            except (OSError, KeyError) as err:
                bad.append((e['id'], role, 'unavailable: ' + type(err).__name__)); continue
            if sha256(b).hexdigest() != x['stored_sha256'] or sha256(body(b)).hexdigest() != x['sha256']:
                bad.append((e['id'], role, 'digest'))
        if s['roles']['cnf']['sha256'] != e['source']:
            bad.append((e['id'], 'cnf', 'not the source'))
        r = s['receipt']
        f = receipts.setdefault(r['file'], (ROOT / r['file']).read_text())
        hashes = {k: v['sha256'] for k, v in s['roles'].items()}
        if r['file'].endswith('replay.json'):
            got = json.loads(f)['records'][r['path'][len("$.records['"):-2]]['hashes']
        elif r['file'].endswith('extra.json'):
            got = json.loads(f)[int(r['path'][2:-1])]['hashes']
        else:
            row = json.loads(f.splitlines()[int(r['path'].split()[1]) - 1])
            got = dict(cnf=row['sha256'], rup=row['proof_sha256'])
        if got != hashes:
            bad.append((e['id'], 'receipt', 'hashes differ'))
        c = e['companion']
        rows = csvs.setdefault(c['file'], list(csv.reader(io.StringIO((ROOT / c['file']).read_text()))))
        if rows[c['line'] - 1][1] != e['source']:
            bad.append((e['id'], 'companion', 'source differs'))
        if not (ROOT / s['verifier']).is_file():
            bad.append((e['id'], 'verifier', 'missing'))
    return n, bad

def replay(e, drop=(), replace=None):
    """run the entry's checker as its receipt did; drop / replace roles in the temporary copy"""
    s = e['set']
    roles = {k: body(member(v['deposit'], v['member'])) for k, v in s['roles'].items()}
    roles.update(replace or {})
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        if s['part'] == 'proofs':
            (base / 'proofs').mkdir()
            names = {'cnf': f"proofs/{e['id']}.cnf", 'rup': f"proofs/{e['id']}.rup.gz"}
            for k, b in roles.items():
                if k not in drop:
                    (base / names[k]).write_bytes(gzip.compress(b, mtime=0) if k == 'rup' else b)
            (base / 'check_saved.py').write_bytes((ROOT / s['verifier']).read_bytes())
            row = json.loads((ROOT / s['receipt']['file']).read_text().splitlines()[int(s['receipt']['path'].split()[1]) - 1])
            code = ('import json,runpy,sys; sys.path.insert(0, sys.argv[1]); '
                    'print(json.dumps(runpy.run_path("check_saved.py")["check"](json.loads(sys.argv[2]))))')
            p = subprocess.run([sys.executable, '-I', '-c', code, str(ROOT), json.dumps(row)], cwd=tmp,
                               capture_output=True, text=True, timeout=600)
        else:
            witness = 'model.json' if e['verdict'] == 'SAT' else 'cert.json'
            for k, b in roles.items():
                if k in drop:
                    continue
                name = s['roles']['rup'].get('file_name_for_checker') if k == 'rup' else 'w.' + k
                (base / name).write_bytes(b)
            p = subprocess.run([sys.executable, '-I', str(ROOT / s['verifier']), 'w.' + witness], cwd=tmp,
                               capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip()
    if p.returncode == 0 and (out == 'ACCEPT' or '"failed": 0}' in out.replace('"failed":0}', '"failed": 0}') or '"positive": true' in out):
        res = 'accepted'
    elif 'FileNotFoundError' in out or 'No such file' in out:
        res = 'unavailable'
    else:
        res = 'not accepted'
    lines = [re.sub(r'"cpu": [0-9.]+', '"cpu": "(not kept)"', line)[:200] for line in out.splitlines()[-2:]]
    return dict(result=res, rc=p.returncode, output=lines)

entries = json.loads((ROOT / 'experiments/results/c25-07-portable-manifest/manifest.json').read_text())['manifest']
by = {e['id']: e for e in entries}
n, bad = references(entries)
result = dict(references=dict(entries=len(entries), roles=n, failed=bad))
result['replays'] = {k: dict(id=i, verifier=by[i]['set']['verifier'], **replay(by[i])) for k, i in cases.items()}

sat, uns, tmo = by[cases['SAT']], by[cases['UNSAT']], by[cases['timeout']]
other = next(e for e in entries if e['verdict'] == 'SAT' and e['id'] != sat['id'] and e['set']['part'] == 'dec23')
cert = body(member(uns['set']['roles']['cert.json']['deposit'], uns['set']['roles']['cert.json']['member']))
ocnf = body(member(other['set']['roles']['cnf']['deposit'], other['set']['roles']['cnf']['member']))
ucnf = body(member(uns['set']['roles']['cnf']['deposit'], uns['set']['roles']['cnf']['member']))
result['controls'] = {
    'absent role: UNSAT without its RUP proof': replay(uns, drop=('rup',)),
    'absent role: SAT without its model': replay(sat, drop=('model.json',)),
    'wrong role: UNSAT certificate as the SAT model': replay(sat, replace={'model.json': cert}),
    'swapped source: SAT model with another SAT cnf (' + other['id'] + ')': replay(sat, replace={'cnf': ocnf}),
    'swapped source: timeout certificate with the UNSAT cnf': replay(tmo, replace={'cnf': ucnf}),
}
a, b = sat, other
swapped = json.loads(json.dumps(entries))
ia, ib = [i for i, e in enumerate(swapped) if e['id'] in (a['id'], b['id'])]
swapped[ia]['set']['roles']['cnf'], swapped[ib]['set']['roles']['cnf'] = swapped[ib]['set']['roles']['cnf'], swapped[ia]['set']['roles']['cnf']
result['controls']['manifest copy with two cnf roles swapped'] = sorted({(i, r, w) for i, r, w in references(swapped)[1]})

prefixes = [str(ROOT), os.path.realpath(tempfile.gettempdir()), os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)]
outside = sorted(p for p in opened if not any(os.path.realpath(p).startswith(x) for x in prefixes) and not p.startswith('/dev/'))
result['opened_outside'] = outside
result['opened_in_export'] = any(os.path.realpath(p).startswith(str(ROOT)) for p in opened)
print(json.dumps(result))
'''


def closure(paths):
    """checker files plus every verifier/ module they import, transitively"""
    seen, todo = set(), list(paths)
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        for node in ast.walk(ast.parse(Path(p).read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
            for n in names:
                for cand in (Path('verifier') / (n.split('.')[-1] + '.py'), Path(n.replace('.', '/') + '.py')):
                    if cand.is_file() and str(cand).startswith('verifier/'):
                        todo.append(str(cand))
    return sorted(seen)


def main():
    b = MANIFEST.read_bytes()
    assert sha256(b).hexdigest() == MANIFEST_SHA
    entries = json.loads(b)['manifest']
    named = {str(MANIFEST)}
    for e in entries:
        s = e['set']
        named |= {v['deposit'] for v in s['roles'].values()} | {s['receipt']['file'], s['verifier'], e['companion']['file']}
        if 'check_record' in s['receipt']:
            named.add(s['receipt']['check_record'].split(' ')[0])
    checkers = sorted({e['set']['verifier'] for e in entries})
    deps = closure(checkers)
    files = sorted(named | set(deps))
    tracked = set(subprocess.run(['git', 'ls-files', '--', *files], capture_output=True, text=True, check=True).stdout.split())
    assert tracked == set(files), set(files) - tracked

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'export'
        root.mkdir()
        arc = subprocess.run(['git', 'archive', '--format=tar', 'HEAD', '--', *files], capture_output=True, check=True).stdout
        with tarfile.open(fileobj=__import__('io').BytesIO(arc)) as t:
            t.extractall(root, filter='data')
        exported = sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())
        assert exported == files
        size = sum((root / f).stat().st_size for f in exported)
        p = subprocess.run([sys.executable, '-I', '-c', RUNNER, json.dumps(CASES)], cwd=root, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-3000:]
        res = json.loads(p.stdout)

    assert res['references'] == dict(entries=312, roles=690, failed=[]), res['references']
    assert all(v['result'] == 'accepted' for v in res['replays'].values()), res['replays']
    c = res['controls']
    assert c['absent role: UNSAT without its RUP proof']['result'] in ('unavailable', 'not accepted')
    assert c['absent role: SAT without its model']['result'] == 'unavailable'
    assert all(v['result'] == 'not accepted' for k, v in c.items() if k.startswith(('wrong', 'swapped'))), c
    assert {x[0] for x in c['manifest copy with two cnf roles swapped']} == {'00003', next(k for k in c if k.startswith('swapped source: SAT')).split('(')[1][:-1]}
    assert res['opened_outside'] == [] and res['opened_in_export'], res['opened_outside']

    limits = dict(
        export=dict(files=len(files), bytes=size, deposits=len({v['deposit'] for e in entries for v in e['set']['roles'].values()}),
                    receipts=sorted({e['set']['receipt']['file'] for e in entries}), checkers=checkers,
                    checker_import_closure=deps),
        python=sys.version.split()[0],
        notes=['the checkers need only the Python standard library and their verifier/ import closure; under -I each '
               'checker puts its own directory on sys.path itself, which is how the receipts invoked them',
               'check_saved.py imports verifier.verify_model and verifier.verify_certificate, so the export root must be on '
               'sys.path (the runner inserts it, as running from the repository root did)',
               'git archive gives tracked bytes at HEAD; untracked or ignored files (certs/, tmp/) are absent by construction',
               'members are read from .tar.gz deposits in memory; the largest roles are certificates of several MB'])
    out = dict(manifest=dict(path=str(MANIFEST), sha256=MANIFEST_SHA), cases=CASES, **res, limits=limits)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'isolated.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'limits'} | dict(export=limits['export'] | dict(checker_import_closure=len(deps))),
                     indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
