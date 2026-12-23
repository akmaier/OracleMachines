"""N23-04: a corrected dependency inventory for the M23 rows, in a separate audit; M23-12's preliminary index is read
at its checkpoint (dd15e053d) and left unchanged.
Categories, per row:
  tracked     repository files the row reads, checked at the pin without a checkout (`git ls-tree -r -t`);
  history     Git object store and history beyond the tree: git subprocesses and the commits they name;
  imports     repository modules imported (transitively, by `ast` over the pin's blobs) that the index does not declare;
  host, required   files outside the tracked tree without which the command fails;
  host, optional   files outside the tracked tree whose absence changes only a host-observation part of the output.
Paths:  every path in the preliminary index (paths_resolve, all rows) is checked at dd15e053d by type (blob / tree).
Static: for all 12 rows, the module's transitive repository imports and its git subcommands (from the source).
Demonstration for M23-02, M23-08, M23-11, each run unchanged three ways with its OUT redirected to a temporary
directory (main() called as its own __main__ block does):
  full      this checkout, traced (open / listdir / scandir / stat / subprocess, repository modules from sys.modules);
  declared  a sparse clone (`git clone --shared`, objects by reference, own config) at dd15e053d holding only the index's declared paths for the row, with every read of
            a host path outside the repository, the interpreter and the temporary directory refused (FileNotFoundError);
  traced    the same clone plus every tracked path and repository module that 'full' read.
The clone carries no ignored or untracked file and shares only the object store; it is removed afterwards.
Outcome per run: completed or the exception; output compared with the 'full' run by JSON leaf path (the pin
field, which differs by construction, is ignored).
Output: experiments/results/n23-04-dependency-inventory/inventory.json.
Run from the repository root: python3 -m experiments.claude_n23_04_dependency_inventory    (about 12 min; serial)
Written by Opus (Claude Opus 5.5) for todo.md task N23-04.
"""
import ast
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path.cwd().resolve()
OUT = Path('experiments/results/n23-04-dependency-inventory')
PIN = 'dd15e053df56469747e402a2360678e0790a618b'
INDEX = 'experiments/results/m23-12-index/index.json'
DEMO = {'M23-02': 'experiments.claude_m23_02_w1_clean', 'M23-08': 'experiments.claude_m23_08_name_only_proofs',
        'M23-11': 'experiments.claude_m23_11_read_paths'}
CHILD = r'''
import importlib, inspect, json, os, sys, tempfile, traceback
root, mod, out, log, deny = sys.argv[1:6]
deny = deny == "1"
sys.path.insert(0, root)
allow = tuple(p for p in {sys.prefix, sys.base_prefix, os.path.realpath(sys.base_prefix), "/usr/", "/System/", "/dev/", "/etc/", "/private/etc/",
                          "/Library/", os.path.realpath(tempfile.gettempdir()), tempfile.gettempdir(), "/private" + tempfile.gettempdir()} if p)
ev, refused = [], []
def host(p):
    a = os.path.abspath(p)
    anc = a == "/" or any(t.startswith(a.rstrip("/") + "/") for t in (root,) + allow)
    return not (anc or a == root or a.startswith(root + os.sep) or a.startswith(allow) or "/site-packages/" in a or "/lib/python" in a)
def hook(name, args):
    p = None
    if name == "open" and args and isinstance(args[0], (str, os.PathLike)):
        p = os.path.abspath(os.fspath(args[0])); ev.append(("open", p))
    elif name in ("os.listdir", "os.scandir") and args and isinstance(args[0], (str, os.PathLike)):
        p = os.path.abspath(os.fspath(args[0])); ev.append(("list", p))
    elif name == "subprocess.Popen":
        ev.append(("exec", " ".join(map(str, args[1]))[:300] if len(args) > 1 and isinstance(args[1], (list, tuple)) else str(args[0])))
    if deny and p is not None and host(p):
        refused.append(os.path.abspath(p)); raise FileNotFoundError(2, "refused host path", p)
_stat, _lstat = os.stat, os.lstat
def mk(f):
    def g(p, *a, **k):
        if isinstance(p, (str, os.PathLike)):
            q = os.path.abspath(os.fspath(p)); ev.append(("stat", q))
            if deny and host(q):
                refused.append(os.path.abspath(q)); raise FileNotFoundError(2, "refused host path", q)
        return f(p, *a, **k)
    return g
sys.addaudithook(hook)
status = "completed"
try:
    m = importlib.import_module(mod)
    os.stat, os.lstat = mk(_stat), mk(_lstat)
    from pathlib import Path
    m.OUT = Path(out)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        if inspect.signature(m.main).parameters:
            m.main(getattr(m, "PIN", None) or getattr(m, "BASE"))
        else:
            m.main()
except BaseException as e:
    status = type(e).__name__ + ": " + str(e)[:200]
    tb = traceback.extract_tb(e.__traceback__)
    status += " | at " + "; ".join(f"{os.path.relpath(f.filename, root) if f.filename.startswith(root) else os.path.basename(f.filename)}:{f.lineno}" for f in tb[-3:])
os.stat, os.lstat = _stat, _lstat
mods = sorted(os.path.relpath(os.path.abspath(f), root) for f in (getattr(mm, "__file__", None) for mm in list(sys.modules.values()))
              if f and os.path.abspath(f).startswith(root + os.sep))
json.dump(dict(status=status, events=ev, refused=sorted(set(refused)), modules=mods), open(log, "w"))
'''


def git(*a, cwd=ROOT, check=True):
    p = subprocess.run(['git', *a], capture_output=True, text=True, cwd=cwd)
    if check and p.returncode:
        raise RuntimeError(p.stderr)
    return p.stdout


def kind(p):
    """a host path by category only, never by name"""
    if p.startswith(('/private/tmp/', '/tmp/')):
        return 'scratch under /tmp'
    if p.startswith(str(Path.home())):
        return 'home directory'
    return 'other'


def tree(pin):
    out = {}
    for line in git('ls-tree', '-r', '-t', pin).splitlines():
        meta, path = line.split('\t', 1)
        out[path] = meta.split()[1]
    return out


def imports(pin, module_path, t, seen=None, top=True):
    """transitive repository imports of a module, from the pin's blobs"""
    seen = set() if seen is None else seen
    if module_path in seen or t.get(module_path) != 'blob':
        return seen
    seen.add(module_path)
    src = git('show', f'{pin}:{module_path}')
    for n in ast.walk(ast.parse(src)):
        names = []
        if isinstance(n, ast.Import):
            names = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module:
            names = [n.module] + [f'{n.module}.{a.name}' for a in n.names]
        for name in names:
            for cand in (name.replace('.', '/') + '.py', 'verifier/' + name + '.py'):
                if t.get(cand) == 'blob':
                    imports(pin, cand, t, seen, top=False)
    if top:
        # modules imported or run in child processes by dotted name ('experiments.claude_x'), in the row's own module only;
        # paths to .py files are read as data elsewhere and are not followed
        for m in re.findall(r"['\"](experiments\.[a-z0-9_]+)['\"]", src):
            cand = m.replace('.', '/') + '.py'
            if t.get(cand) == 'blob':
                imports(pin, cand, t, seen, top=False)
    return seen


def git_calls(src):
    subs = set(re.findall(r"git\(\s*'([a-z-]+)'", src)) | set(re.findall(r"\['git', '([a-z-]+)'", src))
    pins = set(re.findall(r"\b([0-9a-f]{9,40})\b", src))
    return sorted(subs), sorted(pins)


def leaves(x, pre=''):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f'{pre}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f'{pre}[{i}]')
    else:
        yield pre, x


def diff(a, b):
    if a is None or b is None:
        return None
    la, lb = dict(leaves(a)), dict(leaves(b))
    keys = sorted(k for k in set(la) | set(lb) if la.get(k, '<absent>') != lb.get(k, '<absent>') and not re.search(r'\.pin$', k))
    sections = Counter(re.split(r'[.\[]', k.lstrip('.'))[0] for k in keys)
    return dict(leaves_differing=len(keys), by_top_level=dict(sections), first=keys[:12])


def run(cwd, mod, deny):
    with tempfile.TemporaryDirectory() as tmp:
        out, log = Path(tmp) / 'out', Path(tmp) / 'log.json'
        subprocess.run([sys.executable, '-I', '-c', CHILD, str(cwd), mod, str(out), str(log), '1' if deny else '0'], cwd=cwd, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        r = json.loads(log.read_text())
        files = sorted(out.glob('*.json'))
        r['output'] = json.loads(files[0].read_bytes()) if files else None
    return r


def place(r, cwd, tracked):
    ins, host, execs = {}, Counter(), []
    root = str(Path(cwd).resolve())
    for how, p in r['events']:
        if how == 'exec':
            execs.append(p)
            continue
        a = os.path.abspath(os.path.join(root, p))
        if a == '/' or a == root or root.startswith(a.rstrip('/') + '/'):
            continue
        if a.startswith(root + os.sep):
            rel = os.path.relpath(a, root)
            if rel.startswith('.git') or '__pycache__' in rel or rel in ('.', 'experiments', 'verifier'):
                continue
            ins.setdefault(rel, set()).add(how)
        elif not (a.startswith((sys.prefix, sys.base_prefix, '/usr/', '/System/', '/dev/', '/Library/')) or '/lib/python' in a
                  or a.startswith((tempfile.gettempdir(), os.path.realpath(tempfile.gettempdir())))):
            host[a] += 1
    # names that exist neither in the working tree nor inside a tracked directory (a fixture's staging names, e.g.
    # object directories of a temporary repository) are counted, not listed
    tdirs = {t.rsplit('/', 1)[0] for t in tracked if '/' in t}
    staging = [rel for rel in ins if not os.path.exists(os.path.join(root, rel)) and rel not in tracked
               and (rel.rsplit('/', 1)[0] if '/' in rel else '') not in tdirs and not any(t.startswith(rel + '/') for t in tracked)]
    for rel in staging:
        del ins[rel]
    state = {}
    for rel in ins:
        if rel in tracked:
            state[rel] = 'tracked'
        else:
            under = next((t for t in tracked if t.startswith(rel + '/')), None)
            state[rel] = 'tracked directory' if under else 'not tracked'
    return ins, state, host, execs, len(staging)


def main():
    t = tree(PIN)
    idx = json.loads(git('show', f'{PIN}:{INDEX}'))
    listed = sorted({p for x in idx['index'] for p in x['paths_resolve']})
    path_check = {p: t.get(p, 'absent') for p in listed}
    static = {}
    for x in idx['index']:
        declared = set(x['modules']) | {d for d in (x['dependencies'] if isinstance(x['dependencies'], list) else [])}
        mods = sorted(set().union(*(imports(PIN, m, t) for m in x['modules'])) - set(x['modules'])) if x['modules'] else []
        srcs = ''.join(git('show', f'{PIN}:{m}') for m in x['modules'] if t.get(m) == 'blob')
        subs, pins = git_calls(srcs)
        static[x['id']] = dict(declared=sorted(declared), imported_repository_modules=mods,
                               imports_not_declared=[m for m in mods if m not in declared and not any(m.startswith(d.rstrip('/') + '/') for d in declared)],
                               git_subcommands=subs, commits_named=pins, index_data=x['data'], index_implicit=x['implicit'].get('kinds', []))
    tracked_now = set(git('ls-files').splitlines())
    demo = {}
    for rid, mod in DEMO.items():
        x = next(e for e in idx['index'] if e['id'] == rid)
        full = run(ROOT, mod, deny=False)
        ins, state, host, execs, staged = place(full, ROOT, tracked_now)
        declared = [p for p in list(x['modules']) + list(x['dependencies']) + list(x['results']) if t.get(p)]
        traced_extra = sorted(p for p, s in state.items() if s == 'tracked' and t.get(p) == 'blob')
        res = dict(full=dict(status=full['status'], tracked_reads=len([p for p, s in state.items() if s != 'not tracked']),
                             not_tracked_reads=sorted(p for p, s in state.items() if s == 'not tracked'),
                             host_reads=len(host), host_read_kinds=dict(Counter(kind(h) for h in host)), staging_names=staged,
                             git=dict(Counter(' '.join(e.split()[:2]) for e in execs if e.startswith('git'))),
                             children=sorted({e.split(' -c ')[0].split()[-1] if ' -c ' in e else e.split()[0] for e in execs if not e.startswith('git')}),
                             modules=full['modules']))
        for name, paths in (('declared', declared), ('traced', sorted(set(declared) | set(traced_extra) | set(full['modules'])))):
            wt = Path(tempfile.mkdtemp(prefix='n2304-'))
            shutil.rmtree(wt)
            git('clone', '--quiet', '--shared', '--no-checkout', str(ROOT), str(wt))
            try:
                git('sparse-checkout', 'set', '--no-cone', *['/' + p + ('/' if t[p] == 'tree' else '') for p in paths], cwd=wt)
                git('checkout', '--quiet', '--detach', PIN, cwd=wt)
                r = run(wt, mod, deny=True)
                _, st, _, _, _ = place(r, wt, set(git('ls-files', cwd=wt).splitlines()))
            finally:
                shutil.rmtree(wt)
            res[name] = dict(paths=len(paths), status=r['status'], refused_host_paths=len(r['refused']),
                             refused_kinds=dict(Counter(kind(p) for p in r['refused'])),
                             missing_in_clone=sorted(p for p, s in st.items() if s == 'not tracked')[:20],
                             output_vs_full=diff(r['output'], full['output']))
        demo[rid] = res
    summ = dict(pin=PIN, index_paths=len(listed), index_paths_by_type=dict(Counter(path_check.values())),
                index_rows_labelled_repository_only=idx['repository_only'],
                demonstration={k: dict(full=v['full']['status'], declared=v['declared']['status'], traced=v['traced']['status'],
                                       traced_output_differs=(v['traced']['output_vs_full'] or {}).get('leaves_differing')) for k, v in demo.items()},
                imports_not_declared={k: v['imports_not_declared'] for k, v in static.items() if v['imports_not_declared']},
                git_subcommands={k: v['git_subcommands'] for k, v in static.items() if v['git_subcommands']})
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(dict(summary=summ, path_check=path_check, static=static, demonstration=demo), indent=1) + '\n'
    # temporary clone paths and the interpreter path vary by run and host
    text = re.sub(r'/(?:private/)?var/folders/[^"\\ ]*?/n2304-[a-z0-9_]+', '<clone>', text).replace(sys.executable, '<python>')
    (OUT / 'inventory.json').write_text(text)
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
