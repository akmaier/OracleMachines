"""E27-07: the three revised readers (E27-01 totals, E27-02 trace, E27-03 saved reports) in moved copies together.
Each copy holds exactly the union of the three traced manifests (experiments/results/e27-0{1,2,3}-*/manifest.json;
every file is checked against its recorded blob first) and the history objects they reference, with no HEAD and no
index; it is built in one directory, edited, then renamed and moved under another parent. All three --check commands
run unchanged in every copy; the tree is hashed before and after.
Cases (edits only in the copies):
  complete
  afternoon union 333        the union total 332 -> 333 in the C27-03 trace and the D27-08 record (the 16:00 control)
  afternoon fields           c27-04-selected/summary.json removed and the saved C27-08 report.md 312 -> 313
  missing input              u24-08-archive-table/archive_table.json removed
  changed saved field        the saved D27-02 report.json: checked.total 312 -> 313
  consistent tables          positions on checked originals 408 -> 409 in the trace (total and recount text) and the
                             D27-08 record
  combination                missing input + changed saved field + consistent tables
  probes for a missed case   single edits outside what the readers compare: a prose entry of the saved C27-08
                             report.json; a list hash in the committed D27-04 originals.csv; a count stored as a
                             number instead of a string in the saved C27-08 report.json; and, with the selected-group
                             summary removed, a saved slot of one of its unavailable fields
For each case and reader the required status lines (named per edit) and the expected exit are checked. E27-03
also exits 1 on edits to the C27-03 trace or the D27-08 record: the C27-07 check it runs first compares them, but
names only 'C27-07 combined reader: disagreement', not the row; such a line is recorded as unnamed detection. An edit is
missed when no reader prints a line naming it. The smallest missed cases (fewest edited files) are listed.
Outputs: experiments/results/e27-07-isolated/{cases.json, missed.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_e27_07_isolated      (eleven copies, about 10 min)
Exit 0 when every copy ran isolated and clean and every required line and exit was found; the probes are expected to
be missed and are recorded, not counted as failures.
Written by Opus (Claude Opus 5.5) for todo.md task E27-07.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'e27-07-isolated'
MODULES = {'experiments/claude_e27_01_totals.py': '247d53e1',
           'experiments/claude_e27_02_trace.py': '60f90929',
           'experiments/claude_e27_03_saved.py': '5ffcba04',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb'}
MANIFESTS = {'experiments/results/e27-01-totals/manifest.json': '9d321f9a',
             'experiments/results/e27-02-trace/manifest.json': 'dcc531c5',
             'experiments/results/e27-03-saved/manifest.json': '6e29bde7'}
READERS = {'E27-01': 'experiments.claude_e27_01_totals', 'E27-02': 'experiments.claude_e27_02_trace',
           'E27-03': 'experiments.claude_e27_03_saved'}
TRACE, RECORD = R / 'c27-03-trace/rows.csv', R / 'd27-08-record/record.csv'
MD, C8J, D2J = R / 'c27-08-report/report.md', R / 'c27-08-report/report.json', R / 'd27-02-types/report.json'
UNION = 'selected, serial and paired positions, united by identity'
P408 = 'positions on checked originals'


def sub(path, old, new):
    t = path.read_text()
    assert t.count(old) == 1, (path, old, t.count(old))
    path.write_text(t.replace(old, new))


def jedit(path, fn):
    d = json.loads(path.read_text())
    fn(d)
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')


EDITS = {  # name: (files touched, edit)
    'union 333 in trace': ([TRACE], lambda w: sub(w / TRACE, ',positions,332,,,', ',positions,333,,,')),
    'union 333 in record': ([RECORD], lambda w: sub(w / RECORD, ',positions,332,,,', ',positions,333,,,')),
    'selected-group summary removed': ([R / 'c27-04-selected/summary.json'],
                                       lambda w: (w / R / 'c27-04-selected/summary.json').unlink()),
    'saved report.md 313': ([MD], lambda w: sub(w / MD, '| checked originals | 312 | 169 | 143 |',
                                                '| checked originals | 313 | 169 | 143 |')),
    'u24-08 json removed': ([R / 'u24-08-archive-table/archive_table.json'],
                            lambda w: (w / R / 'u24-08-archive-table/archive_table.json').unlink()),
    'saved D27-02 json 313': ([D2J], lambda w: jedit(w / D2J, lambda d: d['numbers']['checked']['fields']['total']
                                                       .update(value=313))),
    '408 -> 409 in trace': ([TRACE], lambda w: (sub(w / TRACE, ',408,,,unavailable (blank),',
                                                     ',409,,,unavailable (blank),'),
                                                 sub(w / TRACE, ',408 ( / ),', ',409 ( / ),'))),
    '408 -> 409 in record': ([RECORD], lambda w: sub(w / RECORD, ',408,,,unavailable (blank),',
                                                     ',409,,,unavailable (blank),')),
    # probes
    'prose entry of the saved C27-08 json': ([C8J], lambda w: jedit(w / C8J, lambda d: d['not_concluded'].remove(
        'speed comparison'))),
    'list hash in the committed D27-04 originals.csv': ([R / 'd27-04-lists/originals.csv'], lambda w: sub(
        w / R / 'd27-04-lists/originals.csv', ',5b9c72296c3f1a63,', ',0000000000000000,')),
    'count stored as a number in the saved C27-08 json': ([C8J], lambda w: jedit(
        w / C8J, lambda d: d['numbers']['checked']['value'].update(SAT=int(d['numbers']['checked']['value']['SAT'])))),
    'saved slot of an unavailable field (one observation anywhere)': ([MD], lambda w: sub(
        w / MD, '| one observation anywhere | 199 |', '| one observation anywhere | 200 |')),
}
# lines that name each edit (any reader); a missed edit has none
NAMES = {
    'union 333 in trace': [f'   {UNION} | C27-03 trace: disagreement', f'   C27-03 trace | {UNION} | value: disagreement'],
    'union 333 in record': [f'   {UNION} | D27-08 record: disagreement', f'   D27-08 record | {UNION} | value: disagreement'],
    'selected-group summary removed': ['C27-04 selected group: missing input'],
    'saved report.md 313': ['   saved C27-08 report.md | checked.total: disagreement'],
    'u24-08 json removed': ['D27-04 regeneration: missing input'],
    'saved D27-02 json 313': ['   saved D27-02 report.json | checked.total: disagreement'],
    '408 -> 409 in trace': [f'   C27-03 trace | {P408} | value vs fresh recount: disagreement',
                            f'   C27-03 trace | {P408} | recount: disagreement'],
    '408 -> 409 in record': [f'   D27-08 record | {P408} | value vs fresh recount: disagreement'],
    'prose entry of the saved C27-08 json': ['   saved C27-08 report.json | not_concluded'],
    'list hash in the committed D27-04 originals.csv': ['originals.csv: disagreement', 'D27-04 lists: disagreement'],
    'count stored as a number in the saved C27-08 json': ['   saved C27-08 report.json | checked.SAT'],
    'saved slot of an unavailable field (one observation anywhere)': [
        '   saved C27-08 report.md | one_anywhere.total: disagreement'],
}
CASES = {  # case: (edits, expected exits by reader, probe)
    'complete': ((), dict(E2701=0, E2702=0, E2703=0), False),
    'afternoon union 333 (both tables)': (('union 333 in trace', 'union 333 in record'),
                                          dict(E2701=1, E2702=1, E2703=1), False),
    'afternoon fields (summary removed + saved report.md 313)': (
        ('selected-group summary removed', 'saved report.md 313'), dict(E2701=0, E2702=0, E2703=1), False),
    'missing input alone (u24-08 json removed)': (('u24-08 json removed',), dict(E2701=2, E2702=0, E2703=2), False),
    'changed saved field alone (D27-02 json 313)': (('saved D27-02 json 313',), dict(E2701=0, E2702=0, E2703=1),
                                                    False),
    'consistent tables alone (408 -> 409)': (('408 -> 409 in trace', '408 -> 409 in record'),
                                             dict(E2701=0, E2702=1, E2703=1), False),
    'combination (missing input + changed saved field + consistent tables)': (
        ('u24-08 json removed', 'saved D27-02 json 313', '408 -> 409 in trace', '408 -> 409 in record'),
        dict(E2701=2, E2702=1, E2703=1), False),
    'probe: prose entry of the saved C27-08 json': (('prose entry of the saved C27-08 json',),
                                                   dict(E2701=0, E2702=0, E2703=0), True),
    'probe: list hash in the committed D27-04 originals.csv': (
        ('list hash in the committed D27-04 originals.csv',), dict(E2701=0, E2702=0, E2703=0), True),
    'probe: count stored as a number in the saved C27-08 json': (
        ('count stored as a number in the saved C27-08 json',), dict(E2701=0, E2702=0, E2703=0), True),
    'probe: summary removed + saved slot of an unavailable field': (
        ('selected-group summary removed', 'saved slot of an unavailable field (one observation anywhere)'),
        dict(E2701=0, E2702=0, E2703=2), True),
}


def main():
    from experiments import claude_a27_07_isolated as a7
    bad = [p for p, h in {**MODULES, **MANIFESTS}.items() if not sha256(Path(p).read_bytes()).hexdigest().startswith(h)]
    assert not bad, bad
    files, revs = {}, set()
    for m in MANIFESTS:
        d = json.loads(Path(m).read_text())
        for f, v in d['files'].items():
            assert files.setdefault(f, v['blob']) == v['blob'], f
        revs |= set(d['revisions'])
    files = dict(sorted(files.items()))
    assert all(a7.blob(f) == b for f, b in files.items())
    kinds, _ = a7.objects(sorted(revs))
    objects = {k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')}
    print('union manifest:', len(files), 'files,', len(revs), 'references', objects, file=sys.stderr, flush=True)
    for e, (touched, _) in EDITS.items():
        assert all(str(t) in files for t in touched), (e, touched)
    res = {}
    tmp = Path(tempfile.mkdtemp(prefix='e27-07-')).resolve()
    try:
        for n, (case, (edits, expect, probe)) in enumerate(CASES.items()):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            for e in edits:
                EDITS[e][1](work)
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(sorted(kinds)) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {n} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
            env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                  capture_output=True).returncode == 0
            before = a7.hashes(work)
            objs = a7.git('--git-dir', str(db), 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)')
            out, clean = {}, True
            for name, mod in READERS.items():
                p = subprocess.run([sys.executable, '-B', '-m', mod, '--check'], cwd=work, env=env,
                                   capture_output=True, text=True)
                out[name] = dict(exit=p.returncode, stderr_empty=not p.stderr.strip(), lines=p.stdout.splitlines(),
                                 final=(p.stdout.strip().splitlines() or [''])[-1])
                clean &= not p.stderr.strip()
            lines = [x for r in out.values() for x in r['lines']]
            named = {e: [x for x in lines for nm in NAMES[e] if x.startswith(nm)] for e in edits}
            missed = [e for e, v in named.items() if not v]
            unnamed = [x for x in lines if x.startswith('C27-07 combined reader: disagreement')]
            exits = {k.replace('-', ''): v['exit'] for k, v in out.items()}
            isolated = (clean and not head and not (db / 'index').exists() and a7.hashes(work) == before and
                        a7.git('--git-dir', str(db), 'cat-file', '--batch-all-objects',
                               '--batch-check=%(objectname)') == objs)
            res[case] = dict(edits=list(edits), files_edited=sorted({str(t) for e in edits for t in EDITS[e][0]}),
                             probe=probe, exits=exits, expected_exits=expect, exits_as_expected=exits == expect,
                             named={e: v[:3] for e, v in named.items()}, missed=missed, unnamed_detection=unnamed, isolated_and_clean=isolated,
                             head_resolves=head, readers=out)
            res[case]['ok'] = isolated and exits == expect and (probe or not missed)
            print(case, exits, 'missed', missed, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    missed_cases = [dict(case=c, edits=r['edits'], files_edited=r['files_edited'], missed=r['missed'],
                         exits=r['exits']) for c, r in res.items() if r['missed']]
    fewest = min((len(m['files_edited']) for m in missed_cases), default=0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cases.json').write_text(json.dumps(dict(
        task='E27-07', files=len(files), references=sorted(revs), objects=objects, manifests=MANIFESTS,
        modules=MODULES, cases=res), indent=1, sort_keys=True) + '\n')
    (OUT / 'missed.json').write_text(json.dumps(dict(
        task='E27-07', missed=missed_cases,
        smallest=[m for m in missed_cases if len(m['files_edited']) == fewest]), indent=1, sort_keys=True) + '\n')
    ok = True
    for c, r in res.items():
        ok &= r['ok']
        print('##', 'OK ' if r['ok'] else 'BAD', c, '| exits', r['exits'], '(expected', r['expected_exits'], ')',
              '| missed', r['missed'], '| isolated', r['isolated_and_clean'])
        for e, v in r['named'].items():
            for x in v[:2]:
                print('    ', e, '->', x.strip()[:170])
        for k, v in r['readers'].items():
            print('    ', k, v['final'][:60])
    print('smallest missed:', [(m['case'], m['files_edited']) for m in missed_cases if len(m['files_edited']) == fewest])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
