"""D27-02: types and individual keys in the compact report.
The 38 keyed numbers of C27-08 (NUMBERS and TEMPLATE imported unchanged) are resolved field by field: a split has
the fields total, SAT and UNSAT, a position count positions, SAT and UNSAT, an integer or a length one field 'value'.
Every field gets its own status, and each slot of the Markdown is filled from its own field, so a defect in one field
leaves the unaffected fields of the same number and every other number usable.
Field statuses beyond D27-01's (missing file / invalid file / missing key / wrong type):
  null          the value is JSON null
  boolean       a Boolean where a count is expected (True == 1 and False == 0 in Python, so it would pass as a count)
  negative      a negative count
  duplicate key the same key twice in a JSON object on the path or in the value object, a repeated CSV column, or
                the same CSV denominator on two rows
  half split    only one of SAT and UNSAT is given
  split unusable the other half of the split is defective, or SAT + UNSAT differs from the total; both halves are
                then withheld, the total stays usable if its own field is
  ok            includes a legitimate zero: 0 is a count, never a defect
Containers are checked against SCHEMA (the shape of each committed value: object or list).
Classes: missing file -> missing input; every other non-ok status -> structural error.
--check (read-only) runs the checks of C27-08 --check (C27-07 --check, then C27-04, C27-05 and C27-06 with
redirected outputs), rebuilds the report with this resolver and compares it with the saved C27-08 report.md and the
saved report.json here. A saved report that is absent is missing input, not a disagreement. Exit 1 if any check
reports a disagreement, a structural error or a failure; otherwise 2 if any reports missing input; otherwise 0. The
final status is always printed.
The build runs 32 field controls on temporary copies of single source files (in process), then traces --check
(L26-04) and runs D27-01 --check and this --check in moved copies without HEAD or index (A27-07 helpers): complete,
D27-01's saved report.json absent, C27-08's saved report.md absent, this module's saved report.json absent, and one
null and one duplicated key in the B27-06 summary.
Outputs: experiments/results/d27-02-types/{report.json, fields.json, manifest.json, copies.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_d27_02_types --check     (read-only, about 80 s)
  python3 -B -m experiments.claude_d27_02_types             (report, field controls, trace, copies, about 15 min)
Written by Opus (Claude Opus 5.5) for todo.md task D27-02.
"""
import argparse
import contextlib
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
           'experiments/claude_d27_01_fields.py': '2d93f1e636f7090db384a78e7789ae1f8f1464bc9a2eace76b4862ab94fad1ab',
           'experiments/claude_c27_07_isolated.py': 'c5323f3abf720f414c8e09270e5c922e0c9fb3467dad1cab2c0027384a64968a',
           'experiments/claude_c27_04_selected.py': 'aa74af10e152e3685e2749a76877010f41e41ae2233c210eb6b3ec6d6a613bd9',
           'experiments/claude_c27_05_lists.py': '078985a1b8f30ea1c4c8d329d1233786f704f332edeff280f1c47ca8c1aee9d4',
           'experiments/claude_c27_06_scope.py': '93572673e3dbe066a38fb1a713f36fa53e6e003dfd180fe10d56f114de9b2141',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
R = Path('experiments/results')
OUT = R / 'd27-02-types'
C8_REPORT = R / 'c27-08-report' / 'report.md'
D1_REPORT = R / 'd27-01-fields' / 'report.json'
L, B6, S6, T3, S4 = ('b27-03-ledger/ledger.csv', 'b27-06-receipts/summary.json', 'c27-06-scope/summary.json',
                     'c27-03-trace/summary.json', 'c27-04-selected/summary.json')
# the container of each 'len' value in the committed sources
SCHEMA = {'arm_sensitive': dict, 'strongest_elsewhere': dict, 'over_clean': list, 'value_groups': list,
          'not_recounted': list}
CLASS = {'missing file': 'missing input'}


def klass(st):
    return 'ok' if st == 'ok' else CLASS.get(st, 'structural error')


def path_str(key, field=None):
    s = ''.join(f'[{k}]' if isinstance(k, int) else ('.' if i else '') + str(k) for i, k in enumerate(key))
    return s + (f'.{field}' if field is not None else '')


class Obj(dict):
    """A JSON object that remembers the keys it saw more than once."""
    dups = frozenset()


def pairs(items):
    o = Obj(items)
    seen, dups = set(), set()
    for k, _ in items:
        (dups if k in seen else seen).add(k)
    o.dups = frozenset(dups)
    return o


def count(x, where):
    """(status, value or detail) for one count field."""
    if x is None:
        return 'null', f'{where} is null'
    if isinstance(x, bool):
        return 'boolean', f'{where} = {json.dumps(x)}, a Boolean, not a count'
    if not isinstance(x, int):
        return 'wrong type', f'{where} = {x!r} ({type(x).__name__}), not a count'
    if x < 0:
        return 'negative', f'{where} = {x}, negative'
    return 'ok', x


def csv_count(s, where):
    if s == '':
        return 'missing key', f'{where} blank'
    if s.strip().lower() in ('true', 'false'):
        return 'boolean', f'{where} = {s!r}, a Boolean, not a count'
    if re.fullmatch(r'-\d+', s.strip()):
        return 'negative', f'{where} = {s!r}, negative'
    if not re.fullmatch(r'\d+', s.strip()):
        return 'wrong type', f'{where} = {s!r}, not a count'
    return 'ok', int(s)


def whole(st, detail, fields):
    return {f: (st, detail) for f in fields}


def split_fields(total, sat, unsat, tname, where, given):
    """Field statuses of a split; given=False means a blank split (both halves absent) is legitimate."""
    out = {tname: total}
    if not given:
        out.update(SAT=('ok', ''), UNSAT=('ok', ''))
        return out
    out.update(SAT=sat, UNSAT=unsat)
    if sat[0] == 'ok' and unsat[0] == 'ok':
        if total[0] == 'ok' and sat[1] + unsat[1] != total[1]:
            d = f'{where}: SAT {sat[1]} + UNSAT {unsat[1]} != {tname} {total[1]}'
            out.update(SAT=('split unusable', d), UNSAT=('split unusable', d))
    else:
        for f, other in (('SAT', unsat), ('UNSAT', sat)):
            if out[f][0] == 'ok':
                out[f] = ('split unusable', f'{where}: the other half is {other[0]}')
    return out


def resolve(name, src, key, kind, root=None):
    """{field: (status, value or detail)} for one keyed number."""
    base = root or R
    p = base / src
    fields = {'split': ('total', 'SAT', 'UNSAT'), 'positions': ('positions', 'SAT', 'UNSAT')}.get(kind, ('value',))
    if not p.is_file():
        return whole('missing file', f'{R}/{src} absent', fields)
    try:
        text = p.read_text()
    except (OSError, UnicodeDecodeError) as e:
        return whole('invalid file', f'{R}/{src} unreadable ({type(e).__name__})', fields)
    if not text.strip():
        return whole('invalid file', f'{R}/{src} empty', fields)
    if src.endswith('.csv'):
        try:
            rd = csv.reader(io.StringIO(text))
            head = next(rd)
            rows = list(rd)
        except (csv.Error, StopIteration) as e:
            return whole('invalid file', f'{R}/{src} not CSV ({type(e).__name__})', fields)
        rep = sorted({h for h in head if head.count(h) > 1})
        need = ('denominator', 'total', 'SAT', 'UNSAT')
        if any(h in need for h in rep):
            return whole('duplicate key', f'{R}/{src} column {rep} repeated', fields)
        if any(h not in head for h in need):
            return whole('missing key', f'{R}/{src} column {[h for h in need if h not in head]} absent', fields)
        rows = [dict(zip(head, r)) for r in rows]
        hit = [r for r in rows if r.get('denominator') == key[0]]
        where = f'{R}/{src} row {key[0]!r}'
        if not hit:
            return whole('missing key', f'{where} absent', fields)
        if len(hit) > 1:
            return whole('duplicate key', f'{where} appears {len(hit)} times', fields)
        r = hit[0]
        total = csv_count(r['total'] or '', f'{where} total')
        if (r['SAT'] == '') != (r['UNSAT'] == ''):
            d = f"{where}: half split SAT={r['SAT']!r} UNSAT={r['UNSAT']!r}"
            return dict(total=total, SAT=('half split', d), UNSAT=('half split', d))
        given = r['SAT'] != ''
        return split_fields(total, csv_count(r['SAT'], f'{where} SAT') if given else None,
                            csv_count(r['UNSAT'], f'{where} UNSAT') if given else None, 'total', where, given)
    try:
        v = json.loads(text, object_pairs_hook=pairs)
    except ValueError as e:
        return whole('invalid file', f'{R}/{src} not JSON ({type(e).__name__})', fields)
    for i, k in enumerate(key):
        here = path_str(key[:i]) or 'top level'
        if isinstance(k, int):
            if not isinstance(v, list):
                return whole('wrong type', f'{R}/{src} {here} is {type(v).__name__}, expected a list', fields)
            if not 0 <= k < len(v):
                return whole('missing key', f'{R}/{src} {path_str(key[:i + 1])} absent', fields)
        else:
            if v is None:
                return whole('null', f'{R}/{src} {here} is null', fields)
            if not isinstance(v, dict):
                return whole('wrong type', f'{R}/{src} {here} is {type(v).__name__}, expected an object', fields)
            if k not in v:
                return whole('missing key', f'{R}/{src} {path_str(key[:i + 1])} absent', fields)
            if k in v.dups:
                return whole('duplicate key', f'{R}/{src} {path_str(key[:i + 1])} appears twice', fields)
        v = v[k]
    where = f'{R}/{src} {path_str(key)}'
    if kind in ('split', 'positions'):
        if v is None:
            return whole('null', f'{where} is null', fields)
        if not isinstance(v, dict):
            return whole('wrong type', f'{where} is {type(v).__name__}, expected an object', fields)
        tname = fields[0]
        st = {}
        for f in fields:
            fw = f'{R}/{src} {path_str(key, f)}'
            if f in v.dups:
                st[f] = ('duplicate key', f'{fw} appears twice')
            elif f not in v:
                st[f] = ('missing key', f'{fw} absent')
            else:
                st[f] = count(v[f], fw)
        if kind == 'split' and 'SAT' not in v and 'UNSAT' not in v:
            return split_fields(st['total'], None, None, 'total', where, False)
        if kind == 'split' and ('SAT' in v) != ('UNSAT' in v):
            missing = 'UNSAT' if 'SAT' in v else 'SAT'
            d = f'{R}/{src} {path_str(key, missing)} absent (half split)'
            return dict(total=st['total'], SAT=('half split', d), UNSAT=('half split', d))
        return split_fields(st[tname], st['SAT'], st['UNSAT'], tname, where, True)
    if kind == 'len':
        want = SCHEMA[name]
        if v is None:
            return dict(value=('null', f'{where} is null'))
        if not isinstance(v, want):
            return dict(value=('wrong type', f'{where} is {type(v).__name__}, expected '
                                             f'{"an object" if want is dict else "a list"}'))
        if isinstance(v, Obj) and v.dups:
            return dict(value=('duplicate key', f'{where} has repeated keys {sorted(v.dups)}'))
        return dict(value=('ok', len(v)))
    return dict(value=count(v, where))


def number_status(fields):
    sts = [s for s, _ in fields.values() if s != 'ok']
    return sts[0] if sts else 'ok'


def build_report(root=None):
    from experiments import claude_c27_08_report as c8
    nums, problems = {}, []
    for k, (src, key, kind) in c8.NUMBERS.items():
        fs = resolve(k, src, key, kind, root)
        nums[k] = dict(source=f'{R}/{src}', key=path_str(key), status=number_status(fs),
                       fields={f: dict(status=s, value=x if s == 'ok' else None, detail='' if s == 'ok' else x)
                               for f, (s, x) in fs.items()})

    def fill(m):
        k, _, f = m.group(1).partition('.')
        fs = nums[k]['fields']
        f = f or next(iter(fs))
        return 'unavailable' if fs[f]['status'] != 'ok' else str(fs[f]['value'])

    md = re.sub(r'\{([a-z_0-9]+(?:\.[A-Z]+)?)\}', fill, c8.TEMPLATE)
    values = {str(x['value']) for n in nums.values() for x in n['fields'].values()
              if x['status'] == 'ok' and x['value'] != ''}
    body = md.split('\n', 3)[3]
    stray = sorted({c for c in re.findall(r'(?<![\w.-])(\d+)(?![\w.]|-\d)', body) if c not in values})
    if stray:
        problems.append(f'counts in the Markdown without a keyed source: {stray}')
    not_ok = {f'{k}.{f}': dict(status=x['status'], detail=x['detail']) for k, n in sorted(nums.items())
              for f, x in n['fields'].items() if x['status'] != 'ok'}
    rep = dict(task='D27-02', reproduce='python3 -B -m experiments.claude_d27_02_types --check',
               template='experiments/claude_c27_08_report.py TEMPLATE', numbers=nums, fields_not_ok=not_ok,
               problems=problems)
    return md, rep


def report_status(rep, saved):
    """saved: {name: 'identical' / 'differs' / 'absent'}."""
    classes = {klass(v['status']) for v in rep['fields_not_ok'].values()}
    if rep['problems']:
        return 'disagreement'
    if 'structural error' in classes:
        return 'structural error'
    if 'differs' in saved.values():
        return 'disagreement'
    if classes or 'absent' in saved.values():
        return 'missing input'
    return 'ok'


def run_checks():
    from experiments import claude_c27_08_report as c8
    st = {}
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_07_isolated', '--check'],
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        print(line)
    st['C27-07 combined reader'] = ('failure' if 'Traceback' in p.stderr else
                                    {0: 'ok', 1: 'disagreement', 2: 'missing input'}.get(p.returncode, 'failure'))
    tmp = Path(tempfile.mkdtemp(prefix='d27-02c-')).resolve()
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
    js = json.dumps(rep, indent=1, sort_keys=True) + '\n'
    saved = {}
    for label, path, new in (('C27-08 report.md', C8_REPORT, md), ('report.json', OUT / 'report.json', js)):
        saved[label] = 'absent' if not path.is_file() else 'identical' if path.read_text() == new else 'differs'
    s = report_status(rep, saved)
    st['compact report'] = s
    n = len(rep['numbers'])
    ok = sum(v['status'] == 'ok' for v in rep['numbers'].values())
    nf = sum(len(v['fields']) for v in rep['numbers'].values())
    print(f"compact report: {s} | {ok} of {n} numbers and {nf - len(rep['fields_not_ok'])} of {nf} fields usable"
          + (f"; {'; '.join(rep['problems'])}" if rep['problems'] else '')
          + ''.join(f' | saved {k} {v}' for k, v in saved.items()))
    for k, v in rep['fields_not_ok'].items():
        print(f"   {k}: {v['status']} ({klass(v['status'])}) | {v['detail']}")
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
        st['D27-02 reader'] = 'failure'
        print(f'D27-02 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for cls in ('missing input', 'structural error', 'disagreement', 'failure'):
        print(f"{cls}: {', '.join(k for k, v in st.items() if v == cls) or 'none'}")
    code = 1 if vals & {'disagreement', 'structural error', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'D27-02 final status: exit {code} (1 if any disagreement, structural error or failure; otherwise 2 if any '
          f'missing input; otherwise 0)')
    return code


# ---------- field controls on temporary copies of one source file ----------

def jedit(path, fn):
    d = json.loads(path.read_text())
    fn(d)
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')


def kept(d, i=2):
    return d['levels'][i]['kept']


def text_edit(path, old, new):
    t = path.read_text()
    assert t.count(old) == 1, old
    path.write_text(t.replace(old, new))


def ledger_edit(path, denom, **change):
    rows = list(csv.reader(io.StringIO(path.read_text())))
    head = rows[0]
    hit = [r for r in rows[1:] if r[head.index('denominator')] == denom]
    assert len(hit) == 1, denom
    for f, x in change.items():
        hit[0][head.index(f)] = x
    b = io.StringIO()
    csv.writer(b, lineterminator='\n').writerows(rows)
    path.write_text(b.getvalue())


def ledger_rows(path, fn):
    rows = list(csv.reader(io.StringIO(path.read_text())))
    rows = fn(rows)
    b = io.StringIO()
    csv.writer(b, lineterminator='\n').writerows(rows)
    path.write_text(b.getvalue())


T = 'checked originals with a qualifying in-budget call'
# levels[2].kept in the committed B27-06 summary, and the same object with "total" given twice (the second wins)
DUP_OLD = '"kept": {\n    "SAT": 123,\n    "UNSAT": 90,\n    "total": 213'
DUP_NEW = '"kept": {\n    "SAT": 123,\n    "UNSAT": 90,\n    "total": 999,\n    "total": 213'
# (name, source, edit, {number.field: expected status}) — every other field must stay ok with its committed value
CONTROLS = [
    ('JSON split: SAT absent', B6, lambda p: jedit(p, lambda d: kept(d).pop('SAT')),
     {'same_call.SAT': 'half split', 'same_call.UNSAT': 'half split'}),
    ('JSON split: total absent', B6, lambda p: jedit(p, lambda d: kept(d).pop('total')),
     {'same_call.total': 'missing key'}),
    ('JSON split: SAT null', B6, lambda p: jedit(p, lambda d: kept(d).update(SAT=None)),
     {'same_call.SAT': 'null', 'same_call.UNSAT': 'split unusable'}),
    ('JSON split: total null', B6, lambda p: jedit(p, lambda d: kept(d).update(total=None)),
     {'same_call.total': 'null'}),
    ('JSON split: SAT true', B6, lambda p: jedit(p, lambda d: kept(d).update(SAT=True)),
     {'same_call.SAT': 'boolean', 'same_call.UNSAT': 'split unusable'}),
    ('JSON zero: R4 total false', B6, lambda p: jedit(p, lambda d: kept(d, 3).update(total=False)),
     {'r4.total': 'boolean'}),
    ('JSON split: SAT -1, UNSAT 214 (sum kept)', B6, lambda p: jedit(p, lambda d: kept(d).update(SAT=-1, UNSAT=214)),
     {'same_call.SAT': 'negative', 'same_call.UNSAT': 'split unusable'}),
    ('JSON split: total "213" (string)', B6, lambda p: jedit(p, lambda d: kept(d).update(total='213')),
     {'same_call.total': 'wrong type'}),
    ('JSON split: SAT + UNSAT != total', B6, lambda p: jedit(p, lambda d: kept(d).update(SAT=124)),
     {'same_call.SAT': 'split unusable', 'same_call.UNSAT': 'split unusable'}),
    ('JSON container: kept is a list', B6, lambda p: jedit(p, lambda d: d['levels'][2].update(kept=[213, 123, 90])),
     {'same_call.total': 'wrong type', 'same_call.SAT': 'wrong type', 'same_call.UNSAT': 'wrong type'}),
    ('JSON container: levels is an object', B6,
     lambda p: jedit(p, lambda d: d.update(levels={str(i): x for i, x in enumerate(d['levels'])})),
     {f'{n}.{f}': 'wrong type' for n in ('same_call', 'r4') for f in ('total', 'SAT', 'UNSAT')}),
    ('JSON container: levels null', B6, lambda p: jedit(p, lambda d: d.update(levels=None)),
     {f'{n}.{f}': 'wrong type' for n in ('same_call', 'r4') for f in ('total', 'SAT', 'UNSAT')}),
    ('JSON duplicate: total twice in kept', B6, lambda p: text_edit(p, DUP_OLD, DUP_NEW),
     {'same_call.total': 'duplicate key'}),
    ('JSON duplicate: "levels" twice at top level', B6, lambda p: text_edit(p, '\n "levels": [', '\n "levels": [],\n "levels": ['),
     {f'{n}.{f}': 'duplicate key' for n in ('same_call', 'r4') for f in ('total', 'SAT', 'UNSAT')}),
    ('JSON duplicate: off the path ("task" twice)', B6, lambda p: text_edit(p, '\n "task": "B27-06"',
                                                                           '\n "task": "x",\n "task": "B27-06"'), {}),
    ('JSON legitimate zero: same_call 0 / 0 / 0', B6, lambda p: jedit(p, lambda d: kept(d).update(total=0, SAT=0,
                                                                                                    UNSAT=0)), {}),
    ('JSON int: joint null', S6, lambda p: jedit(p, lambda d: d.update(joint_receipt_and_clean_exit_by_call=None)),
     {'joint.value': 'null'}),
    ('JSON int: joint false', S6, lambda p: jedit(p, lambda d: d.update(joint_receipt_and_clean_exit_by_call=False)),
     {'joint.value': 'boolean'}),
    ('JSON int: exits_in_282 -5', S6, lambda p: jedit(p, lambda d: d.update(exits_in_282=-5)),
     {'exits_in_282.value': 'negative'}),
    ('JSON positions: positions null', S6, lambda p: jedit(
        p, lambda d: d['partition']['no verified record'].update(positions=None)), {'unreceipted.positions': 'null'}),
    ('JSON len: over_clean an object', S6, lambda p: jedit(
        p, lambda d: d.update(clean_over_budget_exits={str(i): x for i, x in enumerate(d['clean_over_budget_exits'])})),
     {'over_clean.value': 'wrong type'}),
    ('JSON len: not_recounted a string', T3, lambda p: jedit(p, lambda d: d.update(not_recounted='8 rows')),
     {'not_recounted.value': 'wrong type'}),
    ('JSON len: arm_sensitive a list', S4, lambda p: jedit(p, lambda d: d['key_sensitivity']['arm dropped'].update(
        changed_from_selected_group=list(d['key_sensitivity']['arm dropped']['changed_from_selected_group']))),
     {'arm_sensitive.value': 'wrong type'}),
    ('CSV: total blank', L, lambda p: ledger_edit(p, T, total=''), {'timed.total': 'missing key'}),
    ('CSV: total -215', L, lambda p: ledger_edit(p, T, total='-215'), {'timed.total': 'negative'}),
    ('CSV: total True', L, lambda p: ledger_edit(p, T, total='True'), {'timed.total': 'boolean'}),
    ('CSV: SAT blank only (half split)', L, lambda p: ledger_edit(p, T, SAT=''),
     {'timed.SAT': 'half split', 'timed.UNSAT': 'half split'}),
    ('CSV: SAT 2.5', L, lambda p: ledger_edit(p, T, SAT='2.5'),
     {'timed.SAT': 'wrong type', 'timed.UNSAT': 'split unusable'}),
    ('CSV: row duplicated (same values)', L, lambda p: ledger_rows(
        p, lambda rs: rs + [r for r in rs[1:] if r[rs[0].index('denominator')] == T]),
     {f'timed.{f}': 'duplicate key' for f in ('total', 'SAT', 'UNSAT')}),
    ('CSV: column SAT repeated', L, lambda p: ledger_rows(p, lambda rs: [r + [r[rs[0].index('SAT')]] for r in rs]),
     {f'{n}.{f}': 'duplicate key' for n in ('positions', 'checked_positions', 'fit_positions', 'checked', 'timed',
                                           'untimed', 'exits', 'clean', 'killed_certified')
      for f in ('total', 'SAT', 'UNSAT')}),
    ('CSV legitimate zero and blank: killed 0 / 2 kept, exits blank split', L, lambda p: None, {}),
    ('CSV legitimate zero: timed 0 / 0 / 0', L, lambda p: ledger_edit(p, T, total='0', SAT='0', UNSAT='0'), {}),
]


def field_controls():
    from experiments import claude_c27_08_report as c8
    base_md, base = build_report()
    assert not base['fields_not_ok'] and not base['problems']
    ref = {f'{k}.{f}': x['value'] for k, n in base['numbers'].items() for f, x in n['fields'].items()}
    out = []
    for name, src, fn, expect in CONTROLS:
        tmp = Path(tempfile.mkdtemp(prefix='d27-02f-')).resolve()
        try:
            root = tmp / 'results'
            for s in {x[0] for x in c8.NUMBERS.values()}:
                (root / s).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(R / s, root / s)
            fn(root / src)
            nums = {k: resolve(k, s, key, kind, root) for k, (s, key, kind) in c8.NUMBERS.items()}
        finally:
            shutil.rmtree(tmp)
        got = {f'{k}.{f}': s for k, fs in nums.items() for f, (s, _) in fs.items() if s != 'ok'}
        details = {f'{k}.{f}': x for k, fs in nums.items() for f, (s, x) in fs.items() if s != 'ok'}
        changed_ok = sorted(f'{k}.{f}' for k, fs in nums.items() for f, (s, x) in fs.items()
                            if s == 'ok' and x != ref[f'{k}.{f}'])
        usable = sum(s == 'ok' for fs in nums.values() for s, _ in fs.values())
        numbers_affected = sorted({k.split('.')[0] for k in got})
        statuses_match = got == expect
        out.append(dict(control=name, source=f'{R}/{src}', expected=expect, statuses=got, details=details,
                        statuses_match=statuses_match, fields_usable=usable, fields=len(ref),
                        numbers_affected=numbers_affected, numbers_fully_usable=38 - len(numbers_affected),
                        ok_fields_with_changed_value=changed_ok))
        print(('OK ' if statuses_match else 'BAD'), name, '|', got, '| usable', usable, '| changed', changed_ok,
              file=sys.stderr, flush=True)
    return out


# ---------- moved copies ----------

COPIES = {
    'complete': None,
    'D27-01 saved report.json absent': D1_REPORT,
    'C27-08 saved report.md absent': C8_REPORT,
    'D27-02 saved report.json absent': OUT / 'report.json',
    'B27-06 levels[2].kept.SAT null': ('null', None),
    'B27-06 levels[2].kept.total duplicated': ('dup', None),
}
READERS = {'D27-01': 'experiments.claude_d27_01_fields', 'D27-02': 'experiments.claude_d27_02_types'}
EXPECT = {('complete', 'D27-01'): 0, ('complete', 'D27-02'): 0,
          ('D27-01 saved report.json absent', 'D27-01'): 1, ('D27-01 saved report.json absent', 'D27-02'): 0,
          ('C27-08 saved report.md absent', 'D27-01'): 1, ('C27-08 saved report.md absent', 'D27-02'): 2,
          ('D27-02 saved report.json absent', 'D27-01'): 0, ('D27-02 saved report.json absent', 'D27-02'): 2,
          ('B27-06 levels[2].kept.SAT null', 'D27-01'): 1, ('B27-06 levels[2].kept.SAT null', 'D27-02'): 1,
          ('B27-06 levels[2].kept.total duplicated', 'D27-01'): 1,
          ('B27-06 levels[2].kept.total duplicated', 'D27-02'): 1}


def copy_edit(work, edit):
    if edit is None:
        return
    if isinstance(edit, Path):
        (work / edit).unlink()
        return
    t = work / R / B6
    if edit[0] == 'null':
        jedit(t, lambda d: kept(d).update(SAT=None))
    else:
        text_edit(t, DUP_OLD, DUP_NEW)


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_d27_02_types.py' in tracked, 'git add this module and its report before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='d27-02-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_d27_02_types', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        # D27-01 is run in the copies too, for comparison: its module and saved report
        extra = sorted({'experiments/claude_d27_01_fields.py', str(D1_REPORT)} - set(files))
        files = sorted(set(files) | set(extra))
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='D27-02', command='python3 -B -m experiments.claude_d27_02_types --check',
                        exit=t['exit'], processes=t['processes'], count=len(files), added_for_d27_01=extra,
                        bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')], modules=MODULES)
        res = {}
        n = 0
        for case, ed in COPIES.items():
            for reader, mod in READERS.items():
                first = tmp / 'built here' / str(n)
                work = first / 'checkout'
                for f in files:
                    (work / f).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, work / f)
                copy_edit(work, ed)
                db = first / 'history.git'
                a7.git('init', '--bare', '-q', str(db))
                a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                       data=a7.git('pack-objects', '--stdout', data=('\n'.join(sorted(kinds)) + '\n').encode()))
                moved = tmp / 'moved elsewhere' / f'copy {n} (renamed)'
                moved.parent.mkdir(parents=True, exist_ok=True)
                first.rename(moved)
                n += 1
                work, db = moved / 'checkout', moved / 'history.git'
                env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
                env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
                head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                      capture_output=True).returncode == 0
                before = a7.hashes(work)
                p = subprocess.run([sys.executable, '-B', '-m', mod, '--check'], cwd=work, env=env,
                                   capture_output=True, text=True)
                lines = p.stdout.splitlines()
                res[f'{case} | {reader}'] = dict(
                    case=case, reader=reader, exit=p.returncode, expected_exit=EXPECT[case, reader],
                    head_resolves=head, index_exists=(db / 'index').exists(),
                    traceback='Traceback' in p.stderr, stderr_empty=not p.stderr.strip(),
                    report_lines=[x for x in lines if x.startswith(('compact report', '   ', 'missing input:',
                                                                    'structural error:', 'disagreement:',
                                                                    'failure:', 'D27-0'))
                                  and not x.startswith('    ')],
                    children=[x for x in lines if x.startswith(('C27-0', 'combined'))],
                    input_tree_preserved=a7.hashes(work) == before)
                print(case, reader, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_d27_02_types')
    ap.add_argument('--check', action='store_true', help='read-only reader check')
    ap.add_argument('--report-only', action='store_true', help='write report.json only')
    ap.add_argument('--fields-only', action='store_true', help='report.json and the field controls only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    md, rep = build_report()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'report.json').write_text(json.dumps(rep, indent=1, sort_keys=True) + '\n')
    same = C8_REPORT.is_file() and md == C8_REPORT.read_text()
    print('report.md identical to C27-08:', same, '| fields not ok:', rep['fields_not_ok'], '| problems:',
          rep['problems'])
    if a.report_only or not same or rep['fields_not_ok'] or rep['problems']:
        return 0 if same and not rep['fields_not_ok'] and not rep['problems'] else 1
    fc = field_controls()
    (OUT / 'fields.json').write_text(json.dumps(dict(task='D27-02', controls=fc), indent=1, sort_keys=True) + '\n')
    fields_ok = all(c['statuses_match'] and not c['ok_fields_with_changed_value'] or
                    c['control'].startswith('JSON legitimate zero') or c['control'].startswith('CSV legitimate zero')
                    for c in fc)
    print('field controls:', sum(c['statuses_match'] for c in fc), 'of', len(fc), 'as expected')
    if a.fields_only:
        return 0 if fields_ok else 1
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'copies.json').write_text(json.dumps(dict(task='D27-02', results=res), indent=1, sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    good = True
    for k, r in res.items():
        ok = (r['exit'] == r['expected_exit'] and r['stderr_empty'] and not r['traceback']
              and r['input_tree_preserved'] and not r['head_resolves'])
        good &= ok
        print('##', 'OK ' if ok else 'BAD', k, '| exit', r['exit'], '(expected', r['expected_exit'], ')')
        for line in r['report_lines']:
            print('   ', line)
    return 0 if fields_ok and good and manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index'] \
        else 1


if __name__ == '__main__':
    sys.exit(main())
