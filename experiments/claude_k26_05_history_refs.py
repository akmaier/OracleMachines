"""K26-05: the minimal historical evidence for a replay of the J26-07 reader.
The 14 Git file references the reader reads (traced by J26-08, reads.json, sha256 pinned) are resolved to full commit,
path, blob and content sha256, with size, commit date and subject, whether the commit is an ancestor of HEAD, and
whether the blob is the one at HEAD and in the working tree. Each is cross-checked with the record that names it:
the eight logs against D25-02 history_references (commit, blob) and I26-01 LOGS (content sha256); the six drivers
against B25-06 clock_scope (log -> commit, driver path).
The eight distinct commits are compared: which references use each, and for the driver path
experiments/claude_d17_02_budget.py, read at two commits (for D17-02 and S19-02), whether the blobs agree and
whether any commit between them touched the path.
Minimal evidence: the objects a replay needs, i.e. for each reference its commit object, the trees on its path and
its blob, are packed (git pack-objects, no traversal) into a temporary bare repository. The J26-07 reader is run with
GIT_DIR set to that repository, in a temporary sparse checkout holding the 48 working files of reads.json:
  complete minimal repository                   exit 0, report identical to the baseline from this checkout
  one log reference omitted (its blob, needed by no other reference)     exit 2, INCOMPLETE
  one driver reference omitted (D17-01 driver blob, needed only there)   exit 2, INCOMPLETE
  the shared D17-02 driver blob omitted (two references lost)            exit 2, INCOMPLETE
Every driver reference shares its commit with its log's reference, so a single reference can be omitted only
through an object no other reference needs; the run asserts how many references each omitted object serves.
The source history is only read: HEAD, the refs and the object count are the same before and after.
Outputs: experiments/results/k26-05-history-refs/{references.csv, commits.csv, minimal.json}
Run from the repository root: python3 -B -m experiments.claude_k26_05_history_refs
Written by Opus (Claude Opus 5.5) for todo.md task K26-05.
"""
from collections import defaultdict
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'k26-05-history-refs'
PINS = {'j26-08-tests/reads.json': 'a816f3b9d781629b7b51d54284cebad1a481fa4af30d9b6ff89430d29bc285ad',
        'd25-02-recovery-export/recovery_export.json':
        '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44',
        'b25-06-clock-scope/clock_scope.json': 'd31c6c919b03cb4d58312fd095efdc02743268b94a723dbfd4155529d5a893b5'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_j26_07_check_tables.py':
           '23970de7274502560da4a0b7d23d5f0de392ab4c0cbccaae3c942ae39fba4d80'}
READER = 'experiments.claude_j26_07_check_tables'
SHARED_DRIVER = 'experiments/claude_d17_02_budget.py'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def git(*args, env=None, binary=False, check=True):
    p = subprocess.run(['git', *args], capture_output=True, check=check, env=env)
    return p.stdout if binary else p.stdout.decode().strip()


def state():
    return dict(head=git('rev-parse', 'HEAD'), refs=git('for-each-ref', '--format=%(objectname) %(refname)'),
                objects=git('count-objects', '-v'))


def resolve(rev, path):
    commit = git('rev-parse', '--verify', f'{rev}^{{commit}}')
    blob = git('rev-parse', f'{commit}:{path}')
    data = git('cat-file', 'blob', blob, binary=True)
    date, subject = git('show', '-s', '--format=%cI%x00%s', commit).split('\0')
    head_blob = git('rev-parse', f'HEAD:{path}', check=False)
    work = Path(path).read_bytes() if Path(path).is_file() else None
    ancestor = subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'HEAD']).returncode == 0
    parts = path.split('/')
    trees = [git('rev-parse', f'{commit}^{{tree}}')] + [git('rev-parse', f"{commit}:{'/'.join(parts[:i])}")
                                                         for i in range(1, len(parts))]
    return dict(rev=rev, commit=commit, path=path, blob=blob, sha256=sha256(data).hexdigest(), size=len(data),
                commit_date=date, subject=subject, ancestor_of_head=ancestor, blob_at_head=head_blob == blob,
                working_file_equal=work == data), [commit, *trees, blob]


def reader(cwd, git_dir):
    env = dict(os.environ, GIT_DIR=str(git_dir))
    env.pop('GIT_WORK_TREE', None)
    p = subprocess.run([sys.executable, '-B', '-m', READER], capture_output=True, text=True, cwd=cwd, env=env)
    assert 'Traceback' not in p.stdout + p.stderr, p.stderr[-800:]
    return p.returncode, p.stdout.splitlines()


def minimal_repo(path, oids):
    git('init', '-q', '--bare', str(path))
    pack = subprocess.run(['git', 'pack-objects', '--stdout'], input=('\n'.join(oids) + '\n').encode(),
                          capture_output=True, check=True).stdout
    subprocess.run(['git', '--git-dir', str(path), 'unpack-objects', '-q'], input=pack, check=True)
    return len(pack)


def main():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    reads = json.loads(pinned('j26-08-tests/reads.json'))
    hist = {h['path']: h for h in json.loads(pinned('d25-02-recovery-export/recovery_export.json'))
            ['history_references']}
    scope = json.loads(pinned('b25-06-clock-scope/clock_scope.json'))['logs']
    from experiments import claude_i26_01_log_sections as i1
    before = state()

    refs, needs = [], {}
    for r in reads['revisions']:
        rev, path = r.split(':', 1)
        info, objs = resolve(rev, path)
        if path.startswith(str(R) + '/'):
            log = path[len(str(R)) + 1:]
            h = hist[path]
            info.update(role='log', named_by='D25-02 history_references; I26-01 LOGS',
                        record_agrees=h['commit'] == info['commit'] and h['blob'] == info['blob']
                        and i1.LOGS[log] == info['sha256'])
        else:
            logs = sorted(lg for lg, s in scope.items() if s.get('driver') == path and
                          git('rev-parse', '--verify', f"{s['commit']}^{{commit}}") == info['commit'])
            assert len(logs) == 1, (r, logs)
            info.update(role=f'driver of {logs[0]}', named_by='B25-06 clock_scope',
                        record_agrees=scope[logs[0]]['commit'] == rev)
        assert info['record_agrees'] and info['ancestor_of_head'], info
        refs.append(info)
        needs[(info['commit'], path)] = objs
    assert len(refs) == 14

    commits = defaultdict(list)
    for r in refs:
        commits[r['commit']].append(r)
    assert len(commits) == 8
    commit_rows = []
    for c, rs in sorted(commits.items(), key=lambda x: x[1][0]['commit_date']):
        commit_rows.append(dict(commit=c, short=c[:9], date=rs[0]['commit_date'], subject=rs[0]['subject'],
                                references=len(rs), roles='; '.join(f"{r['role']} ({r['path']})" for r in rs)))
    shared = [r for r in refs if r['path'] == SHARED_DRIVER]
    assert len(shared) == 2
    a, b = sorted(shared, key=lambda r: r['commit_date'])
    between = git('log', '--format=%H', f"{a['commit']}..{b['commit']}", '--', SHARED_DRIVER).split()
    shared_driver = dict(path=SHARED_DRIVER, commits=[a['commit'], b['commit']], roles=[a['role'], b['role']],
                         same_blob=a['blob'] == b['blob'], same_sha256=a['sha256'] == b['sha256'],
                         commits_touching_path_between=between,
                         note='the same driver bytes at the same path in two commits; a replay must name both '
                              '(commit, path) pairs, but stores one blob')

    # Minimal evidence and the omission tests.
    tmp = Path(tempfile.mkdtemp(prefix='k26-05-')).resolve()
    runs = []
    try:
        sparse = tmp / 'sparse checkout'
        for f in reads['files']:
            (sparse / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, sparse / f)
        base_exit, base_out = reader(Path.cwd(), Path(git('rev-parse', '--absolute-git-dir')))
        assert base_exit == 0
        all_oids = sorted({o for objs in needs.values() for o in objs})
        kinds = {o: git('cat-file', '-t', o) for o in all_oids}
        users = defaultdict(set)
        for key, objs in needs.items():
            for o in objs:
                users[o].add(key)
        log_ref = next(r for r in refs if r['role'] == 'log' and 'k20-21' in r['path'])
        drv_ref = next(r for r in refs if r['path'] == 'experiments/claude_d17_01_ag1_repeats.py')
        cases = [('complete minimal repository', None, 0, 0),
                 (f"log reference omitted: {log_ref['commit'][:9]}:{log_ref['path']} (its blob)", log_ref['blob'],
                  2, 1),
                 (f"driver reference omitted: {drv_ref['commit'][:9]}:{drv_ref['path']} (its blob)",
                  drv_ref['blob'], 2, 1),
                 (f"shared D17-02 driver blob omitted: both {a['commit'][:9]} and {b['commit'][:9]} references",
                  a['blob'], 2, 2)]
        for i, (name, omit, expect, lost) in enumerate(cases):
            keep = all_oids if omit is None else sorted(set(all_oids) - {omit})
            assert omit is None or len(users[omit]) == lost, (name, users[omit])
            repo = tmp / f'minimal{i}.git'
            size = minimal_repo(repo, keep)
            code, out = reader(sparse, repo)
            same = out[1:] == base_out[1:]
            assert code == expect and (same if expect == 0 else out[-1].startswith('INCOMPLETE')), (name, code,
                                                                                                   out[-6:])
            runs.append(dict(case=name, objects=len(keep), pack_bytes=size, exit=code, references_lost=lost,
                             omitted_object=omit or '',
                             report_identical_to_baseline=same,
                             last_lines=[x.replace(str(tmp), '<tmp>') for x in out[-3:]]))
        minimal = dict(objects=len(all_oids), by_type={t: sum(k == t for k in kinds.values())
                                                        for t in sorted(set(kinds.values()))},
                       blobs_bytes=sum(r['size'] for r in {r['blob']: r for r in refs}.values()),
                       distinct_blobs=len({r['blob'] for r in refs}))
    finally:
        shutil.rmtree(tmp)
    after = state()
    assert after == before, 'the source history changed'

    OUT.mkdir(parents=True, exist_ok=True)
    cols = ['rev', 'commit', 'path', 'role', 'blob', 'sha256', 'size', 'commit_date', 'subject', 'ancestor_of_head',
            'blob_at_head', 'working_file_equal', 'named_by', 'record_agrees']
    for name, rows, fields in (('references.csv', sorted(refs, key=lambda r: (r['commit_date'], r['path'])), cols),
                               ('commits.csv', commit_rows, list(commit_rows[0]))):
        with (OUT / name).open('w', newline='') as fh:
            w = csv.DictWriter(fh, fields, lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    (OUT / 'minimal.json').write_text(json.dumps(dict(
        task='K26-05', inputs=PINS, modules=MODULES, references=len(refs), distinct_commits=len(commits),
        shared_driver=shared_driver, minimal=minimal, runs=runs,
        reader_baseline_lines=len(base_out), source_history_unchanged=True), indent=1, sort_keys=True) + '\n')
    for r in runs:
        print(r['exit'], r['objects'], r['pack_bytes'], r['report_identical_to_baseline'], r['case'])
    print(json.dumps(dict(minimal=minimal, shared=shared_driver), indent=1))


if __name__ == '__main__':
    main()
