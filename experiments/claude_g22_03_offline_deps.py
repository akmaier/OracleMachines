"""G22-03: the complete dependency list of E21-11's offline replay, measured -- what is required versus merely read.
F21-09 listed 31 hashed paths; the midnight review found E21-11 also needs its expected output file
(experiments/results/e21-11-offline-check/expected.json) and that the restore routine reads every *.gz in the dec17
evidence directory, ten of which are not needed (but a corrupt one breaks the run).
trace: one E21-11 run with a sitecustomize audit hook (via PYTHONPATH, so every child Python -- the v11 / verify_model
  checkers and CPU probes -- is traced too) logging 'open' events and directory listings ('os.scandir', 'os.listdir');
  kept: regular files inside the checkout outside .git / __pycache__ = READ set; listed directories = LISTED set.
classify: a disposable checkout (temporary `git init`, one commit) holding exactly the READ set; the positive run must
  PASS with E21-11's expected output digest. Then leave-one-out: for every READ file, a fresh copy without it, E21-11
  run; REQUIRED when the run fails or its output digest changes, otherwise MERELY READ (read when present; absence leaves
  the result unchanged). Directories whose listing feeds the run are reported with the files read from them.
controls (in fresh copies of the READ set): missing -- expected.json removed; wrong output -- output_summary_sha256 in
  expected.json set to 64 zeros; bad gzip -- one MERELY READ .gz replaced by non-gzip bytes; each must fail and the
  failure text is kept.
Output: experiments/results/g22-03-offline-deps/deps.json (required / merely read, each with sha256, F21-09 membership)
and controls.json. Bytecode writes are disabled in every run (PYTHONDONTWRITEBYTECODE=1).
Run from the repository root: python3 -m experiments.claude_g22_03_offline_deps        (then: ... joint)
Written by Opus (Claude Opus 5.5) for todo.md task G22-03.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

OUT = Path('experiments/results/g22-03-offline-deps')
EXPECTED = 'experiments/results/e21-11-offline-check/expected.json'
HOOK = r'''
import os, sys
_log = os.environ.get('G2203_LOG')
if _log:
    _f = open(_log, 'a', buffering=1)                # opened once, before the hook is installed
    _busy = [False]

    def _hook(ev, args):
        if _busy[0] or ev not in ('open', 'os.scandir', 'os.listdir') or not args:
            return
        a = args[0] if args[0] is not None else '.'
        if not isinstance(a, (str, bytes, os.PathLike)):        # file descriptors
            return
        _busy[0] = True
        try:
            _f.write(os.path.abspath(os.fsdecode(a)) + ('' if ev == 'open' else '\tDIR') + '\n')
        except Exception:
            pass
        finally:
            _busy[0] = False
    sys.addaudithook(_hook)
    import atexit

    def _mods():                                     # imports are not 'open' events: record every loaded module's file
        _busy[0] = True
        for m in list(sys.modules.values()):
            f = getattr(m, '__file__', None)
            if f:
                _f.write(os.path.abspath(f) + '\n')
        _f.flush()
    atexit.register(_mods)
'''


def env_for(extra=None):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    e.pop('PYTHONPATH', None)
    if extra:
        e.update(extra)
    return e


def e21_11(cwd, env):
    pr = subprocess.run([sys.executable, '-m', 'experiments.claude_e21_11_offline_check'], cwd=cwd, capture_output=True, text=True, env=env)
    last = (pr.stdout.strip().splitlines() or [''])[-1]
    err = (pr.stderr.strip().splitlines() or [''])[-1]
    return dict(rc=pr.returncode, out=last[:240], err=err[:240])


def trace():
    root = Path.cwd().resolve()
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / 'sitecustomize.py').write_text(HOOK)
        log = Path(t) / 'open.log'
        r = e21_11(root, env_for({'PYTHONPATH': t, 'G2203_LOG': str(log)}))
        lines = log.read_text().splitlines() if log.exists() else []
    files, dirs = set(), set()
    for l in lines:
        p, _, kind = l.partition('\t')
        try:
            rel = Path(p).resolve().relative_to(root)
        except ValueError:
            continue
        s = str(rel)
        if s.startswith('.git') or '__pycache__' in s:
            continue
        if kind == 'DIR':
            dirs.add(s)
        elif (root / rel).is_file():
            files.add(s)
    return r, sorted(files), sorted(dirs)


def copy_of(files, dst, skip=(), edit=None):
    for f in files:
        if f in skip:
            continue
        q = Path(dst) / f
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, q)
    if edit:
        edit(Path(dst))
    g = lambda *a: subprocess.run(['git', *a], cwd=dst, capture_output=True, text=True, check=True)
    g('init', '-q')
    g('add', '-A')
    g('-c', 'user.name=g22-03', '-c', 'user.email=g22-03@invalid', 'commit', '-qm', 'subset')


def run_in_copy(files, skip=(), edit=None):
    with tempfile.TemporaryDirectory() as d:
        copy_of(files, d, skip, edit)
        return e21_11(d, env_for())


def main():
    exp = json.loads(Path(EXPECTED).read_text())['output_summary_sha256']
    f09 = set(json.loads(Path('experiments/results/f21-09-dependencies/deps.json').read_text())['deps'])
    r0, files, dirs = trace()
    assert r0['rc'] == 0, r0
    ok_run = lambda r: r['rc'] == 0 and exp in r['out']
    pos = run_in_copy(files)
    assert ok_run(pos), ('the READ set alone does not reproduce the run; leave-one-out would be meaningless', pos)
    with ThreadPoolExecutor(4) as ex:
        loo = dict(zip(files, ex.map(lambda f: run_in_copy(files, skip={f}), files)))
    req = [f for f in files if not ok_run(loo[f])]
    opt = [f for f in files if ok_run(loo[f])]
    rec = lambda f: dict(path=f, sha256=sha256(Path(f).read_bytes()).hexdigest(), size=Path(f).stat().st_size, in_f21_09=f in f09)
    listed = {d: sorted(f for f in files if str(Path(f).parent) == d) for d in dirs}
    gz_opt = next((f for f in opt if f.endswith('.gz')), None)

    def zero(d):
        p = d / EXPECTED
        j = json.loads(p.read_text())
        j['output_summary_sha256'] = '0' * 64
        p.write_text(json.dumps(j, indent=1) + '\n')

    def badgz(d):
        (d / gz_opt).write_bytes(b'this is not gzip data\n')
    controls = dict(positive=pos, missing_expected=run_in_copy(files, skip={EXPECTED}), wrong_output_digest=run_in_copy(files, edit=zero),
                    bad_gzip=dict(file=gz_opt, **run_in_copy(files, edit=badgz)) if gz_opt else None)
    summ = dict(traced_run=r0, read=len(files), required=len(req), merely_read=len(opt), positive_subset_pass=ok_run(pos),
                f21_09_listed=len(f09), required_not_in_f21_09=[f for f in req if f not in f09],
                f21_09_not_read=sorted(f09 - set(files)), f21_09_merely_read=[f for f in opt if f in f09],
                listed_directories={d: len(v) for d, v in listed.items()},
                controls_fail_as_expected=dict(missing_expected=controls['missing_expected']['rc'] != 0,
                                               wrong_output_digest=controls['wrong_output_digest']['rc'] != 0,
                                               bad_gzip=bool(controls['bad_gzip']) and controls['bad_gzip']['rc'] != 0))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'deps.json').write_text(json.dumps(dict(expected_output_sha256=exp, required=[rec(f) for f in req], merely_read=[rec(f) for f in opt],
                                                   listed_directories=listed, leave_one_out={f: loo[f] for f in files}), indent=1) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(controls, indent=1) + '\n')
    (OUT / 'summary.json').write_text(json.dumps(summ, indent=1) + '\n')
    print(json.dumps(summ, indent=1))


def joint():
    """Addendum after the first run: leave-one-out cannot see redundancy among byte-identical files. Group the MERELY READ
    .gz files by the digest of their decompressed bytes; then run (a) REQUIRED alone, (b) REQUIRED plus one member of
    every group, (c) for every group, all files except that whole group. A group whose removal fails is required as a
    group (any one member suffices); a group whose removal passes is merely read."""
    import gzip
    d = json.loads((OUT / 'deps.json').read_text())
    exp = d['expected_output_sha256']
    req = [r['path'] for r in d['required']]
    opt = [r['path'] for r in d['merely_read']]
    groups = {}
    for f in opt:
        k = sha256(gzip.decompress(Path(f).read_bytes())).hexdigest() if f.endswith('.gz') else sha256(Path(f).read_bytes()).hexdigest()
        groups.setdefault(k, []).append(f)
    ok_run = lambda r: r['rc'] == 0 and exp in r['out']
    allf = req + opt
    a = run_in_copy(req)
    b = run_in_copy(req + [g[0] for g in groups.values()])
    with ThreadPoolExecutor(4) as ex:
        c = dict(zip(groups, ex.map(lambda k: run_in_copy(allf, skip=set(groups[k])), groups)))
    res = dict(required_alone=dict(ok=ok_run(a), **a), required_plus_one_per_group=dict(ok=ok_run(b), **b),
               groups=[dict(content_sha256=k, files=v, removing_the_group=dict(ok=ok_run(c[k]), **c[k]),
                            status='required as a group (any one member suffices)' if not ok_run(c[k]) else 'merely read') for k, v in groups.items()])
    res['minimal_portable_set'] = req + [g['files'][0] for g in res['groups'] if not g['removing_the_group']['ok']]
    res['minimal_portable_set_size'] = len(res['minimal_portable_set'])
    m = run_in_copy(res['minimal_portable_set'])
    res['minimal_portable_set_run'] = dict(ok=ok_run(m), **m)
    (OUT / 'joint.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'minimal_portable_set'}, indent=1))


if __name__ == '__main__':
    joint() if sys.argv[1:] == ['joint'] else main()
