"""L26-04: the scope of the historical replay, measured from existing files and Git objects only.
Part 1 recomputes the evening review's history.json from the K26-05 references and the K26-07 working-file list,
keeping four populations separate: working files (the reader's 56), historical blobs (13), trees (32) and commits (8).
Sizes are existing sizes only: working files by stat, Git objects by `git cat-file -s` (uncompressed object content);
contents are identified by Git blob id (`git hash-object`), so a working file and a historical blob with the same bytes
count once in the union. No pack is built and nothing is timed.
Part 2 compares the dependencies of the report command (L26-01 exporter) with those of the reader (K26-06). Every
Python process of a run (the command and the readers it starts) is traced with an audit hook installed through a
temporary sitecustomize on PYTHONPATH (the interpreter's own sitecustomize is loaded after it, unchanged): tracked
files opened under the repository root, and Git commands. Runs: reader on I26-07 (default invocation); reader on an
assembled complete companion; the L26-01 exporter (writing to a temporary directory).
Outputs: experiments/results/l26-04-replay-scope/{scope.json, dependencies.csv}
Run from the repository root: python3 -B -m experiments.claude_l26_04_replay_scope
Written by Opus (Claude Opus 5.5) for todo.md task L26-04.
"""
from collections import Counter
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
OUT = R / 'l26-04-replay-scope'
PINS = {'k26-05-history-refs/references.csv': '5883bbe4adf829fb536fc905e7ce8a381ced55ef58c4914854a6839c701878fa',
        'k26-07-tests/reads.json': '6a3140d0741227d1dd2c18f029edddcc0616735ff127742aceee6c55c136284a',
        'cnf-opus-dec26-evening-review/history.json':
        '310b1064265f44dbffe80ea2f2718a26325a7da41ad4a3e810e026a0e365bb70'}
MODULES = {'experiments/claude_k26_06_reader.py': 'acbabefa6b6bdb7acdbe2d9dc9d50f02d019c954ea618d596506ed47de079760',
           'experiments/claude_l26_01_export.py': '24375d14785cca9b5640548110b2af11a0753981e47693a7754713d8d1e84f15'}
SITE = r'''
import atexit, importlib.util, json, os, sys
_root, _out = os.environ['L26_04_ROOT'], os.environ['L26_04_TRACE']
_here = os.path.dirname(os.path.abspath(__file__))
_opened, _commands = set(), []
def _hook(event, args):
    if event == 'open' and isinstance(args[0], str):
        p = os.path.abspath(args[0])
        if (p.startswith(_root + os.sep) and os.sep + '.git' + os.sep not in p and '__pycache__' not in p
                and os.path.isfile(p)):
            _opened.add(os.path.relpath(p, _root))
    elif event == 'subprocess.Popen':
        _commands.append([str(a) for a in args[1]])
sys.addaudithook(_hook)
def _dump():
    with open(_out, 'a') as f:
        f.write(json.dumps(dict(argv=sys.argv, opened=sorted(_opened), commands=_commands)) + '\n')
atexit.register(_dump)
for _d in sys.path:  # load the interpreter's own sitecustomize, unchanged
    _f = os.path.join(_d, 'sitecustomize.py')
    if _d and os.path.abspath(_d) != _here and os.path.isfile(_f):
        _s = importlib.util.spec_from_file_location('_sitecustomize_chained', _f)
        _s.loader.exec_module(importlib.util.module_from_spec(_s))
        break
'''


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def git(*args, data=None):
    return subprocess.run(['git', *args], input=data, capture_output=True, check=True).stdout.decode().strip()


def history_part():
    refs = list(csv.DictReader(pinned('k26-05-history-refs/references.csv').decode().splitlines()))
    reads = json.loads(pinned('k26-07-tests/reads.json'))
    evening = json.loads(pinned('cnf-opus-dec26-evening-review/history.json'))
    assert len(refs) == 14 and sorted(f"{r['rev']}:{r['path']}" for r in refs) == sorted(reads['revisions'])
    commits, trees, blobs = {}, {}, {}
    for r in refs:
        c = git('rev-parse', r['rev'])
        assert c == r['commit']
        commits[c] = int(git('cat-file', '-s', c))
        parents = [str(p) for p in Path(r['path']).parents]
        for p in parents:
            t = git('rev-parse', f'{c}^{{tree}}' if p == '.' else f'{c}:{p}')
            assert git('cat-file', '-t', t) == 'tree'
            trees[t] = (int(git('cat-file', '-s', t)), 'root' if p == '.' else p if p.count('/') < 2 else
                        'experiments/results/<log directory>')
        b = git('rev-parse', f"{c}:{r['path']}")
        assert b == r['blob'] and git('cat-file', '-t', b) == 'blob'
        blobs[b] = int(git('cat-file', '-s', b))
        assert blobs[b] == int(r['size'])
    files = reads['files']
    assert len(files) == len(set(files)) == 56
    size = {f: Path(f).stat().st_size for f in files}
    oid = {f: git('hash-object', f) for f in files}
    dup = Counter(oid.values())
    work_distinct = {o: size[f] for f, o in oid.items()}
    shared = {o: n for o, n in blobs.items() if o in work_distinct}
    history_only = {o: n for o, n in blobs.items() if o not in work_distinct}
    union = {**blobs, **work_distinct}
    res = dict(
        working_files=dict(files=len(files), bytes=sum(size.values()), distinct_contents=len(work_distinct),
                           distinct_bytes=sum(work_distinct.values()),
                           repeated=sorted(f for f, o in oid.items() if dup[o] > 1),
                           repeated_bytes_saved=sum(size.values()) - sum(work_distinct.values())),
        historical_blobs=dict(objects=len(blobs), bytes=sum(blobs.values()), equal_to_a_working_file=len(shared),
                              equal_bytes=sum(shared.values()), history_only=len(history_only),
                              history_only_bytes=sum(history_only.values())),
        trees=dict(objects=len(trees), bytes=sum(n for n, _ in trees.values()),
                   by_level={lv: dict(objects=sum(x == lv for _, x in trees.values()),
                                      bytes=sum(n for n, x in trees.values() if x == lv))
                             for lv in sorted({x for _, x in trees.values()})}),
        commits=dict(objects=len(commits), bytes=sum(commits.values())),
        git_objects=dict(objects=len(commits) + len(trees) + len(blobs),
                         bytes=sum(commits.values()) + sum(n for n, _ in trees.values()) + sum(blobs.values())),
        distinct_file_contents=dict(contents=len(union), bytes=sum(union.values()),
                                    note='working-file contents and historical blob contents, each distinct content '
                                         'once; excludes trees, commits, packing, file-system metadata and software'))
    # the evening review's numbers, field by field
    ev = dict(objects=evening['objects'], distinct_blob_bytes=evening['distinct_blob_bytes'],
              working_files=evening['working_files'], working_file_bytes=evening['working_file_bytes'],
              unique_contents=evening['unique_contents'], unique_content_bytes=evening['unique_content_bytes'],
              repeated_working_files=evening['repeated_working_files'],
              working_files_matching_history=len(evening['working_files_matching_history']),
              matching_bytes=sum(evening['working_files_matching_history'].values()))
    mine = dict(objects=dict(blob=len(blobs), commit=len(commits), tree=len(trees)),
                distinct_blob_bytes=sum(blobs.values()), working_files=len(files),
                working_file_bytes=sum(size.values()), unique_contents=len(union),
                unique_content_bytes=sum(union.values()), repeated_working_files=res['working_files']['repeated'],
                working_files_matching_history=sum(oid[f] in blobs for f in files),
                matching_bytes=sum(size[f] for f in files if oid[f] in blobs))
    res['evening_history_json'] = {k: dict(evening=ev[k], recomputed=mine[k], agree=ev[k] == mine[k]) for k in ev}
    return res, files


def traced(tmp, name, args):
    site = tmp / 'site'
    site.mkdir(exist_ok=True)
    (site / 'sitecustomize.py').write_text(SITE)
    out = tmp / f'{name}.jsonl'
    env = dict(os.environ, PYTHONPATH=str(site), L26_04_ROOT=os.getcwd(), L26_04_TRACE=str(out))
    p = subprocess.run([sys.executable, '-B', '-m', *args], capture_output=True, text=True, env=env)
    procs = [json.loads(x) for x in out.read_text().splitlines()]
    revs = sorted({a for pr in procs for c in pr['commands'] if c[:1] == ['git'] for a in c[2:]
                   if ':' in a and not a.startswith('-')})
    return dict(exit=p.returncode, processes=len(procs),
                opened=sorted({f for pr in procs for f in pr['opened']}),
                by_process={' '.join(pr['argv'][:1] and [Path(pr['argv'][0]).name]).strip() or '?':
                            len(pr['opened']) for pr in procs},
                git_subcommands=sorted({' '.join(c[:2]) for pr in procs for c in pr['commands'] if c[:1] == ['git']}),
                revisions=revs)


def main():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    hist, files = history_part()
    tmp = Path(tempfile.mkdtemp(prefix='l26-04-')).resolve()
    try:
        comp = tmp / 'companion'
        shutil.copytree(R / 'i26-07-corrected-tables', comp)
        for f in ('changes.csv', 'tables.json'):
            shutil.copyfile(R / 'k26-01-complete-changes' / f, comp / f)
        runs = {'reader, I26-07 (default)': traced(tmp, 'reader', ['experiments.claude_k26_06_reader']),
                'reader, complete companion': traced(tmp, 'readerc', ['experiments.claude_k26_06_reader', '--tables',
                                                                      str(comp)]),
                'report (L26-01 exporter)': traced(tmp, 'report', ['experiments.claude_l26_01_export', '--out',
                                                                   str(tmp / 'report')])}
    finally:
        shutil.rmtree(tmp)
    assert [r['exit'] for r in runs.values()] == [4, 0, 0], {k: r['exit'] for k, r in runs.items()}
    reader = set(runs['reader, I26-07 (default)']['opened'])
    reader_c = set(runs['reader, complete companion']['opened'])
    report = set(runs['report (L26-01 exporter)']['opened'])
    k7 = set(files)
    refs = sorted(json.loads(pinned('k26-07-tests/reads.json'))['revisions'])
    comparison = dict(
        reader_equals_k26_07_trace=dict(agree=reader | {'experiments/results/k26-01-complete-changes/changes.csv',
                                                        'experiments/results/k26-01-complete-changes/tables.json'}
                                        == k7, reader_files=len(reader), k26_07_files=len(k7)),
        reader_companion_extra=sorted(reader_c - reader),
        report_only=sorted(report - reader),
        reader_not_in_report=sorted(reader - report),
        report_outside_k26_07_set=sorted(report - k7),
        revisions=dict(reader=runs['reader, I26-07 (default)']['revisions'] == refs,
                       companion=runs['reader, complete companion']['revisions'] == refs,
                       report=runs['report (L26-01 exporter)']['revisions'] == refs))
    extra = comparison['report_outside_k26_07_set']
    comparison['report_outside_k26_07_bytes'] = sum(Path(f).stat().st_size for f in extra)
    union = sorted(report | reader | reader_c | k7)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'dependencies.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['path', 'bytes', 'blob', 'reader', 'reader_companion', 'report', 'k26_07_set'])
        for f in union:
            w.writerow([f, Path(f).stat().st_size, git('hash-object', f), f in reader, f in reader_c, f in report,
                        f in k7])
    for r in runs.values():
        r.pop('revisions')
    (OUT / 'scope.json').write_text(json.dumps(dict(
        task='L26-04', inputs=PINS, modules=MODULES, history=hist, runs=runs, comparison=comparison,
        historical_references=refs), indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in hist.items() if k != 'evening_history_json'}, indent=1))
    print('evening history.json:', {k: v['agree'] for k, v in hist['evening_history_json'].items()})
    print(json.dumps({k: dict(exit=r['exit'], processes=r['processes'], files=len(r['opened']),
                              git=r['git_subcommands']) for k, r in runs.items()}, indent=1))
    print(json.dumps(comparison, indent=1))


if __name__ == '__main__':
    main()
