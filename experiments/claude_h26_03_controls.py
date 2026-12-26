"""H26-03 controls: the corrected reader (experiments.claude_h26_03_reader) from a clean checkout.
1. Trace: the default invocation runs in this checkout under an audit hook that records every repository file opened
   (symlinks resolved), every imported repository module and every git command with its revision.
2. Clean checkout: a shared clone (git clone --shared --no-checkout: objects are borrowed, the source repository is
   not written) of HEAD, sparse-checked-out to exactly the traced files and modules. Its git status must be empty
   before and after every case. The tracked checkout is ~33 GB, so a full checkout is not made; that the reader
   succeeds on the sparse set shows the trace is complete.
3. Cases in the clean checkout, serially, each asserting the exit status, the final outcome line, the directories named,
   no traceback and an unchanged status:
     success          default invocation; good copies of both directories (space and equals syntax)
     invalid content  companion copy with a float count; receipts copies with a boolean count, a list-valued id, a
                      changed result; both copies invalid
     unavailable      no Git history (GIT_DIR set to an empty directory), with the defaults, with good copies and with
                      an invalid receipts copy (exit 1, and the companion check reported as not run); a plain export of
                      the traced files without .git; a pinned original missing; one log changed against its history
                      revision (the pinned source differs)
     usage            empty value, unknown option, repeated option
   The trace is repeated in the clean checkout and must equal the first.
Temporary paths are written as <clone>, <copies> and <export>. The source checkout's tracked status and HEAD are
compared before and after. Outputs: experiments/results/h26-03-reader/{controls.json, reads.tsv}
Run from the repository root: python3 -B -m experiments.claude_h26_03_controls
Written by Opus (Claude Opus 5.5) for todo.md task H26-03.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'h26-03-reader'
READER = 'experiments.claude_h26_03_reader'
TRACER = r'''
import json, os, runpy, sys
from pathlib import Path
root = Path.cwd().resolve()
reads, gits = set(), []
def hook(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        p = Path(os.fsdecode(args[0]))
        p = (p if p.is_absolute() else root / p).resolve()
        if root in p.parents and '.git' not in p.parts and '__pycache__' not in p.parts and p.is_file():
            reads.add(str(p.relative_to(root)))
    elif event == 'subprocess.Popen':
        a = [os.fsdecode(x) for x in args[1]]
        if a and a[0] == 'git':
            gits.append(a)
sys.addaudithook(hook)
sys.argv = ['reader'] + sys.argv[1:]
code = 0
try:
    runpy.run_module('experiments.claude_h26_03_reader', run_name='__main__', alter_sys=True)
except SystemExit as e:
    code = e.code
mods = sorted({str(Path(m.__file__).resolve().relative_to(root)) for m in list(sys.modules.values())
               if getattr(m, '__file__', None) and root in Path(m.__file__).resolve().parents})
with open(os.environ['H26_03_TRACE'], 'w') as f:
    json.dump(dict(rc=code, reads=sorted(reads), modules=mods, git=gits), f)
sys.exit(code)
'''


def git(*args, cwd='.'):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def trace(cwd, tmp):
    out = Path(tmp) / 'trace.json'
    p = subprocess.run([sys.executable, '-B', '-c', TRACER], cwd=cwd, capture_output=True, text=True,
                       env=dict(os.environ, H26_03_TRACE=str(out)))
    assert p.returncode == 0 and not p.stderr, (p.returncode, p.stdout, p.stderr)
    t = json.loads(out.read_text())
    out.unlink()
    return t


def norm(t):
    """Data files opened, modules imported and git calls. Whether an imported module's source is opened depends on
    the import cache (__pycache__), so modules are compared as imports only."""
    return dict(rc=t['rc'], data=sorted(set(t['reads']) - set(t['modules'])), modules=t['modules'], git=t['git'])


def main():
    root = Path.cwd().resolve()
    head = git('rev-parse', 'HEAD').strip()
    before = git('status', '--porcelain', '--untracked-files=no')
    tmp = Path(tempfile.mkdtemp(prefix='h26-03-')).resolve()
    names = {}
    cases = []
    try:
        # 1. the trace in this checkout
        t1 = trace(root, tmp)
        files = sorted(set(t1['reads']) | set(t1['modules']))
        assert all(git('ls-files', '--error-unmatch', f) for f in files)

        # 2. the clean checkout: a shared clone of HEAD, sparse to the traced files
        clone = tmp / 'clone'
        git('clone', '-q', '--shared', '--no-checkout', str(root), str(clone))
        git('sparse-checkout', 'set', '--no-cone', *['/' + f for f in files], cwd=clone)
        git('checkout', '-q', '--detach', head, cwd=clone)
        assert git('rev-parse', 'HEAD', cwd=clone).strip() == head
        present = sorted(str(p.relative_to(clone)) for p in clone.rglob('*') if p.is_file() and '.git' not in p.parts)
        assert present == files, sorted(set(present) ^ set(files))
        assert git('status', '--porcelain', '--untracked-files=all', cwd=clone) == ''
        copies = tmp / 'copies'
        nogit = tmp / 'no-git'
        nogit.mkdir()
        export = tmp / 'export'
        for f in files:
            (export / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(clone / f, export / f)
        names = {str(clone): '<clone>', str(copies): '<copies>', str(export): '<export>', str(tmp): '<tmp>'}

        def mask(s):
            for k, v in names.items():
                s = s.replace(k, v)
            return s

        def copy(name, kind, edit=None):
            d = copies / name
            d.mkdir(parents=True)
            src = {'companion': ['f25-08-companion/companion.csv', 'f25-08-companion/summary.json'],
                   'receipts': ['cnf-opus-dec26-midnight-review/replay.json',
                                'f25-05-recovery-locations/locations.tsv']}[kind]
            for p in src:
                shutil.copyfile(clone / R / p, d / Path(p).name)
            if edit:
                edit(d)
            return d

        def jedit(fn):
            def e(d):
                obj = json.loads((d / 'replay.json').read_text())
                fn(obj)
                (d / 'replay.json').write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n')
            return e

        def float_count(d):
            s = (d / 'summary.json').read_text()
            assert s.count('"originals": 215') == 1
            (d / 'summary.json').write_text(s.replace('"originals": 215', '"originals": 215.0'))

        cg, cb = copy('companion good', 'companion'), copy('companion float', 'companion', float_count)
        rg = copy('receipts good', 'receipts')
        rbool = copy('receipts bool', 'receipts', jedit(lambda o: o['results'].__setitem__('alternate SAT', True)))
        rlist = copy('receipts list id', 'receipts', jedit(lambda o: o['receipts'][0].__setitem__('id', ['00003'])))
        rres = copy('receipts rejected', 'receipts', jedit(lambda o: o['receipts'][0].__setitem__('result', 'rejected')))
        copies_snapshot = {str(p): sha256(p.read_bytes()).hexdigest() for p in copies.rglob('*') if p.is_file()}

        def case(outcome, name, args, expect, last, names_=(), cwd=None, env=None, prepare=None, restore=None):
            cwd = cwd or clone
            if prepare:
                prepare()
            p = subprocess.run([sys.executable, '-B', '-m', READER, *map(str, args)], cwd=cwd, capture_output=True,
                               text=True, env=dict(os.environ, **(env or {})))
            if restore:
                restore()
            out, err = mask(p.stdout).splitlines(), mask(p.stderr).splitlines()
            assert p.returncode == expect, (name, p.returncode, out, err)
            assert 'Traceback' not in p.stderr, (name, p.stderr)
            if expect == 3:
                assert not out and err[0].startswith('usage error: '), (name, out, err)
            else:
                assert not err, (name, err)
                assert out[-1].startswith(last) or (expect == 1 and last in out), (name, out)
                for n in names_:
                    assert any(n in line for line in out), (name, n, out)
            if cwd == clone:
                assert git('status', '--porcelain', '--untracked-files=all', cwd=clone) == '', name
            assert {str(q): sha256(q.read_bytes()).hexdigest() for q in copies.rglob('*') if q.is_file()} == \
                copies_snapshot, name
            cases.append(dict(outcome=outcome, case=name, where=mask(str(cwd)), args=[mask(str(a)) for a in args],
                              env=sorted(env or {}), rc=p.returncode, stdout=out, stderr=err))

        # 3. cases
        case('success', 'default invocation', [], 0, 'OK',
             ['companion (experiments/results/f25-08-companion): OK',
              'receipts (midnight replay.json + F25-05 locations.tsv): OK'])
        case('success', 'good copies, space syntax', ['--companion', cg, '--receipts', rg], 0, 'OK',
             ['companion (<copies>/companion good): OK', 'receipts (<copies>/receipts good): OK'])
        case('success', 'good copies, equals syntax, receipts first', [f'--receipts={rg}', f'--companion={cg}'], 0,
             'OK', ['companion (<copies>/companion good): OK', 'receipts (<copies>/receipts good): OK'])
        case('invalid content', 'companion copy: float count', ['--companion', cb, '--receipts', rg], 1, 'FAILED',
             ['companion (<copies>/companion float): summary summary.originals: float 215.0',
              'receipts (<copies>/receipts good): OK'])
        case('invalid content', 'receipts copy: boolean count', ['--receipts', rbool], 1, 'FAILED',
             ["receipts (<copies>/receipts bool): replay.json $.results['alternate SAT']: bool True, expected int",
              'not checked: links and counts'])
        case('invalid content', 'receipts copy: list-valued id', ['--receipts', rlist], 1, 'FAILED',
             ["receipts (<copies>/receipts list id): replay.json $.receipts[0].id: list ['00003'], expected str"])
        case('invalid content', 'receipts copy: changed result', [f'--receipts={rres}'], 1, 'FAILED',
             ["receipts (<copies>/receipts rejected): receipt 0 (line 2, 00003): result 'rejected'"])
        case('invalid content', 'both copies invalid', ['--receipts', rlist, '--companion', cb], 1, 'FAILED',
             ['companion (<copies>/companion float): ', 'receipts (<copies>/receipts list id): '])
        no_history = {'GIT_DIR': str(nogit)}
        case('unavailable', 'no Git history, defaults', [], 2, 'INCOMPLETE: the companion check did not run',
             ['history: 9 of 9 history references unavailable',
              'companion (experiments/results/f25-08-companion): UNAVAILABLE',
              'receipts (midnight replay.json + F25-05 locations.tsv): OK'], env=no_history)
        case('unavailable', 'no Git history, good copies', ['--companion', cg, '--receipts', rg], 2,
             'INCOMPLETE: the companion check did not run',
             ['companion (<copies>/companion good): UNAVAILABLE', 'receipts (<copies>/receipts good): OK'],
             env=no_history)
        case('unavailable', 'no Git history, invalid receipts copy', ['--companion', cg, '--receipts', rbool], 1,
             'INCOMPLETE as well: the companion check did not run',
             ['companion (<copies>/companion good): UNAVAILABLE', 'FAILED'], env=no_history)
        case('unavailable', 'plain export of the traced files, no .git', [], 2,
             'INCOMPLETE: the companion check did not run',
             ['history: 9 of 9', 'companion (experiments/results/f25-08-companion): UNAVAILABLE',
              'receipts (midnight replay.json + F25-05 locations.tsv): OK'],
             cwd=export, env={'GIT_CEILING_DIRECTORIES': str(tmp)})
        target = clone / R / 'f25-08-companion/companion.csv'
        case('unavailable', 'pinned original missing (f25-08-companion/companion.csv)', [], 2,
             'INCOMPLETE: a pinned file is missing or changed, so nothing was checked',
             ['pins: experiments/results/f25-08-companion/companion.csv is missing'],
             prepare=target.unlink,
             restore=lambda: git('checkout', '-q', '--', str(target.relative_to(clone)), cwd=clone))
        logs = json.loads((clone / R / 'd25-02-recovery-export/recovery_export.json').read_text())
        log = clone / sorted(v['path'] for v in logs['history_references'] if v['path'].endswith('.jsonl'))[0]
        case('unavailable', f'one log changed against its history revision ({log.relative_to(clone)})', [], 2,
             'INCOMPLETE: the companion check did not run',
             ['companion (experiments/results/f25-08-companion): UNAVAILABLE: a pinned F25-08 source',
              'receipts (midnight replay.json + F25-05 locations.tsv): OK'],
             prepare=lambda: log.write_bytes(log.read_bytes() + b'\n'),
             restore=lambda: git('checkout', '-q', '--', str(log.relative_to(clone)), cwd=clone))
        case('usage', 'empty value', ['--receipts='], 3, '')
        case('usage', 'unknown option', ['--receipt', rres], 3, '')
        case('usage', 'repeated option', ['--receipts', rg, '--receipts', rres], 3, '')
        case('success', 'default invocation in the source checkout', [], 0, 'OK', cwd=root)

        # the trace again, in the clean checkout
        t2 = trace(clone, tmp)
        assert norm(t2) == norm(t1), 'the clean checkout read a different set'
        assert git('status', '--porcelain', '--untracked-files=all', cwd=clone) == ''
    finally:
        shutil.rmtree(tmp)
    assert git('rev-parse', 'HEAD').strip() == head
    assert git('status', '--porcelain', '--untracked-files=no') == before, 'tracked files changed'

    # what is read, and at which revisions
    show = [a for a in t1['git'] if a[1] == 'show']
    catfile = [a for a in t1['git'] if a[1] == 'cat-file']
    assert len(t1['git']) == len(show) + len(catfile)
    rows = []
    for f in sorted(set(t1['reads']) | set(t1['modules'])):
        kind = 'module' if f in t1['modules'] or f == 'experiments/claude_h26_03_reader.py' else 'data'
        rows.append(dict(path=f, kind=kind, bytes=Path(f).stat().st_size,
                         sha256=sha256(Path(f).read_bytes()).hexdigest()))
    for a in catfile:
        rev, path = a[3].split(':', 1)
        rows.append(dict(path=path, kind='history: git cat-file -e', bytes='', sha256=rev))
    for a in show:
        rev, path = a[2].split(':', 1)
        rows.append(dict(path=path, kind='history: git show', bytes='', sha256=rev))
    OUT.mkdir(parents=True, exist_ok=True)
    keys = ['path', 'kind', 'bytes', 'sha256']
    (OUT / 'reads.tsv').write_text('\t'.join(keys) + '\n' + ''.join('\t'.join(str(r[k]) for k in keys) + '\n'
                                                                    for r in rows))
    by = {}
    for c in cases:
        by.setdefault(c['outcome'], []).append(c['rc'])
    out = dict(task='H26-03', command='python3 -B -m experiments.claude_h26_03_reader [--companion DIR] '
               '[--receipts DIR]', head=head,
               reader=dict(path='experiments/claude_h26_03_reader.py',
                           sha256=sha256(Path('experiments/claude_h26_03_reader.py').read_bytes()).hexdigest()),
               exit_codes={'0': 'OK', '1': 'FAILED: invalid content', '2': 'INCOMPLETE: a check could not run',
                           '3': 'usage error, nothing checked', '4': 'ERROR: a checker raised an exception'},
               reads=dict(files=len([r for r in rows if r['kind'] == 'data']),
                          modules=len([r for r in rows if r['kind'] == 'module']),
                          git_cat_file=[a[3] for a in catfile], git_show=[a[2] for a in show],
                          clean_checkout_trace_equal=True),
               summary=dict(cases=len(cases), by_outcome=by), tracked_files_unchanged=True, cases=cases)
    (OUT / 'controls.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for c in cases:
        print(c['rc'], c['outcome'], '|', c['case'], '|', (c['stderr'] or c['stdout'])[-1][:110])
    print(json.dumps(out['reads'], indent=1))


if __name__ == '__main__':
    main()
