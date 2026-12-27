"""A27-07: the corrected report checks replayed in an isolated, moved copy.
Commands (each run inside the copy, with GIT_DIR set to the copy's own bare object database):
  computation    L26-06 report --check (read-only) and build (to a temporary directory),
                 A27-01 saved-record check of the committed L26-01 export, A27-02 named-check check of the report
  source links   A27-03 check of the four linked tables (rebuilt from their sources),
                 and the 16 report links resolved in the copy: present, and the blob A27-04 recorded
1. Trace: the five commands run once in the repository with every Python process traced (the L26-04 audit-hook
   sitecustomize, imported unchanged); the copy holds exactly the tracked files they open, the 16 linked files and the
   A27-04 file list, and a bare Git database with exactly the objects that resolve the traced `commit:path`
   references (commits, trees along each path, blobs), moved in with pack-objects / unpack-objects.
2. Four copies, each built in one directory and then moved (renamed, under another parent, with spaces):
     all tables                 unchanged
     one omitted table          l26-03-exclusions/memberships.csv removed
     one changed table          l26-03-exclusions/overruns.csv, a sum 12.156 -> 12.157
     one missing historical blob  the D17-01 runs.jsonl blob removed from the database
   Every file of the copy and the database object list are hashed before and after the runs.
Exit codes and row statuses are recorded for each command; no file contents are returned.
Outputs: experiments/results/a27-07-isolated/{results.json, files.json}
Run from the repository root with Git history available: python3 -B -m experiments.claude_a27_07_isolated
Written by Opus (Claude Opus 5.5) for todo.md task A27-07.
"""
import csv
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_l26_04_replay_scope.py':
           '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d',
           'experiments/claude_l26_06_report.py': '29b38c47823b19915f65f40fab0faebd95625694c61643866605b56bce0aea82',
           'experiments/claude_a27_01_record.py': 'cf69aa02431e008d9f67b4a32eabf9e9e8cd88f923933f5e8ef154c92d6b4bee',
           'experiments/claude_a27_02_checks.py': '3a2bcaa74628dcb52f216ea9bcefc2d2f52547a214d8a3d3d2e63e82c245a0b3',
           'experiments/claude_a27_03_tables.py': '2096bd987f780be04b826dfd16d173e6d8295873eef01bead595660603110acf'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_l26_04_replay_scope as l4  # noqa: E402

R = 'experiments/results'
REPORT = f'{R}/l26-06-report'
OUT = Path(R) / 'a27-07-isolated'
FILES = (f'{R}/a27-04-links/files.csv', '7edab120ba6c6a6698fd6e683c76493ed2a3dcac7fcd77c74e95907a7bd96bfd')
OMIT_TABLE = f'{R}/l26-03-exclusions/memberships.csv'
CHANGE_TABLE = f'{R}/l26-03-exclusions/overruns.csv'
MISSING_LOG = 'experiments/results/d17-01-ag1-repeats/runs.jsonl'
COMMANDS = {  # name -> (group, module args; '{out}' becomes a temporary directory)
    'L26-06 report --check': ('computation', ['experiments.claude_l26_06_report', '--check']),
    'L26-06 report build': ('computation', ['experiments.claude_l26_06_report', '--out', '{out}']),
    'A27-01 saved record': ('computation', ['experiments.claude_a27_01_record', '--out', '{out}']),
    'A27-02 named checks': ('computation', ['experiments.claude_a27_02_checks', '--out', '{out}']),
    'A27-03 linked tables': ('source links', ['experiments.claude_a27_03_tables', '--out', '{out}']),
}


def git(*args, data=None, env=None):
    return subprocess.run(['git', *args], input=data, capture_output=True, check=True, env=env).stdout


def blob(p):
    b = Path(p).read_bytes()
    return sha1(b'blob %d\0' % len(b) + b).hexdigest()


def objects(revs):
    """{object id: kind} resolving each 'commit:path' reference: the commit, the trees along the path, the blob."""
    kinds, blobs = {}, {}
    for rev in revs:
        c, path = rev.split(':', 1)
        kinds[git('rev-parse', c).decode().strip()] = 'commit'
        for p in [str(x) for x in PurePosixPath(path).parents]:
            kinds[git('rev-parse', f'{c}^{{tree}}' if p == '.' else f'{c}:{p}').decode().strip()] = 'tree'
        b = git('rev-parse', rev).decode().strip()
        kinds[b], blobs[rev] = 'blob', b
    return kinds, blobs


def hashes(d):
    return {str(f.relative_to(d)): sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file()}


def links(work, recorded):
    """The 16 report links resolved in the copy against the report directory (Markdown) and A27-04's blobs."""
    md = (work / REPORT / 'report.md').read_text()
    paths = sorted({os.path.normpath(os.path.join(REPORT, x)) for x in re.findall(r'\]\((\.\./[^)]*)\)', md)})
    res = {}
    for p in paths:
        q = work / p
        res[p] = 'absent' if not q.is_file() else 'ok' if blob(q) == recorded.get(p) else 'blob differs from A27-04'
    st = set(res.values())
    return dict(exit=1 if 'blob differs from A27-04' in st else 2 if 'absent' in st else 0, links=len(res),
                not_ok={p: s for p, s in res.items() if s != 'ok'})


def statuses(name, out):
    """Row or table statuses from a command's outputs."""
    if name == 'L26-06 report build':
        return {r['population']: r['status'] for r in json.loads((out / 'report.json').read_text())['rows']}
    if name == 'A27-01 saved record':
        return {r['population'].split(' (')[0]: r['status']
                for r in json.loads((out / 'report.json').read_text())['rows']}
    if name == 'A27-02 named checks':
        rows = list(csv.DictReader(io.StringIO((out / 'claims.csv').read_text())))
        checks = list(csv.DictReader(io.StringIO((out / 'checks.csv').read_text())))
        return dict(rows={r['population']: r['row_status'] for r in rows},
                    checks={v: sum(c['verdict'] == v for c in checks) for v in sorted({c['verdict'] for c in checks})})
    if name == 'A27-03 linked tables':
        return {t.split('/')[-1]: v['status'] for t, v in json.loads((out / 'findings.json').read_text())
                ['tables'].items()}
    return None


def run_all(work, env, tmp, recorded):
    res = {}
    for name, (group, args) in COMMANDS.items():
        out = tmp / f'{name} out'
        a = [x.replace('{out}', str(out)) for x in args]
        p = subprocess.run([sys.executable, '-B', '-m', *a], cwd=work, capture_output=True, text=True, env=env)
        r = dict(group=group, exit=p.returncode, traceback='Traceback' in p.stderr)
        if name == 'L26-06 report --check':
            r['says'] = p.stdout.strip().splitlines()[-1]
        elif out.is_dir():
            r['statuses'] = statuses(name, out)
            shutil.rmtree(out)
        res[name] = r
    res['report links'] = dict(group='source links', **links(work, recorded))
    return res


def main():
    for p, h in (FILES,):
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    recorded = {r['path']: r['blob'] for r in csv.DictReader(io.StringIO(Path(FILES[0]).read_text()))}
    tracked = set(git('ls-files', 'experiments').decode().split('\n'))
    tmp = Path(tempfile.mkdtemp(prefix='a27-07-')).resolve()
    try:
        # 1. trace in the repository
        traces = {}
        for name, (_, args) in COMMANDS.items():
            a = [x.replace('{out}', str(tmp / f'trace {len(traces)}')) for x in args]
            traces[name] = l4.traced(tmp, f't{len(traces)}', a)
        assert all(t['exit'] == 0 for t in traces.values()), {k: t['exit'] for k, t in traces.items()}
        opened = set().union(*(set(t['opened']) for t in traces.values()))
        files = sorted((opened & tracked) | set(recorded) | {FILES[0]})
        revs = sorted(set().union(*(set(t['revisions']) for t in traces.values())))
        kinds, blobs = objects(revs)
        missing_rev = next(r for r in revs if r.endswith(':' + MISSING_LOG))

        def build(where, omit=None):
            work = where / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            db = where / 'history.git'
            git('init', '--bare', '-q', str(db))
            keep = sorted(o for o in kinds if o != omit)
            git('--git-dir', str(db), 'unpack-objects', '-q',
                data=git('pack-objects', '--stdout', data=('\n'.join(keep) + '\n').encode()))
            return work, db

        def objects_in(db):
            return sorted(git('--git-dir', str(db), 'cat-file', '--batch-all-objects',
                              '--batch-check=%(objectname)').decode().split())

        scenarios = {'all tables': None, 'one omitted table': ('remove', OMIT_TABLE),
                     'one changed table': ('change', CHANGE_TABLE), 'one missing historical blob': ('blob', None)}
        results = {}
        for label, edit in scenarios.items():
            first = tmp / 'built here' / label
            work, db = build(first, omit=blobs[missing_rev] if edit and edit[0] == 'blob' else None)
            if edit and edit[0] == 'remove':
                (work / edit[1]).unlink()
            elif edit and edit[0] == 'change':
                b = (work / edit[1]).read_bytes()
                assert b.count(b',12.156,') == 1
                (work / edit[1]).write_bytes(b.replace(b',12.156,', b',12.157,'))
            moved = tmp / 'moved elsewhere' / f'{label} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            before, objs = hashes(work), objects_in(db)
            env = dict(os.environ, GIT_DIR=str(db))
            env.pop('PYTHONPATH', None)
            res = run_all(work, env, tmp, recorded)
            results[label] = dict(
                edit={'remove': f'{OMIT_TABLE} removed', 'change': f'{CHANGE_TABLE}: sum 12.156 -> 12.157',
                      'blob': f'blob of {missing_rev} ({blobs[missing_rev]}) omitted from the database'}.get(
                          edit[0]) if edit else 'none',
                files=len(before), objects=len(objs), commands=res,
                input_tree_preserved=hashes(work) == before and objects_in(db) == objs)
    finally:
        shutil.rmtree(tmp)

    OUT.mkdir(parents=True, exist_ok=True)
    sizes = {f: Path(f).stat().st_size for f in files}
    (OUT / 'files.json').write_text(json.dumps(dict(
        task='A27-07', modules=MODULES, count=len(files), bytes=sum(sizes.values()),
        files={f: dict(bytes=sizes[f], blob=blob(f)) for f in files},
        linked_not_opened=sorted(set(recorded) - opened), opened_not_linked=len(set(files) - set(recorded)),
        revisions=revs, objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
        traced={k: dict(exit=t['exit'], processes=t['processes'], files=len(set(t['opened']) & tracked),
                        revisions=len(t['revisions'])) for k, t in traces.items()}), indent=1, sort_keys=True)
        + '\n')
    (OUT / 'results.json').write_text(json.dumps(dict(task='A27-07', modules=MODULES, results=results), indent=1,
                                                 sort_keys=True, ensure_ascii=False) + '\n')
    print('files', len(files), sum(sizes.values()), 'objects', {k: sum(v == k for v in kinds.values())
                                                                for k in ('commit', 'tree', 'blob')})
    for label, r in results.items():
        print('##', label, '| preserved', r['input_tree_preserved'])
        for n, c in r['commands'].items():
            st = c.get('statuses') or c.get('not_ok') or c.get('says', '')
            if isinstance(st, dict) and 'rows' in st:
                st = dict(rows=sorted(set(st['rows'].values())), checks=st['checks'])
            elif isinstance(st, dict):
                st = {k: v for k, v in st.items()} if len(st) <= 4 else sorted(set(st.values()))
            print(f"   {c['group'][:5]} {n}: exit {c['exit']}{' TRACEBACK' if c.get('traceback') else ''} {st}")


if __name__ == '__main__':
    main()
