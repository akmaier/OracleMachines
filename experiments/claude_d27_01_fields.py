"""D27-01: the compact reader with field-level statuses.
C27-08 resolves each of its 38 keyed numbers but reads the fields of a resolved value (total, SAT, UNSAT, positions)
outside its error handling, so a present file that lacks one nested field (the noon case: only
levels[2].kept.total removed from b27-06-receipts/summary.json) raises KeyError before the final status is printed.
This module leaves C27-08 unchanged and imports its NUMBERS, TEMPLATE and children. It resolves every number down to
its last field and gives each number one status:
  ok
  missing file      the source file is absent                                    -> missing input
  invalid file      the source is present but empty or not parseable             -> structural error
  missing key       a key, row or field on the path is absent (exact path given) -> structural error
  wrong type        a container or value has the wrong type (exact path given)   -> structural error
A structural error is never reported as a missing file, and no number is ever shown as zero when it is not ok.
--check (read-only) runs exactly the checks of C27-08 --check (C27-07 --check, then C27-04, C27-05 and C27-06 with
outputs redirected and compared), rebuilds the report from the same template with this resolver, compares report.md
with the committed C27-08 report and report.json with the committed one here, prints one line per number that is not
ok, and always prints a final status. Any unexpected exception in this reader becomes an internal failure line.
Exit 1 if any check reports a disagreement, a structural error or a failure; otherwise 2 if any reports missing input;
otherwise 0.
The build traces --check (L26-04, unchanged) for its manifest and runs it in four moved copies without HEAD or index
(A27-07 helpers, unchanged): complete, the B27-06 summary omitted, its levels[2].kept SAT and UNSAT swapped, and only
levels[2].kept.total removed.
Outputs: experiments/results/d27-01-fields/{report.json, manifest.json, controls.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_d27_01_fields --check     (read-only, about 80 s)
  python3 -B -m experiments.claude_d27_01_fields             (report, trace, four isolated copies, about 8 min)
Written by Opus (Claude Opus 5.5) for todo.md task D27-01.
"""
import argparse
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_c27_08_report.py': 'b84fc8fc6a99cb608bc458d4a573bcac13f6409d7eb14d1b66fb5a53423228d3',
           'experiments/claude_c27_07_isolated.py': 'c5323f3abf720f414c8e09270e5c922e0c9fb3467dad1cab2c0027384a64968a',
           'experiments/claude_c27_04_selected.py': 'aa74af10e152e3685e2749a76877010f41e41ae2233c210eb6b3ec6d6a613bd9',
           'experiments/claude_c27_05_lists.py': '078985a1b8f30ea1c4c8d329d1233786f704f332edeff280f1c47ca8c1aee9d4',
           'experiments/claude_c27_06_scope.py': '93572673e3dbe066a38fb1a713f36fa53e6e003dfd180fe10d56f114de9b2141',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
R = Path('experiments/results')
OUT = R / 'd27-01-fields'
C8_REPORT = R / 'c27-08-report' / 'report.md'
B6 = 'b27-06-receipts/summary.json'
CLASS = {'missing file': 'missing input', 'invalid file': 'structural error', 'missing key': 'structural error',
         'wrong type': 'structural error'}


def path_str(key, field=None):
    s = ''.join(f'[{k}]' if isinstance(k, int) else ('.' if i else '') + str(k) for i, k in enumerate(key))
    return s + (f'.{field}' if field is not None else '')


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def resolve(src, key, kind):
    """(status, value or detail). value as in C27-08: an int, or {total, SAT, UNSAT}."""
    p = R / src
    if not p.is_file():
        return 'missing file', f'{R}/{src} absent'
    try:
        text = p.read_text()
    except (OSError, UnicodeDecodeError) as e:
        return 'invalid file', f'{R}/{src} unreadable ({type(e).__name__})'
    if not text.strip():
        return 'invalid file', f'{R}/{src} empty'
    if src.endswith('.csv'):
        try:
            rows = list(csv.DictReader(io.StringIO(text)))
        except csv.Error as e:
            return 'invalid file', f'{R}/{src} not CSV ({e})'
        if not rows or any(c not in rows[0] for c in ('denominator', 'total', 'SAT', 'UNSAT')):
            return 'missing key', f'{R}/{src} lacks a denominator, total, SAT or UNSAT column'
        hit = [r for r in rows if r['denominator'] == key[0]]
        if not hit:
            return 'missing key', f'{R}/{src} row denominator={key[0]!r} absent'
        row = hit[0]
        if not re.fullmatch(r'\d+', row['total'] or ''):
            return 'wrong type', f'{R}/{src} row {key[0]!r} field total = {row["total"]!r}, not a count'
        if (row['SAT'] == '') != (row['UNSAT'] == ''):
            return 'missing key', f'{R}/{src} row {key[0]!r}: half split SAT={row["SAT"]!r} UNSAT={row["UNSAT"]!r}'
        return 'ok', dict(total=int(row['total']), SAT=row['SAT'], UNSAT=row['UNSAT'])
    try:
        v = json.loads(text)
    except ValueError as e:
        return 'invalid file', f'{R}/{src} not JSON ({type(e).__name__})'
    for i, k in enumerate(key):
        here = path_str(key[:i]) or 'top level'
        if isinstance(k, int):
            if not isinstance(v, list):
                return 'wrong type', f'{R}/{src} {here} is {type(v).__name__}, expected a list'
            if not 0 <= k < len(v):
                return 'missing key', f'{R}/{src} {path_str(key[:i + 1])} absent (list has {len(v)} entries)'
        else:
            if not isinstance(v, dict):
                return 'wrong type', f'{R}/{src} {here} is {type(v).__name__}, expected an object'
            if k not in v:
                return 'missing key', f'{R}/{src} {path_str(key[:i + 1])} absent'
        v = v[k]
    where = path_str(key)
    if kind in ('split', 'positions'):
        if not isinstance(v, dict):
            return 'wrong type', f'{R}/{src} {where} is {type(v).__name__}, expected an object'
        tf = 'total' if kind == 'split' else 'positions'
        need = [tf] if kind == 'split' else [tf, 'SAT', 'UNSAT']
        for f in need:
            if f not in v:
                return 'missing key', f'{R}/{src} {path_str(key, f)} absent'
        for f in ('total' if kind == 'split' else 'positions', 'SAT', 'UNSAT'):
            if f in v and not is_int(v[f]):
                return 'wrong type', f'{R}/{src} {path_str(key, f)} = {v[f]!r}, not a count'
        if kind == 'split' and ('SAT' in v) != ('UNSAT' in v):
            return 'missing key', f'{R}/{src} {path_str(key, "UNSAT" if "SAT" in v else "SAT")} absent (half split)'
        return 'ok', dict(total=v[tf], SAT=v.get('SAT', ''), UNSAT=v.get('UNSAT', ''))
    if kind == 'len':
        if not isinstance(v, (list, dict)):
            return 'wrong type', f'{R}/{src} {where} is {type(v).__name__}, expected a list or object'
        return 'ok', len(v)
    if not is_int(v):
        return 'wrong type', f'{R}/{src} {where} = {v!r}, not a count'
    return 'ok', v


def build_report():
    from experiments import claude_c27_08_report as c8
    nums, problems = {}, []
    for k, (src, key, kind) in c8.NUMBERS.items():
        st, v = resolve(src, key, kind)
        nums[k] = dict(source=f'{R}/{src}', key=path_str(key), status=st,
                       value=v if st == 'ok' else None, detail='' if st == 'ok' else v)

    def fill(m):
        k, _, f = m.group(1).partition('.')
        n = nums[k]
        if n['status'] != 'ok':
            return 'unavailable'
        v = n['value']
        return str(v[f or 'total'] if isinstance(v, dict) else v)

    md = re.sub(r'\{([a-z_0-9]+(?:\.[A-Z]+)?)\}', fill, c8.TEMPLATE)
    values = set()
    for n in nums.values():
        if n['status'] == 'ok':
            v = n['value']
            values |= {str(x) for x in (v.values() if isinstance(v, dict) else [v]) if x != ''}
    body = md.split('\n', 3)[3]
    stray = sorted({c for c in re.findall(r'(?<![\w.-])(\d+)(?![\w.]|-\d)', body) if c not in values})
    if stray:
        problems.append(f'counts in the Markdown without a keyed source: {stray}')
    not_ok = {k: dict(status=n['status'], detail=n['detail']) for k, n in sorted(nums.items()) if n['status'] != 'ok'}
    rep = dict(task='D27-01', reproduce='python3 -B -m experiments.claude_d27_01_fields --check',
               template='experiments/claude_c27_08_report.py TEMPLATE', numbers=nums, not_ok=not_ok,
               problems=problems)
    return md, rep


def report_status(rep, md_differs, json_differs):
    classes = {CLASS[v['status']] for v in rep['not_ok'].values()}
    if rep['problems']:
        return 'disagreement'
    if 'structural error' in classes:
        return 'structural error'
    if classes:
        return 'missing input'
    return 'disagreement' if md_differs or json_differs else 'ok'


def run_checks():
    from experiments import claude_c27_08_report as c8
    st = {}
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_07_isolated', '--check'],
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        print(line)
    st['C27-07 combined reader'] = ('failure' if 'Traceback' in p.stderr else
                                    {0: 'ok', 1: 'disagreement', 2: 'missing input'}.get(p.returncode, 'failure'))
    tmp = Path(tempfile.mkdtemp(prefix='d27-01c-')).resolve()
    try:
        for name, (mod, committed, outs) in c8.CHILDREN.items():
            out = tmp / committed
            q = subprocess.run([sys.executable, '-B', '-c', c8.REDIRECT, mod, str(out)], capture_output=True,
                               text=True)
            if q.returncode == 0:
                missing = [f for f in outs if not (R / committed / f).is_file()]
                diff = [f for f in outs if f in missing or (out / f).read_bytes() != (R / committed / f).read_bytes()]
                s = 'missing input' if missing else 'disagreement' if diff else 'ok'
                detail = f"outputs {'identical' if not diff else 'differ: ' + ', '.join(diff)}"
            else:
                tail = (q.stderr.strip().splitlines() or [''])[-1]
                s = 'missing input' if 'FileNotFoundError' in q.stderr or q.returncode == 2 else 'failure'
                detail = f'not rebuilt ({tail[:120]})'
            st[name] = s
            print(f'{name}: {s} | exit {q.returncode} | {detail}')
    finally:
        shutil.rmtree(tmp)
    md, rep = build_report()
    md_differs = not C8_REPORT.is_file() or md != C8_REPORT.read_text()
    js = json.dumps(rep, indent=1, sort_keys=True) + '\n'
    json_differs = not (OUT / 'report.json').is_file() or js != (OUT / 'report.json').read_text()
    s = report_status(rep, md_differs, json_differs)
    st['compact report'] = s
    n = len(rep['numbers'])
    print(f"compact report: {s} | {n - len(rep['not_ok'])} of {n} numbers resolved"
          + (f"; {'; '.join(rep['problems'])}" if rep['problems'] else '')
          + f" | report.md {'differs from' if md_differs else 'identical to'} C27-08's"
          + f" | report.json {'differs' if json_differs else 'identical'}")
    for k, v in rep['not_ok'].items():
        print(f"   {k}: {v['status']} ({CLASS[v['status']]}) | {v['detail']}")
    return st


def check():
    st = {}
    try:
        bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            st['pinned modules'] = 'missing input' if all(not Path(p).is_file() for p in bad) else 'disagreement'
            print(f"pinned modules: {st['pinned modules']} | {', '.join(bad)}")
        else:
            st.update(run_checks())
    except Exception as e:  # report, never raise: the final status must always be printed
        st['D27-01 reader'] = 'failure'
        print(f'D27-01 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for cls in ('missing input', 'structural error', 'disagreement', 'failure'):
        print(f"{cls}: {', '.join(k for k, v in st.items() if v == cls) or 'none'}")
    code = 1 if vals & {'disagreement', 'structural error', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'D27-01 final status: exit {code} (1 if any disagreement, structural error or failure; otherwise 2 if any '
          f'missing input; otherwise 0)')
    return code


CASES = ('complete', 'summary omitted', 'split swapped', 'levels[2].kept.total removed')


def edit(work, case):
    t = work / R / B6
    if case == 'summary omitted':
        t.unlink()
        return
    d = json.loads(t.read_text())
    kept = d['levels'][2]['kept']
    assert kept == dict(total=213, SAT=123, UNSAT=90)
    if case == 'split swapped':
        kept.update(SAT=90, UNSAT=123)
    else:
        del kept['total']
    t.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_d27_01_fields.py' in tracked, 'git add this module and its report before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='d27-01-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_d27_01_fields', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='D27-01', command='python3 -B -m experiments.claude_d27_01_fields --check',
                        exit=t['exit'], processes=t['processes'], count=len(files),
                        bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')], modules=MODULES)
        assert f'{R}/{B6}' in files
        res = {}
        for n, case in enumerate(CASES):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            if case != 'complete':
                edit(work, case)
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
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_d27_01_fields', '--check'],
                               cwd=work, env=env, capture_output=True, text=True)
            res[case] = dict(files=len(before), objects=len(kinds), head_resolves=head,
                             index_exists=(db / 'index').exists(), exit=p.returncode,
                             traceback='Traceback' in p.stderr, stderr_empty=not p.stderr.strip(),
                             lines=[x for x in p.stdout.splitlines() if not x.startswith('   ') or ' | ' in x],
                             input_tree_preserved=a7.hashes(work) == before)
            print(case, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


EXPECT = {'complete': 0, 'summary omitted': 2, 'split swapped': 1, 'levels[2].kept.total removed': 1}


def verdicts(res):
    """What each copy must show beyond its exit."""
    def has(case, s):
        return any(s in x for x in res[case]['lines'])
    out = {
        'complete: report.md identical to C27-08, 38 of 38': has('complete', "38 of 38 numbers resolved | report.md "
                                                                             "identical to C27-08's"),
        'omitted: same_call and r4 missing file': has('summary omitted', 'same_call: missing file (missing input)')
        and has('summary omitted', 'r4: missing file (missing input)'),
        'omitted: compact report missing input, 36 of 38': has('summary omitted',
                                                               'compact report: missing input | 36 of 38'),
        'swapped: compact report disagreement, 38 of 38': has('split swapped',
                                                              'compact report: disagreement | 38 of 38'),
        'removed: same_call missing key at levels[2].kept.total': has(
            'levels[2].kept.total removed', f'same_call: missing key (structural error) | {R}/{B6} '
                                            'levels[2].kept.total absent'),
        'removed: compact report structural error, 37 of 38': has('levels[2].kept.total removed',
                                                                  'compact report: structural error | 37 of 38'),
        'removed: never reported as missing input': not has('levels[2].kept.total removed', 'missing file')
        and has('levels[2].kept.total removed', 'missing input: none'),
    }
    for case in CASES:
        out[f'{case}: C27-04, C27-05, C27-06 ok'] = all(has(case, f'{c}: ok') for c in (
            'C27-04 selected group', 'C27-05 record lists', 'C27-06 exit and receipt scope'))
        out[f'{case}: final status printed, no traceback, stderr empty, tree preserved'] = (
            has(case, 'D27-01 final status: exit') and not res[case]['traceback'] and res[case]['stderr_empty']
            and res[case]['input_tree_preserved'] and not res[case]['head_resolves'])
        out[f'{case}: exit {EXPECT[case]}'] = res[case]['exit'] == EXPECT[case]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_d27_01_fields')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    ap.add_argument('--report-only', action='store_true', help='write report.json only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    md, rep = build_report()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'report.json').write_text(json.dumps(rep, indent=1, sort_keys=True) + '\n')
    same = C8_REPORT.is_file() and md == C8_REPORT.read_text()
    print('report.md identical to C27-08:', same, '| not ok:', rep['not_ok'], '| problems:', rep['problems'])
    if a.report_only or not same or rep['not_ok'] or rep['problems']:
        return 0 if same and not rep['not_ok'] and not rep['problems'] else 1
    manifest, res = isolation()
    v = verdicts(res)
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='D27-01', results=res, verdicts=v), indent=1,
                                                  sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    for k, r in res.items():
        print('##', k, '| exit', r['exit'], '| preserved', r['input_tree_preserved'], '| stderr empty',
              r['stderr_empty'])
        for line in r['lines']:
            print('   ', line)
    for k, ok in v.items():
        print('OK ' if ok else 'BAD', k)
    return 0 if manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index'] and all(v.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
