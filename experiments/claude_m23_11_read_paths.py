"""M23-11: declared inputs against actual read paths for three fast audits (L22-07 classification, L22-09 cut census,
L22-10 deposit reconcile), in this checkout at a pinned, clean tracked tree.
Each audit's main() runs unchanged in a child process (python -I) with its OUT redirected to a temporary directory, under
an audit hook that records open(), os.listdir / os.scandir, and subprocess launches, with os.stat / os.lstat
wrapped to record existence checks, and with every repository module in sys.modules recorded after the run (imports
load cached bytecode, so the .py files are not opened). Directory listings of '.', experiments and verifier made by
the import system are kept apart as import scans. Only paths inside the repository are kept by name; anything outside is counted by
category (interpreter / site-packages, temporary directory, other) and never named, so no home or credential path is
read or reported by this audit.
Per read path: how it was read (open / list / stat), its state at the pin (tracked, ignored with the rule, untracked,
absent, directory), whether L22-12's index declares it (exact path or a declared directory containing it), and whether
it was first added after the audit's own result commit (a later reference, possibly the audit's own output).
Subprocess launches are listed (e.g. git), since what they read is not traced; an audit that runs git reads the object
store and history beyond any file list.
Reported per audit: declared but not read, read but not declared (split by state), implicit directories, missing paths,
git usage, later self-references; and whether the output written to the temporary directory equals the tracked output.
Output: experiments/results/m23-11-read-paths/reads.json.
Run from the repository root: python3 -m experiments.claude_m23_11_read_paths
Written by Opus (Claude Opus 5.5) for todo.md task M23-11.
"""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd().resolve()
OUT = Path('experiments/results/m23-11-read-paths')
AUDITS = [
    dict(id='L22-07', module='experiments.claude_l22_07_control_scope', output='experiments/results/l22-07-control-scope/scope.json', result_commit='d2545181d'),
    dict(id='L22-09', module='experiments.claude_l22_09_cut_census', output='experiments/results/l22-09-cut-census/census.json', result_commit='8b90f84c1'),
    dict(id='L22-10', module='experiments.claude_l22_10_deposit_reconcile', output='experiments/results/l22-10-deposit-reconcile/reconcile.json', result_commit='b95a3e7ec'),
]
CHILD = r'''
import importlib, json, os, sys
root, mod, out, log = sys.argv[1:5]
sys.path.insert(0, root)
ev = []
def hook(name, args):
    if name == "open" and args and isinstance(args[0], (str, os.PathLike)):
        ev.append(("open", os.fspath(args[0])))
    elif name in ("os.listdir", "os.scandir") and args:
        ev.append(("list", os.fspath(args[0]) if isinstance(args[0], (str, os.PathLike)) else "."))
    elif name == "subprocess.Popen":
        ev.append(("exec", " ".join(map(str, args[1]))[:200] if len(args) > 1 and isinstance(args[1], (list, tuple)) else str(args[0])))
_stat, _lstat = os.stat, os.lstat
def stat(p, *a, **k):
    ev.append(("stat", os.fspath(p) if isinstance(p, (str, os.PathLike)) else "fd"))
    return _stat(p, *a, **k)
def lstat(p, *a, **k):
    ev.append(("stat", os.fspath(p) if isinstance(p, (str, os.PathLike)) else "fd"))
    return _lstat(p, *a, **k)
sys.addaudithook(hook)
m = importlib.import_module(mod)
os.stat, os.lstat = stat, lstat
from pathlib import Path
m.OUT = Path(out)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    m.main()
os.stat, os.lstat = _stat, _lstat
for name, mm in sorted(sys.modules.items()):
    f = getattr(mm, "__file__", None)
    if f and os.path.abspath(f).startswith(root + os.sep):
        ev.append(("import", os.path.abspath(f)))
json.dump(ev, open(log, "w"))
'''


def git(*a, check=True):
    p = subprocess.run(['git', *a], capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr)
    return p.stdout


def category(p):
    if p.startswith(sys.prefix) or p.startswith(sys.base_prefix) or '/site-packages/' in p or '/lib/python' in p:
        return 'interpreter or site-packages'
    if p.startswith(tempfile.gettempdir()) or p.startswith('/private/var/folders') or p.startswith('/var/folders') or p.startswith('/tmp'):
        return 'temporary directory'
    return 'other outside the repository'


def main():
    pin = git('rev-parse', 'HEAD').strip()
    dirty = git('status', '--porcelain', '--untracked-files=no').strip()
    tracked = set(git('ls-files').splitlines())
    idx = {r['id']: r for r in json.loads(Path('experiments/results/l22-12-index/index.json').read_bytes())['index']}
    res = {}
    for a in AUDITS:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'ev.json'
            outdir = Path(tmp) / 'out'
            subprocess.run([sys.executable, '-I', '-c', CHILD, str(ROOT), a['module'], str(outdir), str(log)], cwd=ROOT, check=True)
            ev = json.loads(log.read_text())
            produced = next(iter(outdir.glob('*.json')), None)
            same_output = produced is not None and produced.read_bytes() == (ROOT / a['output']).read_bytes()
        inside, outside, execs = {}, Counter(), []
        for how, p in ev:
            if how == 'exec':
                execs.append(p)
                continue
            q = Path(p) if os.path.isabs(p) else (ROOT / p)
            try:
                r = str(q.resolve().relative_to(ROOT)) if q.exists() or not os.path.isabs(p) else str(q.relative_to(ROOT))
            except ValueError:
                outside[category(str(q))] += 1
                continue
            if r.startswith(('.git/', '.git')) or '__pycache__' in r:
                continue
            if how == 'list' and r in ('.', 'experiments', 'verifier'):
                how = 'import scan'
            inside.setdefault(r, set()).add(how)
        decl = set(idx[a['id']]['dependencies']) | set(idx[a['id']]['modules'])
        rows = {}
        for r, hows in sorted(inside.items()):
            p = ROOT / r
            if r in tracked:
                st = 'tracked'
            elif p.is_dir():
                st = 'directory (implicit)' if not any(t.startswith(r + '/') for t in tracked) else 'directory'
            elif not p.exists():
                st = 'absent'
            else:
                ig = git('check-ignore', '-v', '--no-index', r, check=False).strip()
                st = f"ignored ({ig.split(chr(9))[0]})" if ig else 'untracked, not ignored'
            declared = r in decl or any(r.startswith(d.rstrip('/') + '/') for d in decl)
            later = None
            if st == 'tracked':
                first = git('log', '--diff-filter=A', '--format=%h', '--', r).split()
                first = first[-1] if first else None
                later = bool(first) and subprocess.run(['git', 'merge-base', '--is-ancestor', first, a['result_commit']]).returncode != 0
            rows[r] = dict(how=sorted(hows), state=st, declared=declared, added_after_result_commit=later)
        is_py = lambda r: (r.endswith('.py') and r.startswith(('experiments/', 'verifier/'))) or rows[r]['how'] == ['import scan']
        data = {r: v for r, v in rows.items() if not is_py(r)}
        res[a['id']] = dict(
            module=a['module'], result_commit=a['result_commit'], declared=sorted(decl), reads=rows,
            code_imported=sorted(r for r in rows if r.endswith('.py')),
            import_scans=sorted(r for r in rows if rows[r]['how'] == ['import scan']),
            code_not_declared=sorted(r for r in rows if r.endswith('.py') and not rows[r]['declared']),
            data_reads=len(data), data_by_state=dict(Counter(v['state'] for v in data.values())),
            declared_not_read=sorted(d for d in decl if not any(r == d or r.startswith(d.rstrip('/') + '/') for r in rows)),
            read_not_declared=sorted(r for r, v in data.items() if not v['declared']),
            implicit_or_missing=sorted(r for r, v in rows.items() if v['state'].startswith(('directory (implicit)', 'absent', 'ignored', 'untracked'))),
            added_after_result_commit=sorted(r for r, v in rows.items() if v['added_after_result_commit']),
            subprocesses=dict(Counter(e.split(' ')[0] + ' ' + (e.split(' ')[1] if len(e.split(' ')) > 1 else '') for e in execs)),
            outside_repository=dict(outside), output_in_tmp_equals_tracked=same_output)
    summ = dict(pin=pin, tracked_tree_clean=dirty == '',
                audits={k: {f: v[f] for f in ('code_imported', 'code_not_declared', 'data_reads', 'data_by_state', 'declared_not_read', 'read_not_declared', 'implicit_or_missing',
                                              'added_after_result_commit', 'subprocesses', 'outside_repository', 'output_in_tmp_equals_tracked')}
                        for k, v in res.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reads.json').write_text(json.dumps(dict(summary=summ, audits=res), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
