"""C27-02: the reader check with missing input, disagreement and internal failure kept apart.
--check (read-only) runs the B27-08 checks (B27-07 combined, B27-04, B27-05, B27-06, the record rebuild). Each child
check is first preflighted against its declared inputs, then run, and is given a set of classes:
  missing input       a declared working file or historical reference is absent, or a committed output to compare
                      with is absent, or the child itself exits 2
  disagreement        a declared input differs from its pin (sha256 or Git blob), a committed output is unreadable or
                      differs from the rebuild, or the child exits 1 without a traceback (its own failed comparison)
  internal failure    the child was killed (time limit or signal), or exited non-zero with a traceback while every
                      declared input was present and as pinned
Declared inputs: B27-07 uses its traced dependencies.json (114 files with blobs, 14 historical references); B27-04,
B27-05 and B27-06 use their own PINS. Outputs are compared only when the child exited 0: a committed output is never
taken as reproduced when its rebuild failed. Record rows produced by a child that is not ok are reported as
'not reproduced' with that child's classes, whatever the committed value says.
Every check prints one line with its classes and its raw exit; B27-07's sub-check lines are kept verbatim.
Exit rule: 1 if any check has a disagreement or an internal failure; otherwise 2 if any check has missing input;
otherwise 0. (B27-08 and C27-01 give 2 precedence; here a positive finding of a problem is never hidden by an
absent one, and the per-class lines list every check in each class.)
--limit NAME=SECONDS sets a child's time limit (default 900 s); the controls use it to make one child fail.
The build (no --check) runs eight controls in moved copies without HEAD (B27-08's declared files, C27-01, this
module and B27-07's dependencies.json, which the preflight reads; the 53 declared objects): complete; i26-01 positions.csv missing; the D17-01 runs.jsonl blob missing; a total
altered in b27-04-mixed/summary.json; B27-05 killed by its time limit; and three combinations. C27-01 --check is run on
each copy for comparison.
Output: experiments/results/c27-02-failures/controls.json
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_c27_02_failures --check     (read-only reader check, about 70 s)
  python3 -B -m experiments.claude_c27_02_failures             (controls, about 20 min)
Written by Opus (Claude Opus 5.5) for todo.md task C27-02.
"""
import argparse
import csv
from hashlib import sha1, sha256
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_b27_08_record.py': '2c2e375faa1c0ce74be96a79e1afb4dc51fda2fe5e8f27509d4fd285bf1630d5',
           'experiments/claude_c27_01_reader.py': '8b84e78719bbcd7c310a69b7510adeaad2f99aca5854f2d23f7c0a6374b70cf1',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb'}
R = Path('experiments/results')
OUT = R / 'c27-02-failures'
B27_07_DEPS = 'b27-07-replay/dependencies.json'
PIN_MODULES = {'B27-04 mixed outcomes': 'experiments.claude_b27_04_mixed',
               'B27-05 classes and receipts': 'experiments.claude_b27_05_classes',
               'B27-06 receipt requirements': 'experiments.claude_b27_06_receipts'}
PRODUCER = {'B27-03': 'B27-07 combined check', 'B27-04': 'B27-04 mixed outcomes',
            'B27-05': 'B27-05 classes and receipts', 'B27-06': 'B27-06 receipt requirements'}
MISSING, DISAGREE, FAILURE = 'missing input', 'disagreement', 'internal failure'
RULE = '1 if any disagreement or internal failure; otherwise 2 if any missing input; otherwise 0'


def blob(b):
    return sha1(b'blob %d\0' % len(b) + b).hexdigest()


def history_present(ref):
    return subprocess.run(['git', 'cat-file', '-e', ref], capture_output=True).returncode == 0


def preflight(name, findings):
    """Declared inputs of one child: (missing, altered) lists of descriptions."""
    missing, altered = [], []
    if name == 'B27-07 combined check':
        deps_path = R / B27_07_DEPS
        s, why = findings(B27_07_DEPS)
        if s != 'ok':
            return [f'{deps_path} ({why})'], []
        deps = json.loads(deps_path.read_text())
        for f, v in sorted(deps['files'].items()):
            p = Path(f)
            if not p.is_file():
                missing.append(f)
            elif blob(p.read_bytes()) != v['blob']:
                altered.append(f)
        missing += [f'history {r}' for r in deps['revisions'] if not history_present(r)]
    else:
        pins = importlib.import_module(PIN_MODULES[name]).PINS
        for rel, h in sorted(pins.items()):
            p = R / rel
            if not p.is_file():
                missing.append(str(p))
            elif sha256(p.read_bytes()).hexdigest() != h:
                altered.append(str(p))
    return missing, altered


def run_child(b8, name, tmp, limit, findings):
    args, committed, outs = b8.CHECKS[name]
    out = tmp / name.replace(' ', '_')
    missing, altered = preflight(name, findings)
    r = dict(missing=missing, altered=altered, outputs={}, lines=[], traceback=False, killed='')
    try:
        p = subprocess.run([sys.executable, '-B', *[x.replace('{out}', str(out)) for x in args]],
                           capture_output=True, text=True, timeout=limit)
        r.update(raw_exit=p.returncode, traceback='Traceback' in p.stderr)
        if p.returncode < 0:
            r['killed'] = f'signal {-p.returncode}'
        if not committed:
            r['lines'] = p.stdout.strip().splitlines()
    except subprocess.TimeoutExpired:
        r.update(raw_exit=None, killed=f'time limit {limit:g} s')
    classes = set()
    if r['killed']:
        classes.add(FAILURE)
    if missing:
        classes.add(MISSING)
    if altered:
        classes.add(DISAGREE)
    if committed:
        for f in outs:
            rel = f'{committed}/{f}'
            s, why = findings(rel)
            if s == 'unavailable':
                r['outputs'][f] = f'committed {why}'
                classes.add(MISSING)
            elif s == 'invalid':
                r['outputs'][f] = f'committed {why}'
                classes.add(DISAGREE)
            elif r['raw_exit'] != 0:
                r['outputs'][f] = 'not rebuilt'
            elif (out / f).is_file() and (out / f).read_bytes() == (R / rel).read_bytes():
                r['outputs'][f] = 'identical'
            else:
                r['outputs'][f] = 'differs'
                classes.add(DISAGREE)
    if not r['killed'] and r['raw_exit'] != 0 and not (missing or altered):
        if r['raw_exit'] == 2:
            classes.add(MISSING)
        elif r['raw_exit'] == 1 and not r['traceback']:
            classes.add(DISAGREE)
        else:
            classes.add(FAILURE)
    r['classes'] = sorted(classes)
    return r


def rebuild_record(b8, res, findings):
    """The 42 rows, each tied to its source file and to the child that produces that file."""
    rows = []
    s, why = findings(b8.LEDGER)
    if s == 'ok':
        rows += [(r['denominator'], b8.LEDGER, [r['denominator']], 'B27-03')
                 for r in csv.DictReader(io.StringIO((R / b8.LEDGER).read_text()))]
    else:
        rows.append(('(every ledger row)', b8.LEDGER, None, 'B27-03'))
    rows += [(d, src, key, task) for _, d, src, key, task in b8.EXTRA]
    cs, cwhy = findings('b27-08-record/record.csv')
    committed = {r['denominator']: r for r in csv.DictReader(io.StringIO((R / 'b27-08-record/record.csv').read_text()))} \
        if cs == 'ok' else {}
    out, classes = [], set()
    if cs != 'ok':
        classes.add(MISSING if cs == 'unavailable' else DISAGREE)
    for d, src, key, task in rows:
        producer = PRODUCER[task]
        pc = res[producer]['classes']
        s, why = findings(src)
        row = dict(denominator=d, source=f'{R}/{src}', producer=producer)
        if s != 'ok':
            row.update(status=f'source {why}', classes=[MISSING if s == 'unavailable' else DISAGREE])
        else:
            try:
                found, v = b8.resolve(src, key)
            except (KeyError, TypeError, ValueError) as e:
                found, v = False, type(e).__name__
            c = committed.get(d)
            if not found:
                row.update(status='key does not resolve', classes=[DISAGREE])
            elif cs == 'ok' and (c is None or [c['total'], c['SAT'], c['UNSAT']] !=
                                 [str(v['total']), str(v['SAT']), str(v['UNSAT'])]):
                row.update(status='differs from the committed record', classes=[DISAGREE])
            elif pc:
                row.update(status=f"not reproduced ({producer}: {', '.join(pc)})", classes=list(pc))
            else:
                row.update(status='identical', classes=[])
        classes |= set(row['classes'])
        out.append(row)
    whole = []
    if not classes:
        for rel in ('b27-08-record/record.json', 'b27-03-ledger/ledger.json'):
            s, why = findings(rel)
            if s != 'ok':
                classes.add(MISSING if s == 'unavailable' else DISAGREE)
        if not classes:
            tmp = Path(tempfile.mkdtemp(prefix='c27-02r-'))
            try:
                recrows, rec = b8.record()
                b8.write(recrows, rec, tmp)
                whole = [f for f in ('record.csv', 'record.json')
                         if (tmp / f).read_bytes() != (R / 'b27-08-record' / f).read_bytes()]
            finally:
                shutil.rmtree(tmp)
            if whole:
                classes.add(DISAGREE)
    return dict(classes=sorted(classes), rows=out, whole_record_differs=whole)


def check(limits):
    printed = {}
    try:
        c1 = importlib.import_module('experiments.claude_c27_01_reader')
        cache = {}

        def findings(rel):
            if rel not in cache:
                cache[rel] = c1.classify(rel)
            return cache[rel]

        bad = [p for p, h in MODULES.items()
               if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            print('pinned modules: ' + ', '.join(bad) + ': internal failure')
            return 1
        b8 = importlib.import_module('experiments.claude_b27_08_record')
        tmp = Path(tempfile.mkdtemp(prefix='c27-02c-')).resolve()
        res = {}
        try:
            for name in b8.CHECKS:
                r = res[name] = run_child(b8, name, tmp, limits.get(name.split()[0], 900.0), findings)
                printed[name] = r['classes']
                raw = r['killed'] and f"killed ({r['killed']})" or f"raw exit {r['raw_exit']}"
                print(f"{name}: {', '.join(r['classes']) or 'ok'} | {raw}{', traceback' if r['traceback'] else ''}")
                for f, s in r['outputs'].items():
                    if s != 'identical':
                        print(f'   output {f}: {s}')
                for what, lst in (('missing', r['missing']), ('altered', r['altered'])):
                    for x in lst:
                        print(f'   {what}: {x}')
                for line in r['lines']:
                    print('   ' + line)
        finally:
            shutil.rmtree(tmp)
        rec = rebuild_record(b8, res, findings)
        printed['B27-08 record'] = rec['classes']
        n = {}
        for row in rec['rows']:
            n[row['status']] = n.get(row['status'], 0) + 1
        print(f"B27-08 record: {', '.join(rec['classes']) or 'ok'} | "
              + '; '.join(f'{v} rows {k}' for k, v in sorted(n.items()))
              + (f"; whole record differs: {', '.join(rec['whole_record_differs'])}" if rec['whole_record_differs']
                 else ''))
        for row in rec['rows']:
            if row['status'] not in ('identical',) and not row['status'].startswith('not reproduced'):
                print(f"   {row['status']}: {row['denominator']} <- {row['source']}")
    except Exception as e:  # reported, never a traceback
        print(f'internal error in the reader: {type(e).__name__}: {e}')
        printed['reader'] = [FAILURE]
    for cls in (MISSING, DISAGREE, FAILURE):
        names = [k for k, v in printed.items() if cls in v]
        print(f"{cls}: {', '.join(names) if names else 'none'}")
    flat = {c for v in printed.values() for c in v}
    code = 1 if flat & {DISAGREE, FAILURE} else 2 if MISSING in flat else 0
    print(f'exit {code} ({RULE})')
    return code


def controls():
    a7 = importlib.import_module('experiments.claude_a27_07_isolated')
    deps = json.loads((R / 'b27-08-record/dependencies.json').read_text())
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    extra = ['experiments/claude_c27_01_reader.py', 'experiments/claude_c27_02_failures.py', f'{R}/{B27_07_DEPS}']
    assert all(x in tracked for x in extra[:2]), 'git add this module before running the controls'
    files = sorted(set(deps['files']) | set(extra))
    kinds, blobs = a7.objects(deps['revisions'])
    positions = f'{R}/i26-01-log-sections/positions.csv'
    hist = [r for r in deps['revisions'] if r.endswith('d17-01-ag1-repeats/runs.jsonl')][0]
    total = f'{R}/b27-04-mixed/summary.json'
    edits = {'positions': 'i26-01 positions.csv missing', 'blob': f'historical blob missing ({hist})',
             'total': 'b27-04-mixed/summary.json: mixed total 12 -> 13, SAT 7 -> 8',
             'child': 'B27-05 killed by a 0.05 s time limit'}
    variants = [('complete', ()), ('positions missing', ('positions',)), ('historical blob missing', ('blob',)),
                ('total altered', ('total',)), ('child fails', ('child',)),
                ('positions and blob missing', ('positions', 'blob')), ('total altered and child fails',
                                                                        ('total', 'child')),
                ('all four', ('positions', 'blob', 'total', 'child'))]
    tmp = Path(tempfile.mkdtemp(prefix='c27-02-')).resolve()
    res = {}
    try:
        for i, (label, what) in enumerate(variants):
            first = tmp / 'built here' / str(i)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            if 'positions' in what:
                (work / positions).unlink()
            if 'total' in what:
                d = json.loads((work / total).read_text())
                assert d['mixed']['total'] == 12 and d['mixed']['SAT'] == 7
                d['mixed']['total'], d['mixed']['SAT'] = 13, 8
                (work / total).write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')
            keep = sorted(k for k in kinds if not ('blob' in what and k == blobs[hist]))
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(keep) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {i} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
            env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                  capture_output=True).returncode
            r = dict(edits=[edits[w] for w in what], files=len(a7.hashes(work)), objects=len(keep),
                     head_resolves=head == 0)
            lim = ['--limit', 'B27-05=0.05'] if 'child' in what else []
            for name, cmd in (('C27-01 --check', ['experiments.claude_c27_01_reader', '--check']),
                              ('C27-02 --check', ['experiments.claude_c27_02_failures', '--check', *lim])):
                if name.startswith('C27-01') and 'child' in what:
                    continue  # C27-01 has no time limit option
                before = a7.hashes(work)
                p = subprocess.run([sys.executable, '-B', '-m', *cmd], cwd=work, env=env, capture_output=True,
                                   text=True)
                r[name] = dict(exit=p.returncode, traceback='Traceback' in p.stderr, stderr_empty=not p.stderr.strip(),
                               stdout=p.stdout.splitlines(), input_tree_preserved=a7.hashes(work) == before)
                print(label, name, p.returncode, file=sys.stderr, flush=True)
            res[label] = r
    finally:
        shutil.rmtree(tmp)
    return dict(task='C27-02', exit_rule=RULE, files=len(files),
                objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                results=res, modules=MODULES)


def summary_line(stdout, prefix):
    return next((x for x in stdout if x.startswith(prefix)), '')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_c27_02_failures')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    ap.add_argument('--limit', action='append', default=[], metavar='NAME=SECONDS',
                    help='time limit of one child check, e.g. B27-05=30')
    a = ap.parse_args(argv)
    limits = {}
    for x in a.limit:
        k, _, v = x.partition('=')
        limits[k] = float(v)
    if a.check:
        return check(limits)
    c = controls()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'controls.json').write_text(json.dumps(c, indent=1, sort_keys=True) + '\n')
    want = {'complete': 0, 'positions missing': 2, 'historical blob missing': 2, 'total altered': 1,
            'child fails': 1, 'positions and blob missing': 2, 'total altered and child fails': 1, 'all four': 1}
    ok = True
    for label, r in c['results'].items():
        n = r['C27-02 --check']
        o = r.get('C27-01 --check')
        print(f"## {label}: C27-02 exit {n['exit']}" + (f" | C27-01 exit {o['exit']}" if o else ''))
        for cls in (MISSING, DISAGREE, FAILURE):
            print('   ', summary_line(n['stdout'], cls + ':'))
        ok &= n['exit'] == want[label] and not n['traceback'] and n['stderr_empty'] and n['input_tree_preserved'] \
            and not r['head_resolves'] and (o is None or o['input_tree_preserved'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
