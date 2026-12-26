"""I26-06: verify the H26-03 reader's dependency list independently of checkout location.
The recorded list is H26-03's reads.tsv (26 data files, 13 modules, 9 `git cat-file -e` and 8 `git show` revisions);
the recorded base is the HEAD in H26-03's controls.json. Three clean checkouts are made, each a shared clone (objects
borrowed, the source repository not written) sparse-checked-out to exactly the 39 listed files:
  base      the recorded base, in one temporary directory;
  second    the current HEAD, in another temporary directory whose name contains a space;
  moved     the base checkout after `mv` to a third directory.
In each, the reader's default invocation is traced with H26-03's audit hook (imported unchanged) and run once more
directly. Each run is split into
  variable    checkout directory, HEAD commit and its commit metadata (author date, committer date, subject);
  invariant   exit status, output lines (checkout directory masked), data files and modules read with their sha256,
              the Git object id of each at HEAD, and the git revisions the reader asked for.
The invariant parts must be equal across the three checkouts and equal to reads.tsv. Then, in the second checkout,
three changes must be detected as invariant differences: a required data file changed (one byte appended to F25-08
companion.csv), absent history (GIT_DIR pointing at an empty directory) and a receipts file changed (midnight
replay.json, one receipt result altered). The moved checkout must differ only in its variable part. The source
checkout's HEAD and tracked status are compared before and after; H26-03's files are read, not rewritten.
Outputs: experiments/results/i26-06-checkout-independence/{runs.json, comparison.csv, dependencies.csv}
Run from the repository root: python3 -B -m experiments.claude_i26_06_checkout_independence
Written by Opus (Claude Opus 5.5) for todo.md task I26-06.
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

from experiments import claude_h26_03_controls as h3

R = Path('experiments/results')
OUT = R / 'i26-06-checkout-independence'
READER = 'experiments.claude_h26_03_reader'
PINS = {'experiments/claude_h26_03_controls.py': '0bce8196d7ab5aa4fb98e14be5e63a69dd70b2053b9fd9269a2f06ac3e302480',
        'experiments/claude_h26_03_reader.py': '13d02bf333cbc9e095675e8f772d08e463c37309eac295e43b2d726d9fee0bf8',
        'experiments/results/h26-03-reader/reads.tsv':
            '2b3a93284e349ee1b37473689bfdeced5bc19e0d35d4c0920a2edb7c6802cefb',
        'experiments/results/h26-03-reader/controls.json':
            'b684777e2bf4e6d016317c63b832be8449bbf14a4215844372b170a69d47a08e'}
COMPANION = 'experiments/results/f25-08-companion/companion.csv'
RECEIPTS = 'experiments/results/cnf-opus-dec26-midnight-review/replay.json'


def git(*args, cwd='.'):
    return h3.git(*args, cwd=cwd)


def recorded():
    for p, h in PINS.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    rows = list(csv.DictReader(open('experiments/results/h26-03-reader/reads.tsv'), delimiter='\t'))
    base = json.loads(Path('experiments/results/h26-03-reader/controls.json').read_text())['head']
    files = {r['path']: r for r in rows if r['kind'] in ('data', 'module')}
    revs = sorted(r['sha256'] + ':' + r['path'] for r in rows if r['kind'].startswith('history'))
    assert len(files) == 39 and len(revs) == 17
    return base, files, revs


def checkout(source, where, rev, files):
    git('clone', '-q', '--shared', '--no-checkout', str(source), str(where))
    git('sparse-checkout', 'set', '--no-cone', *['/' + f for f in files], cwd=where)
    git('checkout', '-q', '--detach', rev, cwd=where)
    present = sorted(str(p.relative_to(where)) for p in where.rglob('*') if p.is_file() and '.git' not in p.parts)
    assert present == sorted(files), sorted(set(present) ^ set(files))
    assert git('status', '--porcelain', '--untracked-files=all', cwd=where) == ''


def blob_id(b):
    """The Git object id of a file's content (as `git hash-object` computes it), without needing a repository."""
    from hashlib import sha1
    return sha1(b'blob %d\0' % len(b) + b).hexdigest()


def run(where, tmp, extra=None):
    """One checkout: (variable, invariant)."""
    where = Path(where)
    extra = extra or {}
    p = subprocess.run([sys.executable, '-B', '-m', READER], cwd=where, capture_output=True, text=True,
                       env=dict(os.environ, **extra))
    mask = str(where.resolve())
    assert 'Traceback' not in p.stderr, p.stderr
    files = sorted(str(q.relative_to(where)) for q in where.rglob('*') if q.is_file() and '.git' not in q.parts)
    body = {f: (where / f).read_bytes() for f in files}
    inv = dict(rc=p.returncode, stdout=[x.replace(mask, '<checkout>') for x in p.stdout.splitlines()],
               stderr=p.stderr.replace(mask, '<checkout>').splitlines(),
               on_disk={f: sha256(b).hexdigest() for f, b in body.items()},
               objects={f: blob_id(b) for f, b in body.items()})
    if p.returncode == 0:
        t = h3.norm(h3.trace(where, tmp))
        assert t['rc'] == 0
        inv['trace'] = dict(data=t['data'], modules=t['modules'], git_revisions=sorted(a[-1] for a in t['git']))
    else:
        inv['trace'] = 'not taken: the reader did not exit 0'
    if 'GIT_DIR' in extra:
        variable = dict(checkout=str(where), head='unavailable (no history)')
    else:
        head = git('rev-parse', 'HEAD', cwd=where).strip()
        meta = git('log', '-1', '--format=%aI%n%cI%n%s', head, cwd=where).splitlines()
        variable = dict(checkout=str(where), head=head, author_date=meta[0], committer_date=meta[1],
                        subject=meta[2])
        committed = {f: git('rev-parse', f'HEAD:{f}', cwd=where).strip() for f in files}
        variable['working_files_equal_head'] = committed == inv['objects']
    return variable, inv


def diff(a, b):
    keys = sorted(set(a) | set(b))
    out = []
    for k in keys:
        x, y = a.get(k), b.get(k)
        if k in ('on_disk', 'objects') and isinstance(x, dict) and isinstance(y, dict):
            out += [f'{k}: {f}' for f in sorted(set(x) | set(y)) if x.get(f) != y.get(f)]
        elif x != y:
            out.append(k)
    return out


def main():
    base, files, revs = recorded()
    root = Path.cwd().resolve()
    head = git('rev-parse', 'HEAD').strip()
    before = git('status', '--porcelain', '--untracked-files=no')
    tmp = Path(tempfile.mkdtemp(prefix='i26-06-')).resolve()
    runs, comparison = {}, []
    try:
        a = tmp / 'base checkout'
        b = tmp / 'second' / 'checkout at head'
        m = tmp / 'moved' / 'renamed base'
        b.parent.mkdir()
        m.parent.mkdir()
        checkout(root, a, base, files)
        checkout(root, b, head, files)
        runs['base'] = run(a, tmp)
        runs['second'] = run(b, tmp)
        shutil.move(str(a), str(m))
        assert git('status', '--porcelain', '--untracked-files=all', cwd=m) == ''
        runs['moved'] = run(m, tmp)

        # invariants equal across checkouts and equal to the recorded list
        ref = runs['base'][1]
        assert ref['rc'] == 0 and ref['stdout'][-1] == 'OK', ref['stdout']
        assert ref['on_disk'] == {f: r['sha256'] for f, r in files.items()}
        assert sorted(ref['trace']['data'] + ref['trace']['modules']) == sorted(files)
        assert ref['trace']['git_revisions'] == revs
        assert all(runs[n][0]['working_files_equal_head'] for n in runs)
        for name in ('second', 'moved'):
            assert runs[name][1] == ref, (name, diff(ref, runs[name][1]))
        assert runs['moved'][0]['head'] == runs['base'][0]['head'] == git('rev-parse', base).strip()
        assert runs['second'][0]['head'] == head != runs['base'][0]['head']
        for name in ('second', 'moved'):
            comparison.append(dict(case=f'{name} vs base', expected='invariants equal', invariant_differences='',
                                   variable_differences=';'.join(diff(runs['base'][0], runs[name][0])),
                                   rc=runs[name][1]['rc'], last_line=runs[name][1]['stdout'][-1], detected=False))

        # detections in the second checkout
        def detect(name, env=None, prepare=None, restore=None):
            if prepare:
                prepare()
            try:
                v, inv = run(b, tmp, env)
            finally:
                if restore:
                    restore()
            d = diff(runs['second'][1], inv)
            assert d, name
            runs[name] = (v, inv)
            comparison.append(dict(case=name, expected='invariant difference', invariant_differences=';'.join(d),
                                   variable_differences=';'.join(diff(runs['second'][0], v)), rc=inv['rc'],
                                   last_line=inv['stdout'][-1] if inv['stdout'] else '', detected=True))
            assert git('status', '--porcelain', '--untracked-files=all', cwd=b) == '', name

        target = b / COMPANION
        detect('changed required data file: one byte appended to F25-08 companion.csv',
               prepare=lambda: target.write_bytes(target.read_bytes() + b'\n'),
               restore=lambda: git('checkout', '-q', '--', COMPANION, cwd=b))
        empty = tmp / 'empty-git-dir'
        empty.mkdir()
        detect('absent history: GIT_DIR set to an empty directory', env={'GIT_DIR': str(empty)})
        rec = b / RECEIPTS

        def alter():
            o = json.loads(rec.read_text())
            o['receipts'][0]['result'] = 'rejected'
            rec.write_text(json.dumps(o, indent=2, sort_keys=True) + '\n')
        detect('changed receipts file: midnight replay.json receipt 0 result rejected', prepare=alter,
               restore=lambda: git('checkout', '-q', '--', RECEIPTS, cwd=b))
        assert runs['second'][1] == run(b, tmp)[1], 'the second checkout did not return to its state'
    finally:
        shutil.rmtree(tmp)
    assert git('rev-parse', 'HEAD').strip() == head
    assert git('status', '--porcelain', '--untracked-files=no') == before, 'tracked files changed'

    names = {str(tmp): '<tmp>'}

    def mask(v):
        if isinstance(v, str):
            for k, x in names.items():
                v = v.replace(k, x)
            return v
        if isinstance(v, list):
            return [mask(x) for x in v]
        if isinstance(v, dict):
            return {k: mask(x) for k, x in v.items()}
        return v

    # The second checkout's HEAD and commit metadata vary with every new commit; they are recorded in runs.json,
    # which is therefore not expected to reproduce byte for byte after HEAD moves. comparison.csv and
    # dependencies.csv hold only invariant fields and the base.
    deps = []
    ref = runs['base'][1]
    for f, r in sorted(files.items()):
        deps.append(dict(path=f, kind=r['kind'], recorded_sha256=r['sha256'],
                         sha256_in_all_three=ref['on_disk'][f],
                         git_object=ref['objects'][f]))
    for rv in revs:
        deps.append(dict(path=rv.split(':', 1)[1], kind='history revision', recorded_sha256=rv.split(':', 1)[0],
                         sha256_in_all_three='', git_object=rv.split(':', 1)[0]))
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [{k: v for k, v in r.items() if k != 'variable_differences'} | dict(
        variable_fields_differing=r['variable_differences']) for r in comparison]
    for name, data in (('comparison.csv', rows), ('dependencies.csv', deps)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    (OUT / 'runs.json').write_text(json.dumps(dict(
        task='I26-06', recorded_base=base, source_head=head, pins=PINS,
        runs={k: dict(variable=mask(v), invariant=mask(i)) for k, (v, i) in runs.items()}), indent=1,
        sort_keys=True) + '\n')
    for r in rows:
        print(r['case'], '|', r['rc'], r['last_line'][:70], '|', r['invariant_differences'][:120], '|',
              r['variable_fields_differing'])


if __name__ == '__main__':
    main()
