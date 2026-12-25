"""D25-02: a reproducible recovery export, listed alongside the replay export.
Two explicit lists of tracked files, each file pinned by size, sha256 and git blob:
  replay     the 59 files of the C25-08 export (manifest, its 41 deposits, four receipts, companion CSV, checker
             closure), rebuilt exactly as C25-08 builds it;
  recovery   the replay list, plus the four I22-05 deposits outside it (D25-01), plus every tracked file the archive
             comparison reads, plus the scripts that rebuild the two exports.
The archive comparison is traced in a subprocess with an audit hook, in three phases:
  morning    the Dec 25 morning review's audit.py (the 45-deposit content and the 326 checked sets);
  d25_01     D25-01's coverage (the 41 versus 45 omission counts, output redirected to a temporary directory);
  noon       the Dec 25 noon review's audit.py, which reruns the morning and Dec 24 afternoon review modules.
The hook records opened files and launched subprocesses. A checker launched as a subprocess adds its verifier/ import
closure; a `git show <rev>:<path>` launch is recorded as a history reference, since a plain file export cannot serve it.
Reproduction test: `git archive HEAD` of the recovery list is unpacked into a temporary directory and committed there
as a fresh local repository, because D25-01 asks git for blob ids. In it:
  - the morning audit must print its tracked audit.json, byte for byte;
  - D25-01 must write its tracked coverage.json, byte for byte;
  - the noon audit is expected to stop at its first history reference, and, run again with only the repository's
    object store added (GIT_DIR, which its `git show` calls read), must print its tracked audit.json byte for byte.
Restore test, in that temporary copy:
  - The K20-22 y2018 bundle is deleted.
  - The selected roles of one SAT original (00003) and one UNSAT original with an external proof (00054) are restored
    by digest from the remaining recovery files into a temporary directory.
  - Both are checked with the unchanged checkers, as their receipts invoked them.
Controls:
  - 02780, whose roles only that bundle holds, cannot be restored.
  - A copy of D21-05 with 00054's cnf member altered (its last clause removed) is refused by the digest check, and the
    altered cnf, given to the checker anyway, is not accepted.
No producer or solver is run. Nothing in the repository is written except this task's metadata.
Outputs: experiments/results/d25-02-recovery-export/{recovery_export.json, replay_files.txt, recovery_files.txt}
Run from the repository root: python3 -m experiments.claude_d25_02_recovery_export
Written by Opus (Claude Opus 5.5) for todo.md task D25-02.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

import experiments.claude_c25_08_isolated_manifest as C08

R = Path('experiments/results')
OUT = R / 'd25-02-recovery-export'
MORNING = R / 'cnf-opus-dec25-morning-review/audit.py'
NOON = R / 'cnf-opus-dec25-noon-review/audit.py'
PINS = {'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'c25-08-isolated-manifest/isolated.json': '2d268e3676971ab9d40a39af2f5c051bec9fd3c8153b25d81c57e8f037e16ed2',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec25-noon-review/audit.json': '3c69b56987d6d06e09f78f964cf07d5df451bce4a6eb7ca17a836db920ac2e88',
        'd25-01-backup-coverage/coverage.json': '19bdcc5e663388e788b9ca38433b0242e1aed45385308df92a6c7eab07aa8de1'}
TOOLS = ['experiments/claude_b25_03_replay_inventory.py', 'experiments/claude_c25_07_portable_manifest.py',
         'experiments/claude_c25_08_isolated_manifest.py', 'experiments/claude_d25_01_backup_coverage.py',
         'experiments/results/cnf-opus-dec25-noon-review/replay_all.py']
Y2018 = 'experiments/results/e21-01-timer-deposit/k20-22-y2018.tar.gz'
D2105 = 'experiments/results/d21-05-y2018-deposit/objects.tar.gz'
RESTORE = {'SAT': '00003', 'UNSAT': '00054'}
UNRESTORABLE = '02780'

# Run in a subprocess from the repository root: the archive comparison under an audit hook.
TRACE = r'''
import io, json, os, runpy, sys
from contextlib import redirect_stdout
from pathlib import Path
phase = ['start']
opened, launched = {}, {}


def hook(ev, a):
    if ev == 'open' and a and isinstance(a[0], (str, bytes, os.PathLike)):
        opened.setdefault(phase[0], set()).add(os.path.realpath(os.fsdecode(a[0])))
    elif ev == 'subprocess.Popen':
        launched.setdefault(phase[0], []).append([os.fsdecode(x) for x in a[1]])


sys.addaudithook(hook)
sys.path.insert(0, os.getcwd())
out = {}
phase[0] = 'morning'
s = io.StringIO()
with redirect_stdout(s):
    runpy.run_path(sys.argv[2])
out['morning'] = s.getvalue()
phase[0] = 'd25_01'
import experiments.claude_d25_01_backup_coverage as D01
D01.OUT = Path(sys.argv[1])
with redirect_stdout(io.StringIO()):
    D01.main()
phase[0] = 'noon'
s = io.StringIO()
with redirect_stdout(s):
    runpy.run_path(sys.argv[3])
out['noon'] = s.getvalue()
print(json.dumps(dict(out=out, opened={k: sorted(v) for k, v in opened.items()}, launched=launched)))
'''


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def git(*args, cwd=None):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, check=True).stdout


def body(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def members(path):
    if path.name.endswith(('.tar.gz', '.tar', '.tgz')):
        with tarfile.open(path, 'r|*') as t:
            for item in t:
                if item.isfile():
                    yield item.name, t.extractfile(item).read()
    else:
        yield None, path.read_bytes()


def replay_list():
    entries = json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']
    named = {str(C08.MANIFEST)}
    for e in entries:
        s = e['set']
        named |= {v['deposit'] for v in s['roles'].values()} | {s['receipt']['file'], s['verifier'], e['companion']['file']}
        if 'check_record' in s['receipt']:
            named.add(s['receipt']['check_record'].split(' ')[0])
    deps = C08.closure(sorted({e['set']['verifier'] for e in entries}))
    files = sorted(named | set(deps))
    rec = json.loads(pinned('c25-08-isolated-manifest/isolated.json'))['limits']['export']
    assert len(files) == rec['files'] == 59 and sum(Path(f).stat().st_size for f in files) == rec['bytes']
    assert deps == rec['checker_import_closure']
    return entries, files


def trace():
    root = os.path.realpath(os.getcwd())
    with tempfile.TemporaryDirectory() as tmp:
        p = subprocess.run([sys.executable, '-B', '-c', TRACE, tmp, str(MORNING), str(NOON)],
                           capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-3000:]
        res = json.loads(p.stdout)
        assert res['out']['morning'].encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
        assert res['out']['noon'].encode() == pinned('cnf-opus-dec25-noon-review/audit.json')
        assert (Path(tmp) / 'coverage.json').read_bytes() == pinned('d25-01-backup-coverage/coverage.json')
    phases, history, checkers, other = {}, set(), set(), []
    for ph in ('morning', 'd25_01', 'noon'):
        files = {os.path.relpath(p, root) for p in res['opened'].get(ph, []) if p.startswith(root + os.sep)}
        for argv in res['launched'].get(ph, []):
            if argv[0] == 'git' and argv[1] == 'show':
                rev, path = argv[2].split(':', 1)
                history.add((rev, path))
            elif argv[0] == 'git':
                continue
            elif os.path.basename(argv[0]).startswith('python'):
                script = [a for a in argv[1:] if a.endswith('.py')]
                assert len(script) == 1, argv
                rel = os.path.relpath(os.path.realpath(script[0]), root)
                checkers.add(rel)
                files |= set(C08.closure([rel]))
            else:
                other.append(argv)
        files = {f for f in files if '__pycache__' not in f}
        tracked = set(git('ls-files', '--', *sorted(files)).decode().split())
        phases[ph] = dict(tracked=sorted(tracked), untracked=sorted(files - tracked))
    assert not other, other
    return phases, sorted(history), sorted(checkers)


def checker_run(e, roles, tmp):
    """run the selected set's checker as its receipt did (dec23 / extra parts), on restored role bytes"""
    s = e['set']
    for k, b in roles.items():
        name = s['roles']['rup'].get('file_name_for_checker') if k == 'rup' else 'w.' + k
        (Path(tmp) / name).write_bytes(b)
    witness = 'model.json' if e['verdict'] == 'SAT' else 'cert.json'
    p = subprocess.run([sys.executable, '-I', str(Path.cwd() / s['verifier']), 'w.' + witness], cwd=tmp,
                       capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip()
    ok = p.returncode == 0 and (out == 'ACCEPT' or '"failed": 0}' in out.replace('"failed":0}', '"failed": 0}'))
    last = re.sub(r'"cpu": [0-9.]+', '"cpu": "(not kept)"', out.splitlines()[-1])[:200]
    return dict(accepted=ok, rc=p.returncode, output=last)


def main():
    entries, replay = replay_list()
    by = {e['id']: e for e in entries}
    cov = json.loads(pinned('d25-01-backup-coverage/coverage.json'))
    excluded = ['experiments/results/' + e for e in cov['excluded']]
    phases, history, checkers = trace()
    comparison = set(phases['morning']['tracked']) | set(phases['d25_01']['tracked'])
    noon_only = set(phases['noon']['tracked']) - comparison
    assert set(excluded) <= comparison, 'the archive comparison reads all 45 deposits'
    recovery = sorted(set(replay) | set(excluded) | comparison | noon_only | set(TOOLS))
    assert set(git('ls-files', '--', *recovery).decode().split()) == set(recovery)
    receipts = json.loads(pinned('cnf-opus-dec25-noon-review/audit.json'))['receipts']
    assert len(receipts) == 4 and set(receipts) <= set(replay)

    def why(f):
        if f in replay:
            return 'replay export'
        if f in excluded:
            return 'deposit outside the replay export'
        if f in comparison:
            return 'read by the archive comparison'
        if f in noon_only:
            return 'read only by the noon audit (timing part)'
        return 'export script'
    blobs = {}
    for line in git('ls-tree', 'HEAD', '--', *recovery).decode().splitlines():
        meta, path = line.split('\t')
        blobs[path] = meta.split()[2]
    pins = []
    for f in recovery:
        b = Path(f).read_bytes()
        assert git('hash-object', f).decode().strip() == blobs[f], f'{f} differs from HEAD'
        pins.append(dict(path=f, bytes=len(b), sha256=sha256(b).hexdigest(), git_blob=blobs[f], reason=why(f)))
    reasons = sorted({p['reason'] for p in pins})
    by_reason = {k: dict(files=sum(1 for p in pins if p['reason'] == k),
                         bytes=sum(p['bytes'] for p in pins if p['reason'] == k)) for k in reasons}
    total = sum(p['bytes'] for p in pins)

    # history references: each must exist and equal the HEAD bytes (as the afternoon audit asserts)
    refs = []
    for rev, path in history:
        full = git('rev-parse', '--verify', rev + '^{commit}').decode().strip()
        blob = git('rev-parse', f'{rev}:{path}').decode().strip()
        assert path in recovery and blob == blobs[path], (rev, path)
        ancestor = subprocess.run(['git', 'merge-base', '--is-ancestor', full, 'HEAD']).returncode == 0
        refs.append(dict(rev=rev, commit=full, path=path, blob=blob, same_as_head=True, ancestor_of_head=ancestor))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'recovery'
        root.mkdir()
        with tarfile.open(fileobj=io.BytesIO(git('archive', '--format=tar', 'HEAD', '--', *recovery))) as t:
            t.extractall(root, filter='data')
        unpacked = sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())
        assert unpacked == recovery and sum((root / f).stat().st_size for f in unpacked) == total
        env = dict(os.environ, GIT_AUTHOR_NAME='d25-02', GIT_AUTHOR_EMAIL='d25-02@localhost',
                   GIT_COMMITTER_NAME='d25-02', GIT_COMMITTER_EMAIL='d25-02@localhost')
        for args in (['init', '-q'], ['add', '-A'], ['commit', '-q', '-m', 'recovery export']):
            subprocess.run(['git', *args], cwd=root, env=env, capture_output=True, check=True)
        m = subprocess.run([sys.executable, '-B', str(MORNING)], cwd=root, capture_output=True)
        assert m.returncode == 0 and m.stdout == pinned('cnf-opus-dec25-morning-review/audit.json'), m.stderr[-2000:]
        cov_out = Path(tmp) / 'coverage'
        code = ('import sys; from pathlib import Path; sys.path.insert(0, ".");'
                'import experiments.claude_d25_01_backup_coverage as D; D.OUT = Path(sys.argv[1]); D.main()')
        d = subprocess.run([sys.executable, '-B', '-c', code, str(cov_out)], cwd=root, capture_output=True)
        assert d.returncode == 0, d.stderr[-2000:]
        assert (cov_out / 'coverage.json').read_bytes() == pinned('d25-01-backup-coverage/coverage.json')
        n = subprocess.run([sys.executable, '-B', str(NOON)], cwd=root, capture_output=True, text=True)
        stop = [ln for ln in n.stderr.splitlines() if 'fatal' in ln or 'Error' in ln][-2:]
        assert n.returncode != 0 and any(f'{refs[0]["rev"]}:' in ln or 'invalid object name' in ln or
                                         'bad revision' in ln or 'CalledProcessError' in ln for ln in stop), n.stderr[-2000:]
        # the same run with only the repository's object store added (GIT_DIR, read by `git show` alone)
        h = subprocess.run([sys.executable, '-B', str(NOON)], cwd=root, capture_output=True,
                           env=dict(os.environ, GIT_DIR=os.path.realpath('.git')))
        assert h.returncode == 0 and h.stdout == pinned('cnf-opus-dec25-noon-review/audit.json'), h.stderr[-2000:]
        reproduction = dict(files=len(unpacked), bytes=total,
                            morning_audit_json='identical', d25_01_coverage_json='identical',
                            noon_audit=dict(without_history=dict(result='stops at its first history reference',
                                                                 stderr_tail=stop),
                                            with_repository_history_as_git_dir='identical'))

        # restore after losing the K20-22 y2018 bundle
        (root / Y2018).unlink()
        where = defaultdict(list)
        for f in recovery:
            if f != Y2018 and f.endswith(('.tar.gz', '.tar', '.tgz', '.cnf', '.gz', '.json')):
                for mem, b in members(root / f):
                    where[sha256(body(b)).hexdigest()].append((f, mem))

        def restore(e, swap=None):
            out, src = {}, {}
            for k, x in e['set']['roles'].items():
                hits = sorted(where.get(x['sha256'], []), key=str)
                if not hits:
                    return None, dict(missing_role=k, digest=x['sha256'])
                f, mem = hits[0]
                b = (swap or {}).get((f, mem)) or body(dict(members(root / f))[mem])
                if sha256(b).hexdigest() != x['sha256']:
                    return b, dict(refused_role=k, source=f'{f}!{mem}', reason='digest differs from the manifest')
                out[k], src[k] = b, f'{f}!{mem}'
            return out, src

        restored = {}
        for label, rid in RESTORE.items():
            e = by[rid]
            assert any(x['deposit'] == Y2018 for x in e['set']['roles'].values())
            roles, src = restore(e)
            assert roles is not None and not any(s.startswith(Y2018) for s in src.values()), src
            with tempfile.TemporaryDirectory() as w:
                res = checker_run(e, roles, w)
            assert res['accepted'], res
            restored[label] = dict(id=rid, verifier=e['set']['verifier'], restored_from=src,
                                   selected_location={k: f"{x['deposit']}!{x['member']}"
                                                      for k, x in e['set']['roles'].items()}, **res)
        roles, miss = restore(by[UNRESTORABLE])
        assert roles is None
        controls = {f'{UNRESTORABLE}: roles held only by the lost bundle': dict(restorable=False, **miss)}

        e = by[RESTORE['UNSAT']]
        good, src = restore(e)
        f, mem = src['cnf'].split('!')
        assert f == D2105
        bad = Path(tmp) / 'objects-altered.tar.gz'
        with tarfile.open(root / D2105, 'r|*') as s, tarfile.open(bad, 'w:gz') as dst:
            for item in s:
                data = s.extractfile(item).read() if item.isfile() else None
                if item.name == mem:
                    lines = body(data).rstrip(b'\n').split(b'\n')
                    raw = b'\n'.join(lines[:-1]) + b'\n'
                    data = gzip.compress(raw, mtime=0) if data.startswith(b'\x1f\x8b') else raw
                    item.size = len(data)
                dst.addfile(item, io.BytesIO(data) if data is not None else None)
        altered = body(dict(members(bad))[mem])
        got, info = restore(e, swap={(D2105, mem): altered})
        assert info.get('refused_role') == 'cnf' and got == altered
        with tempfile.TemporaryDirectory() as w:
            res = checker_run(e, dict(good, cnf=altered), w)
        assert not res['accepted'], res
        controls[f'altered D21-05 copy: cnf of {e["id"]} without its last clause'] = dict(
            digest_check=info['reason'], checker_given_altered=res)

    result = dict(task='D25-02', inputs={p: PINS[p] for p in sorted(PINS)},
                  replay=dict(files=len(replay), bytes=by_reason['replay export']['bytes'], list='replay_files.txt'),
                  recovery=dict(files=len(recovery), bytes=total, list='recovery_files.txt', by_reason=by_reason),
                  trace=dict(phases={k: dict(tracked=len(v['tracked']), untracked=v['untracked'])
                                     for k, v in phases.items()}, checker_subprocesses=checkers),
                  history_references=refs, reproduction=reproduction, restore=restored, controls=controls, pins=pins)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'recovery_export.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    (OUT / 'replay_files.txt').write_text(''.join(f + '\n' for f in replay))
    (OUT / 'recovery_files.txt').write_text(''.join(f + '\n' for f in recovery))
    print(json.dumps({k: v for k, v in result.items() if k != 'pins'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
