"""C27-08: the compact reader report.
report.md and report.json are generated from keyed sources only: every number in the report is a named entry
(source file under experiments/results, key path, field) resolved on each run; the Markdown is rendered from those
values, and every count in the rendered Markdown must be one of them. A source that is missing or unreadable makes
its numbers 'unavailable' (never zero) and they are listed as such.
--check (read-only) runs C27-07 --check (C27-02 and C27-03), C27-04, C27-05 and C27-06 with outputs redirected and
compared byte for byte with the committed ones, and rebuilds the report and compares it. Exit 1 if any check reports a
disagreement or failure; otherwise 2 if any reports missing input or an unavailable number; otherwise 0.
The build also traces --check (L26-04, unchanged) for its manifest and runs it in two moved copies without HEAD or
index (A27-07 helpers, unchanged): complete, and with b27-06-receipts/summary.json omitted, to show the effect of
one missing summary.
The report draws no speed or general coverage conclusion.
Outputs: experiments/results/c27-08-report/{report.md, report.json, manifest.json, missing_summary.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_c27_08_report --check     (read-only, about 80 s)
  python3 -B -m experiments.claude_c27_08_report             (report, trace, two isolated copies, about 6 min)
Written by Opus (Claude Opus 5.5) for todo.md task C27-08.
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

MODULES = {'experiments/claude_c27_07_isolated.py': 'c5323f3abf720f414c8e09270e5c922e0c9fb3467dad1cab2c0027384a64968a',
           'experiments/claude_c27_04_selected.py': 'aa74af10e152e3685e2749a76877010f41e41ae2233c210eb6b3ec6d6a613bd9',
           'experiments/claude_c27_05_lists.py': '078985a1b8f30ea1c4c8d329d1233786f704f332edeff280f1c47ca8c1aee9d4',
           'experiments/claude_c27_06_scope.py': '93572673e3dbe066a38fb1a713f36fa53e6e003dfd180fe10d56f114de9b2141',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
R = Path('experiments/results')
OUT = R / 'c27-08-report'
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
CHILDREN = {'C27-04 selected group': ('experiments.claude_c27_04_selected', 'c27-04-selected',
                                      ('originals.csv', 'summary.json')),
            'C27-05 record lists': ('experiments.claude_c27_05_lists', 'c27-05-lists',
                                    ('originals.csv', 'summary.json', 'controls.json')),
            'C27-06 exit and receipt scope': ('experiments.claude_c27_06_scope', 'c27-06-scope',
                                              ('positions.csv', 'exits.csv', 'summary.json', 'controls.json'))}
L, S4, S5, S6, C6, B6, T3 = ('b27-03-ledger/ledger.csv', 'c27-04-selected/summary.json', 'c27-05-lists/summary.json',
                             'c27-06-scope/summary.json', 'c27-06-scope/controls.json',
                             'b27-06-receipts/summary.json', 'c27-03-trace/summary.json')
# id: (source, key path, kind)  kind: 'split' -> total/SAT/UNSAT, 'int' -> the value, 'len' -> its length
NUMBERS = {
    'positions': (L, ['positions in the eight timing logs'], 'split'),
    'checked_positions': (L, ['positions on checked originals'], 'split'),
    'fit_positions': (L, ['in-budget (fit) positions on checked originals'], 'split'),
    'checked': (L, ['checked originals'], 'split'),
    'timed': (L, ['checked originals with a qualifying in-budget call'], 'split'),
    'untimed': (L, ['checked originals without a qualifying time'], 'split'),
    'exits': (L, ['exit records in the eight logs'], 'split'),
    'clean': (L, ['clean exits in the eight logs'], 'split'),
    'killed_certified': (L, ['exits killed by signal 24 after a final certified event'], 'split'),
    'one_anywhere': (S4, ['one_observation_anywhere'], 'split'),
    'repeats_anywhere': (S4, ['repeats_anywhere'], 'split'),
    'one_selected': (S4, ['one_observation_in_selected_group'], 'split'),
    'elsewhere': (S4, ['of_which_more_positions_elsewhere'], 'split'),
    'repeats_selected': (S4, ['repeats_in_selected_group'], 'split'),
    'selected_no_arm': (S4, ['missing_arm', 'selected_positions_without_arm'], 'split'),
    'arm_sensitive': (S4, ['key_sensitivity', 'arm dropped', 'changed_from_selected_group'], 'len'),
    'arm_dropped_failure': (S4, ['key_sensitivity', 'arm dropped', 'repeated_with_a_failure'], 'split'),
    'verified_selected': (S6, ['partition', 'verified, selected files'], 'positions'),
    'verified_different': (S6, ['partition', 'verified, different files'], 'positions'),
    'unreceipted': (S6, ['partition', 'no verified record'], 'positions'),
    'unreceipted_originals': (S6, ['partition', 'no verified record', 'originals'], 'int'),
    'same_call': (B6, ['levels', 2, 'kept'], 'split'),
    'by_content': (S5, ['receipt_by_identical_content'], 'split'),
    'first_elsewhere': (S5, ['first_qualifying_not_selected'], 'split'),
    'multi_qualifying': (S5, ['multiple_qualifying_records', 'timed'], 'split'),
    'multi_strongest': (S5, ['multiple_strongest_records', 'timed'], 'split'),
    'strongest_selected': (S5, ['selected_in_strongest_list'], 'split'),
    'strongest_elsewhere': (S5, ['selected_not_in_strongest_list'], 'len'),
    'exits_in_282': (S6, ['exits_in_282'], 'int'),
    'over_clean': (S6, ['clean_over_budget_exits'], 'len'),
    'exits_on_selected': (S6, ['exits_on_selected_calls'], 'int'),
    'joint': (S6, ['joint_receipt_and_clean_exit_by_call'], 'int'),
    'joint_by_original': (C6, ['join_by_original_instead_of_position', 'count'], 'int'),
    'r4': (B6, ['levels', 3, 'kept'], 'split'),
    'rows_recounted': (T3, ['recounted'], 'int'),
    'rows_equal': (T3, ['equal_source'], 'int'),
    'value_groups': (T3, ['value_identical_rows'], 'len'),
    'not_recounted': (T3, ['not_recounted'], 'len'),
}
TEMPLATE = """# Reader report: what the timing archive supports

Generated by `python3 -B -m experiments.claude_c27_08_report` from keyed sources; every number below is listed with its
source file and key in `report.json`. Unavailable numbers are marked, never shown as zero.

## Supported totals

| Population | Total | SAT | UNSAT |
|---|---:|---:|---:|
| positions in the eight timing logs | {positions} | | |
| positions on checked originals | {checked_positions} | | |
| in-budget positions on checked originals | {fit_positions} | | |
| checked originals | {checked} | {checked.SAT} | {checked.UNSAT} |
| with a qualifying in-budget call | {timed} | {timed.SAT} | {timed.UNSAT} |
| without a qualifying time | {untimed} | {untimed.SAT} | {untimed.UNSAT} |
| receipt from the selected call itself | {same_call} | {same_call.SAT} | {same_call.UNSAT} |
| a clean exit on the selected call too | {r4} | {r4.SAT} | {r4.UNSAT} |

## Selected group versus repetition anywhere

The selected group is every position of an original with the selected call's log, section and recorded arm; a
missing arm is its own value.

| Observations | Total | SAT | UNSAT |
|---|---:|---:|---:|
| one observation anywhere | {one_anywhere} | {one_anywhere.SAT} | {one_anywhere.UNSAT} |
| repeats anywhere | {repeats_anywhere} | {repeats_anywhere.SAT} | {repeats_anywhere.UNSAT} |
| one observation in the selected group | {one_selected} | {one_selected.SAT} | {one_selected.UNSAT} |
| ... with positions elsewhere | {elsewhere} | {elsewhere.SAT} | {elsewhere.UNSAT} |
| repeats in the selected group | {repeats_selected} | {repeats_selected.SAT} | {repeats_selected.UNSAT} |
| selected positions without a recorded arm | {selected_no_arm} | {selected_no_arm.SAT} | {selected_no_arm.UNSAT} |

Dropping the arm from the group key changes {arm_sensitive} originals and raises the repeated groups with a failure to
{arm_dropped_failure}; the selected group is therefore keyed on all three fields.

## Receipts, input identity and exits

| In-budget positions on checked originals | Positions |
|---|---:|
| verified record for the selected files | {verified_selected} |
| verified record for different files | {verified_different} |
| no verified record (on {unreceipted_originals} originals) | {unreceipted} |

| Distinction | Originals |
|---|---:|
| receipt for the selected call by identical content only | {by_content} |
| first qualifying record is not the selected call | {first_elsewhere} |
| several qualifying records | {multi_qualifying} |
| several strongest records | {multi_strongest} |
| strongest record on the selected call | {strongest_selected} |
| strongest record elsewhere | {strongest_elsewhere} |

Of {exits} exit records ({clean} clean, {killed_certified} killed after a certified final event), {exits_in_282} lie on
an in-budget position and {exits_on_selected} on a selected call. Calls with both a verified receipt and a clean exit:
{joint}. A join by original instead of by call would claim {joint_by_original}.

## Unresolved evidence

- No selected call has an exit record; clean termination of the timed calls is unknown.
- Receipt coverage outside the in-budget positions is unknown, including the {over_clean} clean over-budget exits.
- {unreceipted} in-budget calls have no verified record; the clean in-budget exits are all among them.
- {one_anywhere} timed originals rest on one observation; the archive cannot estimate repeatability.
- {selected_no_arm} selected positions carry no arm label.
- {not_recounted} reader rows are traced to their source key only, and {value_groups} groups of rows share identical
  values, so a swap of their labels cannot be detected from the numbers.

## Reader checks

{rows_equal} reader rows equal their sources; {rows_recounted} were recounted from the primary tables.

## Not concluded

This report draws no speed comparison and no coverage or success rate for inputs outside this archive. The counts
describe one historical archive under its recorded conditions.
"""


def resolve(src, key, kind):
    """(status, value): ok / unavailable / invalid; value an int or {total, SAT, UNSAT}."""
    p = R / src
    if not p.is_file():
        return 'unavailable', f'{R}/{src} missing'
    try:
        if src.endswith('.csv'):
            row = next((r for r in csv.DictReader(io.StringIO(p.read_text())) if r['denominator'] == key[0]), None)
            if row is None:
                return 'invalid', f'no row {key[0]}'
            return 'ok', dict(total=int(row['total']), SAT=row['SAT'], UNSAT=row['UNSAT'])
        v = json.loads(p.read_text())
        for k in key:
            v = v[k]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        return 'invalid', f'{R}/{src} {type(e).__name__}'
    if kind == 'split':
        return 'ok', dict(total=v['total'], SAT=v.get('SAT', ''), UNSAT=v.get('UNSAT', ''))
    if kind == 'positions':
        return 'ok', dict(total=v['positions'], SAT=v['SAT'], UNSAT=v['UNSAT'])
    if kind == 'len':
        return 'ok', len(v)
    return 'ok', v


def build_report():
    nums, problems = {}, []
    for k, (src, key, kind) in NUMBERS.items():
        st, v = resolve(src, key, kind)
        nums[k] = dict(source=f'{R}/{src}', key=key, status=st, value=v if st == 'ok' else None,
                       detail='' if st == 'ok' else v)

    def fill(m):
        k, _, f = m.group(1).partition('.')
        n = nums[k]
        if n['status'] != 'ok':
            return 'unavailable'
        v = n['value']
        return str(v[f or 'total'] if isinstance(v, dict) else v)

    md = re.sub(r'\{([a-z_0-9]+(?:\.[A-Z]+)?)\}', fill, TEMPLATE)
    values = set()
    for n in nums.values():
        if n['status'] == 'ok':
            v = n['value']
            values |= {str(x) for x in (v.values() if isinstance(v, dict) else [v]) if x != ''}
    body = md.split('\n', 3)[3]  # the counts after the heading and the generation note
    counts = re.findall(r'(?<![\w.-])(\d+)(?![\w.]|-\d)', body)
    stray = sorted({c for c in counts if c not in values})
    if stray:
        problems.append(f'counts in the Markdown without a keyed source: {stray}')
    unavailable = sorted(k for k, n in nums.items() if n['status'] != 'ok')
    rep = dict(task='C27-08', reproduce='python3 -B -m experiments.claude_c27_08_report --check', numbers=nums,
               unavailable=unavailable, problems=problems,
               not_concluded=['speed comparison', 'coverage or success rate for other inputs'])
    return md, rep


def write_report(d, md, rep):
    d.mkdir(parents=True, exist_ok=True)
    (d / 'report.md').write_text(md)
    (d / 'report.json').write_text(json.dumps(rep, indent=1, sort_keys=True) + '\n')


def check():
    bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
    if bad:
        print('pinned modules unavailable or changed: ' + ', '.join(bad))
        return 2 if any(not Path(p).is_file() for p in bad) else 1
    st = {}
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_07_isolated', '--check'],
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        print(line)
    st['C27-07 combined reader'] = ('failure' if 'Traceback' in p.stderr else
                                    {0: 'ok', 1: 'disagreement', 2: 'missing input'}.get(p.returncode, 'failure'))
    tmp = Path(tempfile.mkdtemp(prefix='c27-08c-')).resolve()
    try:
        for name, (mod, committed, outs) in CHILDREN.items():
            out = tmp / committed
            q = subprocess.run([sys.executable, '-B', '-c', REDIRECT, mod, str(out)], capture_output=True, text=True)
            if q.returncode == 0:
                diff = [f for f in outs if not (R / committed / f).is_file()
                        or (out / f).read_bytes() != (R / committed / f).read_bytes()]
                missing = [f for f in outs if not (R / committed / f).is_file()]
                s = 'missing input' if missing else 'disagreement' if diff else 'ok'
                detail = f"outputs {'identical' if not diff else 'differ: ' + ', '.join(diff)}"
            else:
                tail = (q.stderr.strip().splitlines() or [''])[-1]
                s = 'missing input' if 'FileNotFoundError' in q.stderr or q.returncode == 2 else 'failure'
                detail = f'not rebuilt ({tail[:120]})'
            st[name] = s
            print(f'{name}: {s} | exit {q.returncode} | {detail}')
        md, rep = build_report()
        write_report(tmp / 'report', md, rep)
        diff = [f for f in ('report.md', 'report.json') if not (OUT / f).is_file()
                or (tmp / 'report' / f).read_bytes() != (OUT / f).read_bytes()]
        s = ('missing input' if rep['unavailable'] and not rep['problems'] else
             'disagreement' if rep['problems'] or diff else 'ok')
        st['C27-08 report'] = s
        print(f"C27-08 report: {s} | {len(NUMBERS) - len(rep['unavailable'])} of {len(NUMBERS)} numbers resolved"
              + (f"; unavailable: {', '.join(rep['unavailable'])}" if rep['unavailable'] else '')
              + (f"; {'; '.join(rep['problems'])}" if rep['problems'] else '')
              + f" | {'report identical' if not diff else 'report differs: ' + ', '.join(diff)}")
    finally:
        shutil.rmtree(tmp)
    vals = set(st.values())
    code = 1 if vals & {'disagreement', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'C27-08 combined: exit {code} (1 if any disagreement or failure; otherwise 2 if any missing input; '
          f'otherwise 0)')
    return code


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_c27_08_report.py' in tracked, 'git add this module and its report before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='c27-08-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_c27_08_report', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='C27-08', command='python3 -B -m experiments.claude_c27_08_report --check', exit=t['exit'],
                        processes=t['processes'], count=len(files), bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')], modules=MODULES)
        omit = f'{R}/{B6}'
        assert omit in files
        res = {}
        for n, (label, drop) in enumerate((('complete', None), (f'{B6} omitted', omit))):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                if f != drop:
                    (work / f).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, work / f)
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
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_08_report', '--check'],
                               cwd=work, env=env, capture_output=True, text=True)
            res[label] = dict(files=len(before), objects=len(kinds), head_resolves=head,
                              index_exists=(db / 'index').exists(), exit=p.returncode,
                              traceback='Traceback' in p.stderr, stderr_empty=not p.stderr.strip(),
                              lines=[x for x in p.stdout.splitlines() if not x.startswith('   ')],
                              input_tree_preserved=a7.hashes(work) == before)
            print(label, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_c27_08_report')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    ap.add_argument('--report-only', action='store_true', help='write report.md and report.json only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    md, rep = build_report()
    write_report(OUT, md, rep)
    print(md)
    print('unavailable', rep['unavailable'], '| problems', rep['problems'])
    if a.report_only or rep['problems'] or rep['unavailable']:
        return 1 if rep['problems'] else 2 if rep['unavailable'] else 0
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'missing_summary.json').write_text(json.dumps(dict(task='C27-08', results=res), indent=1,
                                                          sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    for k, v in res.items():
        print('##', k, '| exit', v['exit'], '| preserved', v['input_tree_preserved'], '| stderr empty',
              v['stderr_empty'])
        for line in v['lines']:
            print('   ', line)
    ok = (manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index']
          and res['complete']['exit'] == 0 and list(res.values())[1]['exit'] != 0
          and all(v['input_tree_preserved'] and v['stderr_empty'] and not v['head_resolves'] for v in res.values()))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
