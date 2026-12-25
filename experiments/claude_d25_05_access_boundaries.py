"""D25-05: what the C25-08 file-access check observes, tested at its boundaries with disposable files.
C25-08's runner installs an audit hook that records `open` events whose first argument is a path, and afterwards calls
an opened path "outside" unless its realpath starts with one of four string prefixes: the export root, the realpath of
the shared temporary directory, sys.prefix and sys.base_prefix (paths starting with /dev/ are skipped).
Part A runs that hook and that classifier, extracted verbatim from C25-08's RUNNER (asserted unchanged), in fresh
subprocesses whose working directory is a disposable export directory under the shared temporary directory. Each
probe touches one disposable file or one existing repository file read-only, and records whether the hook saw it, what
C25-08's classifier concluded, and what a component-wise check (Path.is_relative_to on resolved paths) concludes.
Part B observes the children: the four C25-08 replays (SAT 00003, UNSAT 00054, timeout 02498, proof random3__200_1) are
rerun as the receipts invoked them, but with an observing wrapper in the child that installs the same kind of hook and
writes what the checker opened; opened files are classified against the 59-file export list.
Part C lists direct and transitive dependencies of the four checkers: verifier/ modules by parsing imports (as C25-08)
and, from Part B, the modules the children actually loaded, plus any dynamic import or file access in the checker code.
Anything neither hook could see is reported as unknown.
No producer or solver is run; the repository is only read.
Output: experiments/results/d25-05-access-boundaries/boundaries.json
Run from the repository root: python3 -m experiments.claude_d25_05_access_boundaries
Written by Opus (Claude Opus 5.5) for todo.md task D25-05.
"""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import gzip

import experiments.claude_c25_08_isolated_manifest as C08

R = Path('experiments/results')
OUT = R / 'd25-05-access-boundaries'
PINS = {'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'd25-02-recovery-export/replay_files.txt': 'd8afe0f705260adda3147aa60aa35198b822721f713b7ebea309f3b9b9907c81',
        'c25-08-isolated-manifest/isolated.json': '2d268e3676971ab9d40a39af2f5c051bec9fd3c8153b25d81c57e8f037e16ed2'}
C08_SHA = '660d5b1789cb8b12d0442ab1f876e8e52febd2e3170714ce734c428b96bc927a'   # experiments/claude_c25_08_isolated_manifest.py
HOOK = """opened = set()
sys.addaudithook(lambda ev, a: opened.add(os.path.abspath(os.fsdecode(a[0])))
                 if ev == 'open' and a and isinstance(a[0], (str, bytes, os.PathLike)) else None)
"""
CLASSIFY = """prefixes = [str(ROOT), os.path.realpath(tempfile.gettempdir()), os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)]
outside = sorted(p for p in opened if not any(os.path.realpath(p).startswith(x) for x in prefixes) and not p.startswith('/dev/'))
"""
CASES = dict(C08.CASES)

# Each probe is the body of a function `probe(env)` run after the hook is installed; env names disposable targets.
PROBES = {
    'open() inside the export': "open(env['inside']).read()",
    'open() in a path-prefix sibling of the export': "open(env['sibling']).read()",
    'open() elsewhere in the shared temporary directory': "open(env['shared']).read()",
    'open() of a repository file outside the export': "open(env['repo']).read()",
    'relative open() through ..': "open(os.path.join('..', os.path.basename(os.path.dirname(env['sibling'])), 'f.txt')).read()",
    'os.open() of a repository file': "os.close(os.open(env['repo'], os.O_RDONLY))",
    'os.open() with dir_fd on the repository directory': (
        "d = os.open(os.path.dirname(env['repo']), os.O_RDONLY)\n"
        "    os.close(os.open(os.path.basename(env['repo']), os.O_RDONLY, dir_fd=d)); os.close(d)"),
    'os.stat / os.path.exists of a repository file': "os.stat(env['repo']); os.path.exists(env['repo'])",
    'os.listdir / os.scandir of the repository directory': (
        "os.listdir(os.path.dirname(env['repo'])); list(os.scandir(os.path.dirname(env['repo'])))"),
    'symlink inside the export to a repository file': "open(env['link']).read()",
    'inherited file descriptor of a repository file': "os.fdopen(int(env['fd']), 'rb').read()",
    'import of a module from the repository': (
        "sys.path.insert(0, os.path.dirname(env['module'])); __import__(os.path.basename(env['module'])[:-3])"),
    'child process reading a repository file': (
        "subprocess.run([sys.executable, '-I', '-c', 'open(%r).read()' % env['repo']], check=True)"),
    'open() of /dev/null': "open('/dev/null').read()",
}
PROBE_RUNNER = r'''
import json, os, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path.cwd().resolve()
''' + HOOK + r'''
env = json.loads(sys.argv[1])
before = set(opened)
def probe(env):
    {body}
probe(env)
new = sorted(opened - before)
''' + CLASSIFY + r'''
print(json.dumps(dict(recorded=new, outside=[p for p in outside if p in new],
                      in_export_by_prefix=[p for p in new if os.path.realpath(p).startswith(str(ROOT))])))
'''

# Part B: observing wrapper for a checker child, invoked like the receipts but through runpy
WRAP = r'''
import atexit, json, os, runpy, sys
opened, events = set(), set()
def hook(ev, a):
    if ev == 'open' and a and isinstance(a[0], (str, bytes, os.PathLike)):
        opened.add(os.path.realpath(os.fsdecode(a[0])))
    elif ev in ('open', 'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.fork', 'ctypes.dlopen',
                'socket.connect', 'urllib.Request', 'import'):
        events.add(ev if ev != 'import' else 'import:' + str(a[0]))
sys.addaudithook(hook)
out = sys.argv[1]
atexit.register(lambda: open(out, 'w').write(json.dumps(dict(
    opened=sorted(opened), events=sorted(events),
    modules={n: os.path.realpath(m.__file__) for n, m in sorted(sys.modules.items())
             if getattr(m, '__file__', None) and not os.path.realpath(m.__file__).startswith(
                 (os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)))}))))
mode = sys.argv[2]
if mode == 'script':
    sys.argv = sys.argv[3:]
    runpy.run_path(sys.argv[0], run_name='__main__')
else:
    root, row = sys.argv[3], json.loads(sys.argv[4])
    sys.path.insert(0, root)
    print(json.dumps(runpy.run_path('check_saved.py')['check'](row)))
'''


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def body(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def member(dep, m):
    if m is None:
        return Path(dep).read_bytes()
    with tarfile.open(dep) as t:
        return t.extractfile(m).read()


def part_a():
    assert HOOK in C08.RUNNER and CLASSIFY in C08.RUNNER, 'C25-08 hook or classifier changed'
    repo_file = str(Path('todo.md').resolve())
    module = str(Path('verifier/verify_model.py').resolve())
    tmp = Path(tempfile.mkdtemp(prefix='d25-05-'))
    try:
        export, sibling, shared = tmp / 'export', tmp / 'export-sibling', Path(tempfile.mkdtemp(prefix='d25-05-shared-'))
        for d in (export, sibling):
            d.mkdir()
        (export / 'f.txt').write_text('inside\n')
        (sibling / 'f.txt').write_text('sibling\n')
        (shared / 'f.txt').write_text('shared\n')
        (export / 'link.txt').symlink_to(repo_file)
        env = dict(inside=str(export / 'f.txt'), sibling=str(sibling / 'f.txt'), shared=str(shared / 'f.txt'),
                   repo=repo_file, link=str(export / 'link.txt'), module=module)
        root = export.resolve()
        results = {}
        for name, code in PROBES.items():
            fd = os.open(repo_file, os.O_RDONLY)
            try:
                p = subprocess.run([sys.executable, '-I', '-c', PROBE_RUNNER.replace('{body}', code),
                                    json.dumps(dict(env, fd=fd))], cwd=export, capture_output=True, text=True,
                                   pass_fds=(fd,), timeout=120)
            finally:
                os.close(fd)
            assert p.returncode == 0, (name, p.stderr[-1500:])
            r = json.loads(p.stdout)
            target = {'open() inside the export': env['inside'], 'open() in a path-prefix sibling of the export': env['sibling'],
                      'open() elsewhere in the shared temporary directory': env['shared'],
                      'relative open() through ..': env['sibling'], 'symlink inside the export to a repository file': repo_file,
                      'open() of /dev/null': '/dev/null', 'import of a module from the repository': module
                      }.get(name, repo_file)
            real = Path(os.path.realpath(target))
            py = (os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix))

            def label(x):
                rx = os.path.realpath(x)
                if x in r['outside']:
                    return 'outside'
                if x.startswith('/dev/'):
                    return 'skipped (/dev)'
                if rx.startswith(str(root)):
                    return 'in export'
                return 'allowed (temporary directory or Python prefix)'

            def clean(x):
                x = os.path.realpath(x)
                for a, b in ((str(root), '<export>'), (str(tmp.resolve()), '<disposable>'),
                             (str(shared.resolve()), '<shared-temp>'), (str(Path.cwd().resolve()), '<repo>')):
                    x = x.replace(a, b)
                return x
            recorded = [dict(path=clean(x), c25_08=label(x), is_target=os.path.realpath(x) == str(real))
                        for x in r['recorded'] if not os.path.realpath(x).startswith(py)]
            hit = [x for x in recorded if x['is_target']]
            results[name] = dict(target=clean(str(real)), target_recorded=bool(hit),
                                 c25_08_on_target=hit[0]['c25_08'] if hit else 'not recorded',
                                 component_wise='inside export' if real.is_relative_to(root) else 'outside export',
                                 recorded=recorded)
        return results
    finally:
        for d in (tmp / 'export', tmp / 'export-sibling'):
            for f in sorted(d.iterdir()):
                f.unlink()
            d.rmdir()
        tmp.rmdir()
        (shared / 'f.txt').unlink()
        shared.rmdir()


def part_b(entries, export_files):
    by = {e['id']: e for e in entries}
    root = Path.cwd().resolve()
    out = {}
    for label, rid in CASES.items():
        e = by[rid]
        s = e['set']
        roles = {k: body(member(v['deposit'], v['member'])) for k, v in s['roles'].items()}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log = base / 'opened.json'
            if s['part'] == 'proofs':
                (base / 'proofs').mkdir()
                (base / 'proofs' / f"{rid}.cnf").write_bytes(roles['cnf'])
                (base / 'proofs' / f"{rid}.rup.gz").write_bytes(gzip.compress(roles['rup'], mtime=0))
                (base / 'check_saved.py').write_bytes((root / s['verifier']).read_bytes())
                row = json.loads((root / s['receipt']['file']).read_text().splitlines()[int(s['receipt']['path'].split()[1]) - 1])
                args = [sys.executable, '-I', '-c', WRAP, str(log), 'check_saved', str(root), json.dumps(row)]
            else:
                witness = 'model.json' if e['verdict'] == 'SAT' else 'cert.json'
                for k, b in roles.items():
                    (base / (s['roles']['rup'].get('file_name_for_checker') if k == 'rup' else 'w.' + k)).write_bytes(b)
                args = [sys.executable, '-I', '-c', WRAP, str(log), 'script', str(root / s['verifier']), 'w.' + witness]
            p = subprocess.run(args, cwd=tmp, capture_output=True, text=True, timeout=600)
            text = (p.stdout + p.stderr).strip()
            accepted = p.returncode == 0 and (text == 'ACCEPT' or '"failed": 0}' in text or '"positive": true' in text)
            seen = json.loads(log.read_text())
            tmpr = str(base.resolve())
        classes = {'export file': [], 'run directory': [], 'Python installation': [], 'other': []}
        for f in seen['opened']:
            if f.startswith(str(root) + os.sep):
                rel = os.path.relpath(f, root)
                classes['export file' if rel in export_files else 'other'].append(rel)
            elif f.startswith(tmpr + os.sep):
                classes['run directory'].append(os.path.relpath(f, tmpr))
            elif f.startswith((os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix))):
                classes['Python installation'].append(f)
            else:
                classes['other'].append(f)
        local = {n: (os.path.relpath(f, root) if f.startswith(str(root) + os.sep) else
                     '<run directory>/' + os.path.relpath(f, tmpr) if f.startswith(tmpr + os.sep) else f)
                 for n, f in seen['modules'].items()}
        sources = sorted(v for v in local.values() if v in export_files)
        startup = sorted(v for v in local.values() if v not in export_files and not v.startswith('<run directory>'))
        out[label] = dict(id=rid, checker=s['verifier'], accepted=accepted, rc=p.returncode,
                          export_files_opened=sorted(classes['export file']),
                          run_directory_files_opened=sorted(x for x in classes['run directory'] if x != 'opened.json'),
                          python_installation_files_opened=len(classes['Python installation']),
                          other_files_opened=sorted(classes['other']),
                          other_audited_events=sorted(x for x in seen['events'] if not x.startswith('import:')),
                          modules_loaded=local, module_sources_in_export=sources,
                          module_sources_outside_export_and_prefix=startup,
                          note_on_other_files='bytecode caches of the loaded modules (the run used the repository)'
                          if all(x.startswith('verifier/__pycache__/') for x in classes['other']) else None)
        assert accepted, (label, text[-500:])
    return out


def part_c(checkers):
    graph, dynamic = {}, {}
    for c in C08.closure(checkers):
        tree = ast.parse(Path(c).read_text())
        direct = sorted({str(Path(p)) for p in C08.closure([c]) if p != c and any(
            Path(p).stem == n.split('.')[-1] for node in ast.walk(tree)
            for n in ([a.name for a in node.names] if isinstance(node, ast.Import) else
                      [node.module] if isinstance(node, ast.ImportFrom) and node.module else []))})
        graph[c] = dict(direct=direct, transitive=[p for p in C08.closure([c]) if p != c])
        calls = sorted({ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)
                        and ast.unparse(node.func) in ('__import__', 'importlib.import_module', 'exec', 'eval',
                                                       'runpy.run_path', 'subprocess.run', 'os.system', 'open')})
        if calls:
            dynamic[c] = calls
    return graph, dynamic


def main():
    entries = json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']
    export_files = set(pinned('d25-02-recovery-export/replay_files.txt').decode().split())
    iso = json.loads(pinned('c25-08-isolated-manifest/isolated.json'))
    assert len(export_files) == 59 and iso['limits']['export']['checker_import_closure'] == sorted(
        f for f in export_files if f.startswith('verifier/') or f.endswith('check_saved.py'))
    assert sha256(Path(C08.__file__).read_bytes()).hexdigest() == C08_SHA
    a = part_a()
    b = part_b(entries, export_files)
    checkers = sorted({e['set']['verifier'] for e in entries})
    graph, dynamic = part_c(checkers)
    loaded = sorted({m for v in b.values() for m in v['module_sources_in_export']})
    unknown = [
        'opens by child processes when no hook runs in them: in C25-08 every checker ran as a child, unobserved',
        'access through inherited or passed file descriptors (an open event carries an int, which the hook skips)',
        'metadata access (stat, exists, listdir, scandir): not open events, so not recorded by the C25-08 hook',
        'access from C code that bypasses Python audit events (C extensions, ctypes calls into libc)',
    ]
    result = dict(task='D25-05', inputs={p: PINS[p] for p in sorted(PINS)}, c25_08_module_sha256=C08_SHA,
                  c25_08_hook=HOOK, c25_08_classifier=CLASSIFY, probes=a, children=b,
                  dependencies=dict(import_graph=graph, dynamic_or_file_calls=dynamic,
                                    repository_modules_loaded_by_the_four_children=loaded),
                  unknown=unknown)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'boundaries.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    for k, v in a.items():
        print(f"{k:55s} {v['c25_08_on_target']:45s} actual={v['component_wise']:15s}", [(x['path'], x['c25_08']) for x in v['recorded'] if not x['is_target']])
    for k, v in b.items():
        print(k, v['accepted'], v['export_files_opened'], v['run_directory_files_opened'], v['other_files_opened'],
              v['other_audited_events'], v['module_sources_in_export'])
    print(json.dumps(dynamic))


if __name__ == '__main__':
    main()
