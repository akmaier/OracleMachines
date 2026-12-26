"""L26-07: the L26-06 report in a clean moved copy that holds only the tracked files it needs and the history it reads.
1. Trace: the report command (`--check`) and the two-legacy status control are run in the repository with every Python
   process traced (the L26-04 audit-hook sitecustomize, imported unchanged): tracked files opened and Git revisions.
2. Clean copy: a new directory with exactly the traced files (copied byte for byte) and an isolated bare Git database
   holding exactly the objects that resolve the traced `commit:path` references (commits, the trees along each path,
   the blobs), moved in with git pack-objects / unpack-objects. Every run uses GIT_DIR=<that database>.
3. Runs, each in the canonical repository, in the clean copy and in the same copy after it is moved (renamed):
     report --check          read-only rebuild compared with the copy's own committed report
     report build            written to a temporary directory; the three outputs compared across locations
     two legacy copies       L26-05 status with --companion-changes = the I26-07 directory
   and in the moved copy with one required historical reference omitted (a log blob removed from the database).
   Every file of the copy is hashed before and after; JSON outputs are compared field by field, so any path or
   revision field that varies is named. Only hashes, counts, statuses and differing field names are recorded.
Outputs: experiments/results/l26-07-moved/{tests.json, files.json}
Run from the repository root: python3 -B -m experiments.claude_l26_07_moved
Written by Opus (Claude Opus 5.5) for todo.md task L26-07.
"""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_l26_04_replay_scope.py':
           '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d',
           'experiments/claude_l26_06_report.py': '29b38c47823b19915f65f40fab0faebd95625694c61643866605b56bce0aea82',
           'experiments/claude_l26_05_status.py': '848af7f5c518f2ea2c7cc0e3e0635cd9b7b5cb08db2db15d7de8c2d3522cb29f'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_l26_04_replay_scope as l4  # noqa: E402

R = Path('experiments/results')
OUT = R / 'l26-07-moved'
REFS = (R / 'k26-05-history-refs/references.csv', '5883bbe4adf829fb536fc905e7ce8a381ced55ef58c4914854a6839c701878fa')
REPORT = ['experiments.claude_l26_06_report']
LEGACY = ['experiments.claude_l26_05_status', '--companion-changes', 'experiments/results/i26-07-corrected-tables']
OUTPUTS = {'report': ('report.md', 'report.csv', 'report.json'), 'legacy': ('report.csv', 'report.json')}


def git(*args, data=None, env=None):
    return subprocess.run(['git', *args], input=data, capture_output=True, check=True, env=env).stdout


def objects():
    """The commits, trees along each path and blobs that resolve the 14 K26-05 references."""
    assert sha256(REFS[0].read_bytes()).hexdigest() == REFS[1]
    refs = list(csv.DictReader(REFS[0].read_text().splitlines()))
    kinds = {}
    for r in refs:
        c = r['commit']
        kinds[c] = 'commit'
        for p in map(str, Path(r['path']).parents):
            kinds[git('rev-parse', f'{c}^{{tree}}' if p == '.' else f'{c}:{p}').decode().strip()] = 'tree'
        kinds[r['blob']] = 'blob'
    return refs, kinds


def hashes(d):
    return {str(f.relative_to(d)): sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file()}


def run(cwd, args, out=None, env=None):
    a = [sys.executable, '-B', '-m', *args] + (['--out', str(out)] if out else [])
    p = subprocess.run(a, cwd=cwd, capture_output=True, text=True, env=env)
    return p.returncode, p.stdout, p.stderr


def jdiff(a, b, at=''):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted(set(a) | set(b)) for x in jdiff(a.get(k), b.get(k), f'{at}.{k}')]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (u, v) in enumerate(zip(a, b)) for x in jdiff(u, v, f'{at}[{i}]')]
    return [] if a == b else [at or '.']


def compare(base, other, names):
    """Byte equality per output, and the JSON fields that differ."""
    res = {}
    for n in names:
        x, y = (base / n).read_bytes(), (other / n).read_bytes()
        res[n] = dict(identical=x == y, sha256=sha256(y).hexdigest())
        if n.endswith('.json') and x != y:
            res[n]['fields_that_differ'] = jdiff(json.loads(x), json.loads(y))
    return res


def statuses(d):
    rows = json.loads((d / 'report.json').read_text())['rows']
    return {r['population'].split(' (')[0]: r['status'] for r in rows}


def main():
    refs, kinds = objects()
    ref_strings = sorted(f"{r['rev']}:{r['path']}" for r in refs)
    tmp = Path(tempfile.mkdtemp(prefix='l26-07-')).resolve()
    try:
        # 1. trace in the repository
        tr = {'report --check': l4.traced(tmp, 'report', [*REPORT, '--check']),
              'two legacy copies': l4.traced(tmp, 'legacy', [*LEGACY, '--out', str(tmp / 'legacy-trace')])}
        assert tr['report --check']['exit'] == 0 and tr['two legacy copies']['exit'] == 1, \
            {k: v['exit'] for k, v in tr.items()}
        files = sorted(set().union(*(set(v['opened']) for v in tr.values())))
        revs = sorted(set().union(*(set(v['revisions']) for v in tr.values())))
        assert revs == ref_strings, (revs, ref_strings)

        # 2. clean copy: exactly the traced files and the objects for the traced references
        def build_copy(where, omit=None):
            work = where / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            db = where / 'history.git'
            git('init', '--bare', '-q', str(db))
            keep = sorted(o for o in kinds if o != omit)
            pack = git('pack-objects', '--stdout', data=('\n'.join(keep) + '\n').encode())
            git('--git-dir', str(db), 'unpack-objects', '-q', data=pack)
            have = git('--git-dir', str(db), 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)')
            assert sorted(have.decode().split()) == keep
            return work, db

        canon = Path.cwd()
        env_of = lambda db: dict(os.environ, GIT_DIR=str(db))  # noqa: E731
        results, locations = {}, {}
        base_out = tmp / 'canonical'
        code, _, err = run(canon, REPORT, base_out / 'report')
        assert code == 0 and not err
        code, _, err = run(canon, LEGACY, base_out / 'legacy')
        assert code == 1 and not err
        results['canonical'] = dict(report_build_exit=0, legacy_exit=1, legacy_statuses=statuses(base_out / 'legacy'),
                                    report_statuses=statuses(base_out / 'report'))

        first = tmp / 'clean copy'
        work, db = build_copy(first)
        before = hashes(work)
        moved_root = tmp / 'moved elsewhere' / 'clean copy renamed'
        for label in ('clean copy', 'moved copy'):
            if label == 'moved copy':
                moved_root.parent.mkdir(parents=True)
                first.rename(moved_root)
                work, db = moved_root / 'checkout', moved_root / 'history.git'
            env = env_of(db)
            out = tmp / f'{label} outputs'
            c_check, so, se = run(work, [*REPORT, '--check'], env=env)
            c_build, _, se2 = run(work, REPORT, out / 'report', env=env)
            c_leg, _, se3 = run(work, LEGACY, out / 'legacy', env=env)
            assert not (se or se2 or se3), (se, se2, se3)
            results[label] = dict(
                report_check_exit=c_check, report_check_says=so.strip().splitlines()[-1],
                report_build_exit=c_build, report=compare(base_out / 'report', out / 'report', OUTPUTS['report']),
                legacy_exit=c_leg, legacy=compare(base_out / 'legacy', out / 'legacy', OUTPUTS['legacy']),
                legacy_statuses=statuses(out / 'legacy'), copy_unchanged=hashes(work) == before)
            locations[label] = 'path renamed and moved to another directory' if label == 'moved copy' else \
                'new directory'

        # 3. a required historical reference omitted
        log = next(r for r in refs if r['role'] == 'log')
        second = tmp / 'omitted' / 'copy'
        work, db = build_copy(second, omit=log['blob'])
        env = env_of(db)
        out = tmp / 'omitted outputs'
        c_check, so, se = run(work, [*REPORT, '--check'], env=env)
        c_build, _, se2 = run(work, REPORT, out / 'report', env=env)
        assert not (se or se2), (se, se2)
        rec = json.loads((out / 'report' / 'report.json').read_text())
        results['moved copy, one reference omitted'] = dict(
            omitted=dict(rev=log['rev'], path=log['path'], blob=log['blob']),
            report_check_exit=c_check, report_check_says=so.strip().splitlines()[-1],
            report_build_exit=c_build, reader_exits={k: v['exit'] for k, v in rec['inputs'].items()},
            report_statuses=statuses(out / 'report'),
            claims=sorted({c['status'] for r in rec['rows'] for c in r['claims']}))
    finally:
        shutil.rmtree(tmp)

    ok = results['clean copy'], results['moved copy']
    for r in ok:
        assert r['report_check_exit'] == 0 and r['report_build_exit'] == 0 and r['legacy_exit'] == 1
        assert all(v['identical'] for v in (*r['report'].values(), *r['legacy'].values()))
        assert r['legacy_statuses'] == results['canonical']['legacy_statuses'] and r['copy_unchanged']
    om = results['moved copy, one reference omitted']
    assert om['report_check_exit'] == 1 and set(om['report_statuses'].values()) == {'unavailable'}
    sizes = {f: Path(f).stat().st_size for f in files}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'files.json').write_text(json.dumps(dict(
        task='L26-07', files={f: dict(bytes=sizes[f], blob=git('hash-object', f).decode().strip()) for f in files},
        count=len(files), bytes=sum(sizes.values()), revisions=revs,
        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
        traced={k: dict(exit=v['exit'], processes=v['processes'], files=len(v['opened']),
                        git=v['git_subcommands']) for k, v in tr.items()}), indent=1, sort_keys=True) + '\n')
    (OUT / 'tests.json').write_text(json.dumps(dict(task='L26-07', modules=MODULES, locations=locations,
                                                    results=results), indent=1, sort_keys=True) + '\n')
    print('files', len(files), sum(sizes.values()), 'B | objects',
          {k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')})
    for k, v in results.items():
        print(k, {x: y for x, y in v.items() if x.endswith(('exit', 'says', 'unchanged', 'statuses'))})


if __name__ == '__main__':
    main()
