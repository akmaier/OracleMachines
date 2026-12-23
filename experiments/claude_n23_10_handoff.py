"""N23-10: the N23 handoff checked in small isolated exports, serially.
Per finished N23 row (status 'Ready for review' in todo.md at the pin):
  command    the row's command, `python3 -m <module>` (from its doc), with the arguments its __main__ block passes;
  pin        the last commit that changed the row's tracked output;
  deps       step 1, trace: the module runs in this checkout with its OUT redirected to a temporary directory, under an
             audit hook (open, listdir, scandir, subprocess) and an os.stat wrapper; the repository modules in
             sys.modules are added; tracked paths at the pin are kept (transitive: everything read in-process, including
             imported modules); git subprocesses are listed (they need the object store, which a shared clone has);
  export     step 2: a sparse `git clone --shared` at the pin holding exactly those tracked paths plus the row's
             output (the smallest export sufficient for the traced reads), with reads of host paths outside the
             repository, the interpreter and the temporary directory refused;
  checks     reported separately: file presence (every dependency exists at the pin, `git cat-file -e`), command
             success (exit status of the command run unchanged in the export; the actual error on failure) and output
             identity (the output the command wrote in the export, byte-compared with the tracked output at the pin;
             JSON leaf differences listed when not identical).
Rows not ready at the pin are listed as incomplete, with their status, and not run.
The clones share the object store by reference and are removed afterwards; nothing in this checkout is written
except this row's output.
Output: experiments/results/n23-10-handoff/handoff.json.
Run from the repository root: python3 -m experiments.claude_n23_10_handoff     (serial; about 30 min with N23-04)
Written by Opus (Claude Opus 5.5) for todo.md task N23-10.
"""
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from experiments.claude_n23_04_dependency_inventory import diff

ROOT = Path.cwd().resolve()
OUT = Path('experiments/results/n23-10-handoff')
ROWS = {
    'N23-01': ('experiments.claude_n23_01_digest_validation', 'experiments/results/n23-01-digest-validation/validation.json', []),
    'N23-02': ('experiments.claude_n23_02_label_split', 'experiments/results/n23-02-label-split/split.json', []),
    'N23-03': ('experiments.claude_n23_03_w1_portable', 'experiments/results/n23-03-w1-portable/portable.json', []),
    'N23-04': ('experiments.claude_n23_04_dependency_inventory', 'experiments/results/n23-04-dependency-inventory/inventory.json', []),
    'N23-05': ('experiments.claude_n23_05_k20_22_claims', 'experiments/results/n23-05-k20-22-claims/claims.json', []),
    'N23-06': ('experiments.claude_n23_06_copy_targets', 'experiments/results/n23-06-copy-targets/targets.json', []),
    'N23-07': ('experiments.claude_n23_07_arm_provenance', 'experiments/results/n23-07-arm-provenance/provenance.json', []),
    'N23-08': ('experiments.claude_n23_08_source_scope', 'experiments/results/n23-08-source-scope/scope.json', []),
    'N23-09': ('experiments.claude_n23_09_timing_records', 'experiments/results/n23-09-timing-records/records.json', []),
}
TRACE = r'''
import importlib, json, os, sys, tempfile
root, mod, out, log = sys.argv[1:5]
sys.path.insert(0, root)
ev = []
def hook(name, args):
    if name == "open" and args and isinstance(args[0], (str, os.PathLike)):
        ev.append(os.path.abspath(os.fspath(args[0])))
    elif name in ("os.listdir", "os.scandir") and args and isinstance(args[0], (str, os.PathLike)):
        ev.append(os.path.abspath(os.fspath(args[0])))
    elif name == "subprocess.Popen":
        ev.append("EXEC " + (" ".join(map(str, args[1]))[:200] if len(args) > 1 and isinstance(args[1], (list, tuple)) else str(args[0])))
_stat = os.stat
def stat(p, *a, **k):
    if isinstance(p, (str, os.PathLike)):
        ev.append(os.path.abspath(os.fspath(p)))
    return _stat(p, *a, **k)
sys.addaudithook(hook)
m = importlib.import_module(mod)
os.stat = stat
from pathlib import Path
m.OUT = Path(out)
import io, contextlib, inspect
with contextlib.redirect_stdout(io.StringIO()):
    m.main([]) if inspect.signature(m.main).parameters else m.main()
os.stat = _stat
mods = [os.path.abspath(f) for f in (getattr(x, "__file__", None) for x in list(sys.modules.values())) if f]
json.dump(dict(paths=ev, modules=mods), open(log, "w"))
'''
DENY = r'''
import os, runpy, sys, tempfile
root = os.getcwd()
allow = tuple({sys.prefix, sys.base_prefix, os.path.realpath(sys.base_prefix), "/usr/", "/System/", "/dev/", "/etc/", "/private/etc/",
               "/Library/", tempfile.gettempdir(), os.path.realpath(tempfile.gettempdir())})
def host(p):
    a = os.path.abspath(p)
    if a == "/" or any(t.startswith(a.rstrip("/") + "/") for t in (root,) + allow):
        return False
    return not (a == root or a.startswith(root + os.sep) or a.startswith(allow) or "/site-packages/" in a or "/lib/python" in a)
def hook(name, args):
    if name in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, os.PathLike)) and host(os.fspath(args[0])):
        raise FileNotFoundError(2, "refused host path", os.fspath(args[0]))
sys.addaudithook(hook)
sys.argv = [sys.argv[1]]
sys.path.insert(0, root)
runpy.run_module(sys.argv[0], run_name="__main__")
'''


def git(*a, cwd=ROOT, check=True):
    p = subprocess.run(['git', *a], capture_output=True, cwd=cwd)
    if check and p.returncode:
        raise RuntimeError(p.stderr.decode()[-400:])
    return p.stdout


def statuses(pin):
    text = git('show', f'{pin}:todo.md').decode()
    out = {}
    for line in text.splitlines():
        m = re.match(r'\| (N23-\d\d) \|.*\| ([^|]*) \|$', line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def trace(mod):
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / 'log.json'
        p = subprocess.run([sys.executable, '-I', '-c', TRACE, str(ROOT), mod, str(Path(tmp) / 'out'), str(log)], cwd=ROOT, capture_output=True, text=True)
        if p.returncode:
            return None, p.stderr[-400:]
        d = json.loads(log.read_text())
    root = str(ROOT)
    paths, execs = set(), Counter()
    for e in d['paths'] + d['modules']:
        if e.startswith('EXEC '):
            execs[' '.join(e.split()[1:3])] += 1
        elif e.startswith(root + os.sep):
            rel = os.path.relpath(e, root)
            if not rel.startswith('.git') and '__pycache__' not in rel:
                paths.add(rel)
    return dict(paths=paths, git=dict(sorted((k, v) for k, v in execs.items() if k.startswith('git')))), None


def main():
    head = git('rev-parse', 'HEAD').decode().strip()
    st = statuses(head)
    rows = {}
    for rid, (mod, out, _) in ROWS.items():
        status = st.get(rid, 'absent')
        if not status.startswith('Ready for review'):
            rows[rid] = dict(status=status.split(' · ')[0], run=False)
            continue
        pin = git('log', '-1', '--format=%H', '--', out).decode().strip()
        tr, err = trace(mod)
        if tr is None:
            rows[rid] = dict(status='Ready for review', pin=pin, trace_error=err)
            continue
        tracked = set(git('ls-tree', '-r', '--name-only', pin).decode().splitlines())
        deps = sorted(p for p in tr['paths'] if p in tracked and p != out)
        absent = [p for p in deps if subprocess.run(['git', 'cat-file', '-e', f'{pin}:{p}'], cwd=ROOT).returncode != 0]
        untracked_reads = sorted(p for p in tr['paths'] if p not in tracked and not any(t.startswith(p + '/') for t in tracked) and os.path.exists(ROOT / p))
        wt = Path(tempfile.mkdtemp(prefix='n2310-'))
        shutil.rmtree(wt)
        try:
            git('clone', '--quiet', '--shared', '--no-checkout', str(ROOT), str(wt))
            git('sparse-checkout', 'set', '--no-cone', *['/' + p for p in deps + [out]], cwd=wt)
            git('checkout', '--quiet', '--detach', pin, cwd=wt)
            present = all((wt / p).exists() for p in deps)
            p = subprocess.run([sys.executable, '-c', DENY, mod], cwd=wt, capture_output=True, text=True, timeout=3600)
            ok = p.returncode == 0
            err = None if ok else (p.stderr.strip().splitlines() or ['(no stderr)'])[-1][:300].replace(str(wt), '<export>')
            new = (wt / out).read_bytes() if (wt / out).exists() else None
        finally:
            shutil.rmtree(wt, ignore_errors=True)
        old = git('show', f'{pin}:{out}')
        same = new == old
        d = None
        if not same and new is not None:
            try:
                d = diff(json.loads(new), json.loads(old))
            except ValueError:
                d = 'not JSON'
        rows[rid] = dict(status='Ready for review', command=f'python3 -m {mod}', pin=pin, output=out, dependencies=deps,
                         dependency_count=len(deps), git_subprocesses=tr['git'], untracked_reads_in_checkout=untracked_reads,
                         files_present_at_pin=not absent, absent_at_pin=absent, files_present_in_export=present,
                         command_succeeded=ok, error=err, output_identical=same, output_difference=d)
    summ = dict(head=head, rows={k: ({'status': v['status'], 'run': False} if not v.get('pin') else
                                     dict(pin=v['pin'][:9], dependencies=v.get('dependency_count'), files_present=v.get('files_present_at_pin'),
                                          command_succeeded=v.get('command_succeeded'), output_identical=v.get('output_identical'),
                                          error=v.get('error') or v.get('trace_error'))) for k, v in rows.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'handoff.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
