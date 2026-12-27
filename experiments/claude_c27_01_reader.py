"""C27-01: the reader check, reporting missing or unreadable committed files instead of crashing.
--check (read-only) runs the same checks as B27-08 --check (B27-07 combined, B27-04, B27-05, B27-06, the record
rebuild), but before every comparison it classifies each committed file it reads:
  ok           present and readable (JSON parses, CSV has a header)
  unavailable  missing                                   -> the check is unavailable
  invalid      present but empty or malformed            -> the check is invalid
A child that exits 2 is unavailable; a child that exits otherwise non-zero or prints a traceback has failed.
The record is rebuilt row by row: a row whose source file is not ok is reported with that file and status, and the
other rows are still compared with the committed record.csv. Every check prints one status line whatever happens to
the others; each missing or unreadable file is then listed with the checks, record rows and limits that depend on it.
Exit rule (as in B27-08): 2 if any check is unavailable; else 1 if any is invalid, failed or differs; else 0.
An internal error is caught, printed as one line after the status lines and gives exit 1.
The build (no --check) runs the controls in moved copies that hold only B27-08's declared files, this module and a
bare database of the 53 declared historical objects, with no HEAD: complete, summary omitted, summary empty and summary
malformed, each with both B27-08 --check and this --check.
Output: experiments/results/c27-01-reader/controls.json
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_c27_01_reader --check     (read-only reader check, about 45 s)
  python3 -B -m experiments.claude_c27_01_reader             (controls in isolated copies, about 8 min)
Written by Opus (Claude Opus 5.5) for todo.md task C27-01.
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

MODULES = {'experiments/claude_b27_08_record.py': '2c2e375faa1c0ce74be96a79e1afb4dc51fda2fe5e8f27509d4fd285bf1630d5',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb'}
R = Path('experiments/results')
OUT = R / 'c27-01-reader'
SUMMARY = 'b27-06-receipts/summary.json'


def pinned_modules():
    bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
    return bad


def classify(rel):
    """Status of a committed file under experiments/results: ok, unavailable (missing) or invalid (empty, malformed)."""
    p = R / rel
    if not p.is_file():
        return 'unavailable', 'missing'
    b = p.read_bytes()
    if not b.strip():
        return 'invalid', 'empty'
    try:
        t = b.decode()
        if rel.endswith('.json'):
            json.loads(t)
        elif rel.endswith('.csv') and not next(csv.reader(io.StringIO(t)), None):
            return 'invalid', 'no CSV header'
    except (UnicodeDecodeError, ValueError) as e:
        return 'invalid', f'malformed ({type(e).__name__})'
    return 'ok', ''


def worst(statuses):
    for s in ('unavailable', 'failed', 'invalid', 'differs'):
        if s in statuses:
            return s
    return 'ok'


def run_children(b8, tmp, files):
    res = {}
    for name, (args, committed, outs) in b8.CHECKS.items():
        out = tmp / name.replace(' ', '_')
        p = subprocess.run([sys.executable, '-B', *[x.replace('{out}', str(out)) for x in args]],
                           capture_output=True, text=True)
        r = dict(exit=p.returncode, traceback='Traceback' in p.stderr, files={}, lines=[])
        st = ['unavailable' if p.returncode == 2 else 'failed' if p.returncode or r['traceback'] else 'ok']
        if committed:
            for f in outs:
                rel = f'{committed}/{f}'
                s, why = files.setdefault(rel, classify(rel))
                if s == 'ok':
                    s = 'identical' if (out / f).is_file() and (out / f).read_bytes() == (R / rel).read_bytes() \
                        else 'differs'
                r['files'][f] = s if s in ('identical', 'differs') else f'{s} ({why})'
                st.append('ok' if s == 'identical' else s)
        else:
            r['lines'] = p.stdout.strip().splitlines()
        r['status'] = worst(st)
        res[name] = r
    return res


def rebuild_record(b8, files):
    """Rebuild the 42 rows; each row's source is classified first and only an ok source is resolved."""
    rows, st = [], []
    s, why = files.setdefault(b8.LEDGER, classify(b8.LEDGER))
    if s == 'ok':
        for r in csv.DictReader(io.StringIO((R / b8.LEDGER).read_text())):
            rows.append((r['denominator'], b8.LEDGER, [r['denominator']]))
    else:
        rows.append(('(every ledger row)', b8.LEDGER, None))
    rows += [(d, src, key) for _, d, src, key, _ in b8.EXTRA]
    committed = {}
    cs, cwhy = files.setdefault('b27-08-record/record.csv', classify('b27-08-record/record.csv'))
    if cs == 'ok':
        committed = {r['denominator']: r for r in csv.DictReader(io.StringIO((R / 'b27-08-record/record.csv')
                                                                             .read_text()))}
    out = []
    for d, src, key in rows:
        s, why = files.setdefault(src, classify(src))
        if s != 'ok':
            out.append(dict(denominator=d, source=src, status=s, detail=why))
            continue
        try:
            found, v = b8.resolve(src, key)
        except (KeyError, TypeError, ValueError) as e:
            found, v = False, None
            files[src] = ('invalid', f'unexpected structure ({type(e).__name__})')
        if not found:
            out.append(dict(denominator=d, source=src, status='invalid', detail='key does not resolve'))
            continue
        c = committed.get(d)
        if cs != 'ok':
            out.append(dict(denominator=d, source=src, status=cs, detail=f'record.csv {cwhy}'))
        elif c is None or [c['total'], c['SAT'], c['UNSAT']] != [str(v['total']), str(v['SAT']), str(v['UNSAT'])]:
            out.append(dict(denominator=d, source=src, status='differs', detail='committed row differs'))
        else:
            out.append(dict(denominator=d, source=src, status='identical', detail=''))
    st = ['ok' if r['status'] == 'identical' else r['status'] for r in out]
    if cs == 'ok' and len(committed) != len(out):
        st.append('differs')
    whole = []
    if worst(st) == 'ok':  # byte comparison of the complete record only when every source is readable
        js, jwhy = files.setdefault('b27-08-record/record.json', classify('b27-08-record/record.json'))
        lj, ljwhy = files.setdefault('b27-03-ledger/ledger.json', classify('b27-03-ledger/ledger.json'))
        if js != 'ok' or lj != 'ok':
            st.append(js if js != 'ok' else lj)
        else:
            tmp = Path(tempfile.mkdtemp(prefix='c27-01r-'))
            try:
                recrows, rec = b8.record()
                b8.write(recrows, rec, tmp)
                whole = [f for f in ('record.csv', 'record.json')
                         if (tmp / f).read_bytes() != (R / 'b27-08-record' / f).read_bytes()]
            finally:
                shutil.rmtree(tmp)
            st += ['differs'] * bool(whole)
    return dict(status=worst(st), rows=out, whole_record_differs=whole)


def check():
    lines, statuses, files = [], {}, {}
    try:
        bad = pinned_modules()
        if bad:
            print('pinned modules: unavailable or changed: ' + ', '.join(bad))
            return 2 if any(not Path(p).is_file() for p in bad) else 1
        from experiments import claude_b27_08_record as b8
        bad = [p for p, h in b8.MODULES.items()
               if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            print('B27-08 pinned modules: unavailable or changed: ' + ', '.join(bad))
            return 2 if any(not Path(p).is_file() for p in bad) else 1
        tmp = Path(tempfile.mkdtemp(prefix='c27-01c-')).resolve()
        try:
            res = run_children(b8, tmp, files)
        finally:
            shutil.rmtree(tmp)
        for k, v in res.items():
            statuses[k] = v['status']
            detail = '; '.join(f'{f} {s}' for f, s in v['files'].items())
            tb = ', traceback' if v['traceback'] else ''
            print(f"{k}: {v['status']} (exit {v['exit']}{tb}{'; ' + detail if detail else ''})")
            for line in v['lines']:
                print('   ' + line)
        rec = rebuild_record(b8, files)
        statuses['B27-08 record'] = rec['status']
        n = {}
        for r in rec['rows']:
            n[r['status']] = n.get(r['status'], 0) + 1
        print(f"B27-08 record: {rec['status']} ({', '.join(f'{v} rows {k}' for k, v in sorted(n.items()))}"
              f"{'; whole record differs: ' + ', '.join(rec['whole_record_differs']) if rec['whole_record_differs'] else ''})")
        for r in rec['rows']:
            if r['status'] != 'identical':
                print(f"   {r['status']}: {r['denominator']} <- {R}/{r['source']} {r['detail']}".rstrip())
        for rel, (s, why) in sorted(files.items()):
            if s == 'ok':
                continue
            checks = [k for k, v in res.items() if any(f'{b8.CHECKS[k][1]}/{f}' == rel for f in v['files'])]
            rows = [r['denominator'] for r in rec['rows'] if r['source'] == rel]
            limits = [lim for lim, _, den in b8.LIMITS if den in rows]
            if rows:
                checks.append('B27-08 record')
            print(f"{s}: {R}/{rel} ({why}) -> checks: {', '.join(checks) or 'none'}; record rows: {len(rows)}; "
                  f"limits: {len(limits)}")
            for lim in limits:
                print(f'   limit: {lim}')
    except Exception as e:  # report, never a traceback
        print(f'internal error: {type(e).__name__}: {e}')
        return 1
    if 'unavailable' in statuses.values():
        return 2
    return 0 if all(v == 'ok' for v in statuses.values()) else 1


def controls():
    from experiments import claude_a27_07_isolated as a7
    deps = json.loads((R / 'b27-08-record/dependencies.json').read_text())
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    me = 'experiments/claude_c27_01_reader.py'
    assert me in tracked, 'git add this module before running the controls'
    files = sorted(set(deps['files']) | {me})
    kinds, _ = a7.objects(deps['revisions'])
    target = f'{R}/{SUMMARY}'
    full = Path(target).read_bytes()
    variants = [('complete', None), ('summary omitted', b''), ('summary empty', b''),
                ('summary malformed (first half only)', full[:len(full) // 2])]
    tmp = Path(tempfile.mkdtemp(prefix='c27-01-')).resolve()
    res = {}
    try:
        for i, (label, data) in enumerate(variants):
            first = tmp / 'built here' / str(i)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            if label == 'summary omitted':
                (work / target).unlink()
            elif data is not None:
                (work / target).write_bytes(data)
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(sorted(kinds)) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {i} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
            env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                  capture_output=True).returncode
            r = dict(files=len(a7.hashes(work)), objects=len(kinds), head_resolves=head == 0)
            for name, mod in (('B27-08 --check', 'experiments.claude_b27_08_record'),
                              ('C27-01 --check', 'experiments.claude_c27_01_reader')):
                before = a7.hashes(work)
                p = subprocess.run([sys.executable, '-B', '-m', mod, '--check'], cwd=work, env=env,
                                   capture_output=True, text=True)
                r[name] = dict(exit=p.returncode, traceback='Traceback' in p.stderr,
                               file_not_found='FileNotFoundError' in p.stderr,
                               lines=[x for x in p.stdout.splitlines() if not x.startswith('   ')],
                               detail=[x.strip() for x in p.stdout.splitlines() if x.startswith('   ')
                                       and not x.startswith('   L26') and not x.startswith('   A27')
                                       and not x.startswith('   B27') and not x.startswith('   combined')],
                               stderr_empty=not p.stderr.strip(), input_tree_preserved=a7.hashes(work) == before)
                print(label, name, p.returncode, file=sys.stderr, flush=True)
            res[label] = r
    finally:
        shutil.rmtree(tmp)
    return dict(task='C27-01', omitted_file=target, files=len(files), objects={k: sum(v == k for v in kinds.values())
                                                                               for k in ('commit', 'tree', 'blob')},
                results=res, modules=MODULES)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_c27_01_reader')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    assert not pinned_modules(), pinned_modules()
    c = controls()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'controls.json').write_text(json.dumps(c, indent=1, sort_keys=True) + '\n')
    res = c['results']
    want = {'complete': (0, 0), 'summary omitted': (1, 2), 'summary empty': (None, 1),
            'summary malformed (first half only)': (None, 1)}
    ok = True
    for label, r in res.items():
        b, n = r['B27-08 --check'], r['C27-01 --check']
        print(f"## {label}: B27-08 exit {b['exit']}{' traceback' if b['traceback'] else ''}, {len(b['lines'])} lines"
              f" | C27-01 exit {n['exit']}{' traceback' if n['traceback'] else ''}")
        for line in n['lines'] + n['detail']:
            print('   ', line)
        wb, wn = want[label]
        ok &= (wb is None or b['exit'] == wb) and n['exit'] == wn and not n['traceback'] and n['stderr_empty'] \
            and b['input_tree_preserved'] and n['input_tree_preserved'] and not r['head_resolves']
    b = res['summary omitted']['B27-08 --check']
    ok &= b['traceback'] and b['file_not_found'] and not b['lines']
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
