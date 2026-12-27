"""B27-08: the consolidated reader record.
--check (read-only) runs the B27-07 combined check, B27-04, B27-05 and B27-06 with their outputs redirected and compared
byte for byte with the committed outputs, then rebuilds this record and compares it; exit 0 all agree, 2 any check
reports unavailable evidence, else 1.
The record (record.csv, record.json) gives every denominator with a source link: a committed output file and the exact
key inside it (a JSON path, or a CSV column = value), resolved on every run and required to give the recorded total and
SAT / UNSAT split. It adds a compact table of overlap and receipt limits, the unsupported inferences, and the cases the
existing evidence cannot distinguish.
The build also traces --check (L26-04 audit hook, imported unchanged) and checks the declared dependencies in moved
copies without HEAD (A27-07 helpers, imported unchanged): with every declared file and object, and with one declared
working file removed, which must then not pass.
Outputs: experiments/results/b27-08-record/{record.csv, record.json, dependencies.json, isolation.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_b27_08_record --check     (read-only reader check)
  python3 -B -m experiments.claude_b27_08_record             (build, trace, isolation)
Written by Opus (Claude Opus 5.5) for todo.md task B27-08.
"""
import argparse
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_b27_07_replay.py': '480ba877acf29009dc4b237836c69161c267c7d4d4e692d02d06e919637df0cc',
           'experiments/claude_b27_04_mixed.py': '8e97c0bef88dcdbb35c3b99e14b520e77f0760f3b80c59bea71e1332ac8c5199',
           'experiments/claude_b27_05_classes.py': 'd44219de6fa0e62721d25f45ead70f9408c1fe1238162397867168fabc8860a7',
           'experiments/claude_b27_06_receipts.py': '21c004a24f4e4575fb3a07cd94d6b73d0529abb2358add02da5b0385c1467a23',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
R = Path('experiments/results')
OUT = R / 'b27-08-record'
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
CHECKS = {
    'B27-07 combined check': (['-m', 'experiments.claude_b27_07_replay', '--check'], None, ()),
    'B27-04 mixed outcomes': (['-c', REDIRECT, 'experiments.claude_b27_04_mixed', '{out}'], 'b27-04-mixed',
                              ('positions.csv', 'originals.csv', 'summary.json')),
    'B27-05 classes and receipts': (['-c', REDIRECT, 'experiments.claude_b27_05_classes', '{out}'],
                                    'b27-05-classes', ('originals.csv', 'summary.json', 'controls.json')),
    'B27-06 receipt requirements': (['-c', REDIRECT, 'experiments.claude_b27_06_receipts', '{out}'],
                                    'b27-06-receipts', ('originals.csv', 'summary.json', 'controls.json')),
}
LEDGER = 'b27-03-ledger/ledger.csv'
# (group, denominator, source file under experiments/results, key, producing task)
EXTRA = [
    ('mixed outcomes', 'timed originals with mixed outcomes', 'b27-04-mixed/summary.json', ['mixed'], 'B27-04'),
    ('mixed outcomes', '... fit and failure in one condition (a true repetition)', 'b27-04-mixed/summary.json',
     ['mixed', 'fit_and_failure_share_a_condition'], 'B27-04'),
    ('mixed outcomes', '... fit and failure in one log, across arms only', 'b27-04-mixed/summary.json',
     ['mixed', 'fit_and_failure_share_a_log_only'], 'B27-04'),
    ('mixed outcomes', '... fit and failure only across logs', 'b27-04-mixed/summary.json',
     ['mixed', 'fit_and_failure_only_across_logs'], 'B27-04'),
    ('mixed outcomes', 'timed originals with only in-budget positions', 'b27-04-mixed/summary.json', ['only_fit'],
     'B27-04'),
    ('mixed outcomes', '... with a single observation', 'b27-04-mixed/summary.json',
     ['only_fit', 'single_observation'], 'B27-04'),
    ('mixed outcomes', '... with three repetitions of one condition', 'b27-04-mixed/summary.json',
     ['only_fit', 'by_kind', 'repetitions only'], 'B27-04'),
    ('classes and receipts', 'worker digest measured later, same-call receipt', 'b27-05-classes/summary.json',
     ['qualifying_x_receipt', 'worker digest in its witness, measured later | receipt from the same call'], 'B27-05'),
    ('classes and receipts', 'pre-call table and check, same-call receipt', 'b27-05-classes/summary.json',
     ['qualifying_x_receipt', 'pre-call table and check | receipt from the same call'], 'B27-05'),
    ('classes and receipts', 'pre-call table and check, receipt by identical content', 'b27-05-classes/summary.json',
     ['qualifying_x_receipt', 'pre-call table and check | receipt by content (another call, equal bytes)'],
     'B27-05'),
    ('classes and receipts', 'digest in own row, same-call receipt', 'b27-05-classes/summary.json',
     ['qualifying_x_receipt', 'digest in own row | receipt from the same call'], 'B27-05'),
    ('classes and receipts', 'first qualifying record not on the selected call', 'b27-05-classes/summary.json',
     ['qualifying_record_is_selected', 'False'], 'B27-05'),
    ('classes and receipts', 'strongest record on another call on the digest', 'b27-05-classes/summary.json',
     ['strongest_where', 'another call on the digest'], 'B27-05'),
    ('classes and receipts', 'strongest record not a call row', 'b27-05-classes/summary.json',
     ['strongest_where', 'not a call row of the 480'], 'B27-05'),
    ('receipt requirements', 'R1 at least one in-budget position', 'b27-06-receipts/summary.json',
     ['levels', 0, 'kept'], 'B27-06'),
    ('receipt requirements', 'R2 an own-file verified receipt on an in-budget position', 'b27-06-receipts/summary.json',
     ['levels', 1, 'kept'], 'B27-06'),
    ('receipt requirements', 'R3 a receipt on the selected call', 'b27-06-receipts/summary.json',
     ['levels', 2, 'kept'], 'B27-06'),
    ('receipt requirements', 'R4 a clean exit on the selected call', 'b27-06-receipts/summary.json',
     ['levels', 3, 'kept'], 'B27-06'),
    ("receipt requirements", "R4' a receipt and a clean exit on any one call", 'b27-06-receipts/summary.json',
     ['alternative_R4_any_one_call'], 'B27-06'),
    ('receipt requirements', 'originals lost for a wrong answer', 'b27-06-receipts/summary.json', ['wrong_answers'],
     'B27-06'),
]
BASIS = {'B27-04': 'raw (I26-01 census of the 480 positions)',
         'B27-05': 'prior (U24-08 / U24-05 classes, I26-02 receipts), reconciled',
         'B27-06': 'raw + prior (I26-02 receipts, B27-03 exits)'}
LIMITS = [  # (limit, value, source denominators)
    ('in-budget calls with a receipt and a clean exit on the same call', '0 of 282',
     "R4' a receipt and a clean exit on any one call"),
    ('selected calls with an exit record', '0 of 215 (the union of selected, serial and paired positions: 0 of 332)',
     'exit records on the united selected, serial and paired positions'),
    ('selected calls authenticated by their own receipt', '213 of 215; 02582, 02830 by identical content only',
     'R3 a receipt on the selected call'),
    ('clean in-budget exits on calls with a verified receipt', '0 of 5 (all on the 30 unreceipted calls)',
     'clean exits on in-budget calls on checked originals'),
    ('timed originals resting on a single observation', '199 of 215', '... with a single observation'),
    ('mixed originals whose outcomes differ within one condition', '1 of 12 (02401)',
     '... fit and failure in one condition (a true repetition)'),
    ('strongest input identity on a call other than the selected one', '4 of 215, plus 1 from a review file',
     'strongest record on another call on the digest'),
    ('reason memberships of the 97 read from prior records, not raw rows', '7 of 107',
     'reason memberships of the 97 exclusions'),
]
UNSUPPORTED_NEW = [
    ('that the in-budget result of a single-observation original repeats',
     '199 of the 215 timed originals were observed once; no repetition exists to compare'),
    ('that outcome differences between logs or arms are run-to-run variation of one condition',
     '11 of the 12 mixed originals differ only between conditions; only 02401 differs within one'),
    ("that a stronger input-identity class authenticates the timed call's output",
     'for 02583, 02871, 02895 the strongest identity is on an exit record without a verified receipt; identity and '
     'authentication come from different calls'),
    ('that any call on this archive is both authenticated and cleanly terminated',
     "R4' holds for 0 originals; the five clean in-budget exits all lack a verified receipt"),
    ('a success rate under receipt requirements for other inputs',
     'R1-R4 are counts on the 312 originals of one archive'),
]
INDISTINGUISHABLE = [
    ('199 single-observation originals', 'a repeatable in-budget result', 'a one-off success under that condition',
     'one observation per original'),
    ('02401 in r19-02, arm v7k23', 'the in-budget call is typical', 'the three timeouts are typical',
     'one fit and three timeouts under one condition; no further repetitions'),
    ('11 mixed originals across conditions', 'the condition (log, load, clock reading, arm) caused the difference',
     'run-to-run variation', 'no condition holds both outcomes'),
    ('213 selected calls with a receipt', 'a clean termination after the certified output',
     'a kill after the output was written', 'no exit record on any selected call'),
    ('02582, 02830', 'the selected call produced the verified bytes', 'only another call did',
     'the receipt matches by identical content, not by call'),
    ('the 30 unreceipted in-budget calls (5 with clean exits)', 'their outputs were correct',
     'their outputs were wrong or absent', 'no verified record exists for them'),
    ('7 prior memberships (timeout-only files 2, X251 other evidence 5)', 'the prior classification holds on the raw rows',
     'it does not', 'U24-08 and P24-08 are read, not recomputed'),
]


def pinned_modules():
    for p, h in MODULES.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p


def resolve(src, key):
    """(found, value) for a source link: a JSON path, or for the ledger CSV the row of that denominator."""
    p = R / src
    if not p.is_file():
        return False, None
    if src.endswith('.csv'):
        row = next((r for r in csv.DictReader(io.StringIO(p.read_text())) if r['denominator'] == key[0]), None)
        return (row is not None), row and dict(total=int(row['total']), SAT=row['SAT'] and int(row['SAT']),
                                              UNSAT=row['UNSAT'] and int(row['UNSAT']))
    v = json.loads(p.read_text())
    for k in key:
        try:
            v = v[k]
        except (KeyError, IndexError, TypeError):
            return False, None
    return True, dict(total=v['total'], SAT=v['SAT'], UNSAT=v['UNSAT'])


def record():
    rows = []
    for r in csv.DictReader(io.StringIO((R / LEDGER).read_text())):
        rows.append(dict(group='ledger', denominator=r['denominator'], source=f'{R}/{LEDGER}',
                         key=json.dumps(['denominator', r['denominator']], ensure_ascii=False), task='B27-03',
                         basis=r['basis'], link=[r['denominator']]))
    for g, d, src, key, task in EXTRA:
        rows.append(dict(group=g, denominator=d, source=f'{R}/{src}', key=json.dumps(key, ensure_ascii=False),
                         task=task, basis=BASIS[task], link=key))
    out, problems = [], []
    for r in rows:
        src = r['source'][len(str(R)) + 1:]
        found, v = resolve(src, r.pop('link'))
        if not found:
            problems.append(f"{r['denominator']}: source link does not resolve ({r['source']} {r['key']})")
            v = dict(total='', SAT='', UNSAT='')
        out.append(dict(r, total=v['total'], SAT=v['SAT'], UNSAT=v['UNSAT'], resolved=found))
    by = {r['denominator']: r for r in out}
    limits = []
    for name, value, den in LIMITS:
        if den not in by:
            problems.append(f'limit {name}: no denominator {den}')
        limits.append(dict(limit=name, value=value, denominator=den, source=by.get(den, {}).get('source', ''),
                           total=by.get(den, {}).get('total', '')))
    ledger = json.loads((R / 'b27-03-ledger/ledger.json').read_text())
    unsupported = [dict(claim=u['claim'], why=u['why'], from_task='B27-03') for u in ledger['unsupported']]
    unsupported += [dict(claim=c, why=w, from_task='B27-08') for c, w in UNSUPPORTED_NEW]
    alternatives = [dict(population=p, alternative_a=a, alternative_b=b, why_not_distinguishable=w)
                    for p, a, b, w in INDISTINGUISHABLE]
    return out, dict(task='B27-08', reproduce='python3 -B -m experiments.claude_b27_08_record --check',
                     denominators=len(out), resolved=sum(r['resolved'] for r in out), problems=problems,
                     limits=limits, unsupported=unsupported, indistinguishable=alternatives, rows=out)


def write(rows, rec, d):
    d.mkdir(parents=True, exist_ok=True)
    with (d / 'record.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['group', 'denominator', 'total', 'SAT', 'UNSAT', 'basis', 'task', 'source',
                                           'key', 'resolved'], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (d / 'record.json').write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n')


def check():
    pinned_modules()
    tmp = Path(tempfile.mkdtemp(prefix='b27-08c-')).resolve()
    res = {}
    try:
        for name, (args, committed, outs) in CHECKS.items():
            out = tmp / name.replace(' ', '_')
            p = subprocess.run([sys.executable, '-B', *[x.replace('{out}', str(out)) for x in args]],
                               capture_output=True, text=True)
            r = dict(exit=p.returncode, traceback='Traceback' in p.stderr)
            if committed:
                r['differs'] = [f for f in outs if not (out / f).is_file() or
                                (out / f).read_bytes() != (R / committed / f).read_bytes()]
            else:
                r['lines'] = p.stdout.strip().splitlines()
            res[name] = r
        rows, rec = record()
        write(rows, rec, tmp / 'record')
        res['B27-08 record'] = dict(exit=1 if rec['problems'] else 0, traceback=False, differs=[
            f for f in ('record.csv', 'record.json') if (tmp / 'record' / f).read_bytes() != (OUT / f).read_bytes()])
    finally:
        shutil.rmtree(tmp)
    for k, v in res.items():
        said = ('' if 'differs' not in v else 'outputs identical' if not v['differs'] else
                f"outputs differ: {', '.join(v['differs'])}")
        print(f"{k}: exit {v['exit']}{' TRACEBACK' if v['traceback'] else ''} {said}".rstrip())
        for line in v.get('lines', []):
            print('   ' + line)
    if any(v['exit'] == 2 for v in res.values()):
        return 2
    return 1 if any(v['exit'] or v.get('differs') or v['traceback'] for v in res.values()) else 0


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_b27_08_record.py' in tracked, 'git add this module and its outputs before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='b27-08-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_b27_08_record', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        deps = dict(task='B27-08', command='python3 -B -m experiments.claude_b27_08_record --check', exit=t['exit'],
                    processes=t['processes'], count=len(files), bytes=sum(Path(f).stat().st_size for f in files),
                    files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                    revisions=t['revisions'], objects={k: sum(v == k for v in kinds.values())
                                                       for k in ('commit', 'tree', 'blob')},
                    git_subcommands=t['git_subcommands'],
                    git_commands_needing_head_or_index=[c for c in cmds if any(a.startswith('HEAD') for a in
                                                                               c.split()[1:]) or c.split()[1] in
                                                        ('ls-files', 'ls-tree', 'status', 'log', 'diff')])
        drop = f'{R}/i26-01-log-sections/positions.csv'
        assert drop in files
        res = {}
        for label, omit in (('all declared', None), (f'one declared file removed ({drop})', drop)):
            first = tmp / 'built here' / str(len(res))
            work = first / 'checkout'
            for f in files:
                if f != omit:
                    (work / f).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, work / f)
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(sorted(kinds)) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {len(res)} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            before = a7.hashes(work)
            env = dict(os.environ, GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            env.pop('PYTHONPATH', None)
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_b27_08_record', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            res[label] = dict(files=len(before), objects=len(kinds), exit=p.returncode,
                              lines=[x for x in p.stdout.splitlines() if not x.startswith('   ')],
                              traceback_in_stderr='Traceback' in p.stderr, input_tree_preserved=a7.hashes(work) == before)
            print(label, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return deps, res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_b27_08_record')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    ap.add_argument('--record-only', action='store_true', help='write record.csv / record.json only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    pinned_modules()
    rows, rec = record()
    write(rows, rec, OUT)
    for r in rows:
        print(f"{r['total']!s:>4} {r['SAT']!s:>4} {r['UNSAT']!s:>4} {r['task']} {r['denominator']}")
    print('resolved', rec['resolved'], 'of', rec['denominators'], '| problems', rec['problems'])
    if a.record_only:
        return 1 if rec['problems'] else 0
    deps, res = isolation()
    (OUT / 'dependencies.json').write_text(json.dumps(dict(deps, modules=MODULES), indent=1, sort_keys=True) + '\n')
    (OUT / 'isolation.json').write_text(json.dumps(dict(task='B27-08', results=res), indent=1, sort_keys=True) + '\n')
    print('dependencies:', deps['count'], 'files,', deps['bytes'], 'B,', len(deps['revisions']), 'references',
          deps['objects'], '| needing HEAD:', deps['git_commands_needing_head_or_index'], '| traced exit', deps['exit'])
    for k, v in res.items():
        print('##', k, '| exit', v['exit'], '| preserved', v['input_tree_preserved'])
        for line in v['lines']:
            print('   ', line)
    ok = (not rec['problems'] and deps['exit'] == 0 and not deps['git_commands_needing_head_or_index']
          and res['all declared']['exit'] == 0 and all(v['input_tree_preserved'] for v in res.values())
          and [v['exit'] for v in res.values()][1] != 0)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
