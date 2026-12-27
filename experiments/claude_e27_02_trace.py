"""E27-02: bring the earlier 34 C27-03 recounts into a check of the saved values, field by field.
C27-03 is rebuilt unchanged in a temporary directory (its outputs redirected); its recount is computed afresh from the
primary tables (I26-01, J26-02, I26-02, U24-08, I26-04 and the B27-03 exit table). Two saved tables are then checked
row by row (rows matched by denominator, each denominator once):
  C27-03 trace    c27-03-trace/rows.csv       key, unit, total, SAT, UNSAT, split state, recount, recount source
  D27-08 record   d27-08-record/record.csv    key, unit, total, SAT, UNSAT, split state
Each field is compared with the rebuilt trace, and every saved value and saved recount text is compared numerically
with the fresh recount, so a recount text edited while the total is kept (480 -> 481) disagrees. A blank split stays
blank: a blank against a recount split is 'split unavailable', a 0 / 0 where the rebuilt row is blank is a
disagreement, and the split-state label must match the row's own values. A key must equal the rebuilt key and must
resolve in its source to the row's value, so an exchange of keys between two rows of equal value is caught by the
first test even though the second passes.
The 8 rows without a C27-03 recount are listed with where they are recounted now (E27-01 for five; D27-06, partly
inherited, for three) and are not compared here. For each of the 34, the saved interpretations its recount rests on
(classification columns written by an earlier module, not re-derived from the raw logs) are listed.
Statuses: ok; disagreement; structural error (a row absent or repeated, a value that is not a non-negative integer, a
half split, an unparsable recount); missing input (a declared file absent); failure (the rebuild exits non-zero).
Exit: 1 if any disagreement, structural error or failure; otherwise 2 if any missing input; otherwise 0.
Outputs: experiments/results/e27-02-trace/{fields.csv, rows.csv, summary.json, manifest.json, controls.json}
Run from the repository root:
  python3 -B -m experiments.claude_e27_02_trace --check   (read-only, about 1 s)
  python3 -B -m experiments.claude_e27_02_trace           (outputs, trace and ten isolated copies, about 5 s)
Written by Opus (Claude Opus 5.5) for todo.md task E27-02.
"""
import argparse
from collections import Counter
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

R = Path('experiments/results')
OUT = R / 'e27-02-trace'
MODULES = {'experiments/claude_c27_03_trace.py': '78bad08f7b82feb5add18c4ea8ebfdd121f90fe0a943948ba90750d57d3e633a',
           'experiments/claude_b27_08_record.py': '2c2e375faa1c0ce74be96a79e1afb4dc51fda2fe5e8f27509d4fd285bf1630d5',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
TRACE, RECORD = 'c27-03-trace/rows.csv', 'd27-08-record/record.csv'
REBUILT = ('rows.csv', 'prose.csv', 'summary.json', 'controls.json')
ELSEWHERE = {  # rows without a C27-03 recount
    'first qualifying record not on the selected call': 'E27-01 (D27-04 list)',
    'strongest record on another call on the digest': 'E27-01 (D27-04 list)',
    'strongest record not a call row': 'E27-01 (D27-04 list)',
    'comparisons of the selected calls': 'E27-01 (D27-05 list)',
    'selected, serial and paired positions, united by identity': 'E27-01 (D27-05 list)',
    'reason memberships of the 97 exclusions': 'D27-06, partly inherited',
    'unresolved X251 labels': 'D27-06, partly inherited',
    'change log entries': 'D27-06, partly inherited'}
# saved interpretations each recount rests on, by C27-03 recount source: classification columns an earlier module
# wrote; the verdict labels (J26-02, checked by C27-03 against U24-08, I26-02 and I26-01) underlie every split
INTERP = {
    'I26-01: all rows': [],
    'I26-01: in_312': ['I26-01 in_312'],
    'I26-01: in_312 and cls fit': ['I26-01 in_312', 'I26-01 cls'],
    'I26-01: in_312 and cls over': ['I26-01 in_312', 'I26-01 cls'],
    'U24-08: all rows': [],
    'U24-08: one class row per original': [],
    'J26-02: timing_category within 10 s (= I26-01 originals with a fit position)': ['J26-02 timing_category'],
    'J26-02: other timing categories': ['J26-02 timing_category'],
    'J26-02: pooled + serial': ['J26-02 timing'],
    'I26-04: pairs.csv rows': [],
    'B27-03 exits.csv rows': [],
    'B27-03 exits.csv: in_union': ['B27-03 in_union'],
    'B27-03 exits.csv: state clean': ['B27-03 state'],
    'B27-03 exits.csv: state clean and in_budget_checked': ['B27-03 state', 'B27-03 in_budget_checked'],
    'B27-03 exits.csv: state killed after a final certified event': ['B27-03 state'],
    'I26-02: relation no verified record': ['I26-02 relation'],
    'I26-01: distinct digests not in the 312, by AS9 label': ['I26-01 in_312', 'I26-01 label'],
    'I26-01 positions of the 215 by original; condition = (log, section, arm), a missing arm kept as its own value':
        ['J26-02 timing_category', 'I26-01 in_312', 'I26-01 cls'],
    'U24-08 qualifying_class x I26-02 relation at the J26-02 selected call':
        ['J26-02 timing_category', 'J26-02 timing_call', 'U24-08 qualifying_class', 'I26-02 relation'],
    'I26-02 relations and labels, J26-02 selected calls, B27-03 exits.csv':
        ['J26-02 timing_category', 'J26-02 timing_call', 'I26-02 relation', 'I26-02 record_label', 'B27-03 state',
         'B27-03 answer'],
}
RC = re.compile(r'^(\d+) \((\d*) / (\d*)\)$')


def table(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_text())))


def declared():
    from experiments import claude_c27_03_trace as c3
    return list(c3.SOURCES)


def integer(x):
    return int(x) if isinstance(x, str) and x.isdigit() else None


def values(r):
    """(total, SAT, UNSAT) with '' for a blank half, or a structural problem."""
    t, s, u = (r.get(k, '') for k in ('total', 'SAT', 'UNSAT'))
    if integer(t) is None:
        return None, f'total {t!r} is not a non-negative integer'
    if (s == '') != (u == ''):
        return None, f'half split {s!r} / {u!r}'
    if s != '' and (integer(s) is None or integer(u) is None):
        return None, f'invalid split {s!r} / {u!r}'
    return (int(t), '' if s == '' else int(s), '' if u == '' else int(u)), ''


def split_state(v):
    return 'unavailable (blank)' if v[1] == '' else 'given, both zero' if v[1] == v[2] == 0 else 'given'


def resolve(src, key):
    """The value a row's key reaches in its source, or None."""
    p = R / src[len('experiments/results/'):]
    if not p.is_file():
        return FileNotFoundError
    k = json.loads(key)
    if p.suffix == '.csv':
        hit = [r for r in table(p) if r.get(k[0]) == k[1]]
        return values(hit[0])[0] if len(hit) == 1 else None
    v = json.loads(p.read_text())
    for x in k:
        if isinstance(v, dict) and isinstance(x, str) and x in v:
            v = v[x]
        elif isinstance(v, list) and isinstance(x, int) and not isinstance(x, bool) and 0 <= x < len(v):
            v = v[x]
        else:
            return None
    if not isinstance(v, dict):
        return None
    return values({f: '' if v.get(f) in (None, '') else str(v.get(f)) for f in ('total', 'SAT', 'UNSAT')})[0]


def check_table(name, saved, rebuilt, fresh, fields):
    """Field statuses of one saved table against the rebuilt trace and the fresh recount."""
    out = []
    by = Counter(r['denominator'] for r in saved)

    def put(den, field, status, saved_v, against, detail=''):
        out.append(dict(table=name, denominator=den, field=field, status=status, saved=saved_v, against=against,
                        detail=detail))

    for den, b in rebuilt.items():
        if by[den] != 1:
            put(den, 'row', 'structural error', by[den], 1, 'row absent' if not by[den] else 'row repeated')
            continue
        s = next(r for r in saved if r['denominator'] == den)
        v, why = values(s)
        if v is None:
            put(den, 'value', 'structural error', f"{s['total']} ({s['SAT']} / {s['UNSAT']})", '', why)
            continue
        bv = values(b)[0]
        # key: equal to the rebuilt key, and resolving in the source to the row's value
        put(den, 'key', 'ok' if s['key'] == b['key'] else 'disagreement', s['key'], b['key'],
            '' if s['key'] == b['key'] else 'key differs from the rebuilt trace')
        got = resolve(s['source'], s['key'])
        put(den, 'key resolves to the value', 'missing input' if got is FileNotFoundError else
            'ok' if got == v else 'disagreement', f'{v}', f'{got}', '' if got == v else 'the key reaches another value')
        put(den, 'unit', 'ok' if s['unit'] == b['unit'] else 'disagreement', s['unit'], b['unit'])
        put(den, 'value', 'ok' if v == bv else 'disagreement', f'{v}', f'{bv}', '' if v == bv else
            'differs from the rebuilt trace')
        st = split_state(v)
        put(den, 'split state', 'ok' if s['split'] == st == b['split'] else 'disagreement',
            s['split'], b['split'], '' if s['split'] == st else f'label does not match its own values ({st})')
        if v[1] != '' and v[1] + v[2] != v[0]:
            put(den, 'split adds up', 'disagreement', f'{v[1]} + {v[2]}', v[0])
        f = fresh.get(den)
        if f is None:
            continue
        ok_tot = v[0] == f[0]
        ok_split = v[1] == '' or (f[1] != '' and (v[1], v[2]) == (f[1], f[2]))
        put(den, 'value vs fresh recount', 'ok' if ok_tot and ok_split else 'disagreement', f'{v}', f'{f}',
            '' if ok_tot and ok_split else 'total differs' if not ok_tot else
            'split given where the recount has none' if f[1] == '' else 'split differs')
        if 'recount' in fields:
            m = RC.match(s['recount'])
            if not m:
                put(den, 'recount', 'structural error', s['recount'], '', 'recount text absent or unparsable')
            else:
                sv = (int(m[1]), '' if m[2] == '' else int(m[2]), '' if m[3] == '' else int(m[3]))
                put(den, 'recount', 'ok' if sv == f else 'disagreement', s['recount'], b['recount'],
                    '' if sv == f else 'saved recount differs from the fresh recount')
            put(den, 'recount source', 'ok' if s['recount_from'] == b['recount_from'] else 'disagreement',
                s['recount_from'], b['recount_from'])
    for den in by:
        if den not in rebuilt:
            put(den, 'row', 'structural error', by[den], 0, 'row not in the rebuilt trace')
    return out


def check(write_to=None):
    st, fields_out, rows_out = {}, [], []
    try:
        bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            st['pinned modules'] = 'missing input' if all(not Path(p).is_file() for p in bad) else 'disagreement'
            print(f"pinned modules: {st['pinned modules']} | {', '.join(bad)}")
            raise StopIteration
        miss = [f for f in declared() if not (R / f).is_file()]
        if miss:
            st['C27-03 rebuild'] = 'missing input'
            print(f"C27-03 rebuild: missing input | not run | missing: {', '.join(miss)}")
            raise StopIteration
        tmp = Path(tempfile.mkdtemp(prefix='e27-02c-')).resolve()
        try:
            q = subprocess.run([sys.executable, '-B', '-c', REDIRECT, 'experiments.claude_c27_03_trace',
                                str(tmp / 'c27-03-trace')], capture_output=True, text=True)
            # C27-03 exits 1 when a row disagrees with its recount and still writes its rows; 2 for a missing source
            wrote = (tmp / 'c27-03-trace/rows.csv').is_file() and 'Traceback' not in q.stderr
            if q.returncode == 2 and not wrote:
                st['C27-03 rebuild'] = 'missing input'
                print(f'C27-03 rebuild: missing input | exit 2 | {q.stdout.strip()[:160]}')
                raise StopIteration
            if q.returncode not in (0, 1) or not wrote:
                st['C27-03 rebuild'] = 'failure'
                tail = (q.stderr.strip().splitlines() or q.stdout.strip().splitlines() or [''])[-1]
                print(f'C27-03 rebuild: failure | exit {q.returncode} | {tail[:160]}')
                raise StopIteration
            rebuilt_rows = table(tmp / 'c27-03-trace/rows.csv')
            same = [f for f in REBUILT if (tmp / 'c27-03-trace' / f).read_bytes() == (R / 'c27-03-trace' / f).read_bytes()]
        finally:
            shutil.rmtree(tmp)
        st['C27-03 rebuild'] = 'ok' if q.returncode == 0 else 'disagreement'
        print(f"C27-03 rebuild: {st['C27-03 rebuild']} | exit {q.returncode} | {len(rebuilt_rows)} rows | "
              f"identical to the committed: "
              f"{', '.join(same) or 'none'}")
        bad_rebuilt = [r['denominator'] for r in rebuilt_rows if r['verdict'] != 'ok']
        if bad_rebuilt:
            st['C27-03 rebuilt verdicts'] = 'disagreement'
            print(f"C27-03 rebuilt verdicts: disagreement | {', '.join(bad_rebuilt)}")
        if bad_rebuilt:
            print('   (a rebuilt row takes its value from the B27-08 record; its fresh recount is kept)')
        rebuilt = {r['denominator']: r for r in rebuilt_rows}
        fresh = {}
        for r in rebuilt_rows:
            m = RC.match(r['recount'])
            if m:
                fresh[r['denominator']] = (int(m[1]), '' if m[2] == '' else int(m[2]), '' if m[3] == '' else int(m[3]))
        for name, rel, fields in (('C27-03 trace', TRACE, ('recount',)), ('D27-08 record', RECORD, ())):
            if not (R / rel).is_file():
                st[name] = 'missing input'
                print(f'{name}: missing input | {rel}')
                continue
            res = check_table(name, table(R / rel), rebuilt, fresh, fields)
            fields_out += res
            cnt = Counter(x['status'] for x in res)
            for x in res:
                if x['status'] != 'ok':
                    st[f"{name} | {x['denominator']} | {x['field']}"] = x['status']
                    print(f"   {name} | {x['denominator']} | {x['field']}: {x['status']} | saved {x['saved']} | "
                          f"against {x['against']} | {x['detail']}")
            worst = next((c for c in ('structural error', 'disagreement', 'missing input') if cnt[c]), 'ok')
            st[name] = worst
            print(f"{name}: {worst} | {cnt['ok']} of {len(res)} field checks ok")
        for den, r in rebuilt.items():
            interp = INTERP.get(r['recount_from'], None) if den in fresh else None
            rows_out.append(dict(denominator=den, unit=r['unit'], fresh_recount=r['recount'],
                                 recount_from=r['recount_from'],
                                 recounted_here='yes' if den in fresh else 'no: ' + ELSEWHERE.get(den, 'unknown'),
                                 saved_interpretations='|'.join(interp or []),
                                 depends_on_saved_interpretation='' if den not in fresh else
                                 'yes' if interp else 'no' if interp == [] else 'unmapped'))
        n = sum(den in fresh for den in rebuilt)
        dep = sum(r['depends_on_saved_interpretation'] == 'yes' for r in rows_out)
        print(f'rows recounted by the rebuilt C27-03: {n} of {len(rebuilt)}; of these, {dep} rest on a saved '
              f'interpretation and {n - dep} only on row counts')
        if any(r['depends_on_saved_interpretation'] == 'unmapped' for r in rows_out):
            st['interpretation map'] = 'structural error'
            print('interpretation map: structural error | a recount source is not mapped')
    except StopIteration:
        pass
    except Exception as e:  # report, never raise
        st['E27-02 reader'] = 'failure'
        print(f'E27-02 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for cls in ('missing input', 'disagreement', 'structural error', 'failure'):
        print(f"{cls}: {', '.join(k for k, v in st.items() if v == cls) or 'none'}")
    code = 1 if vals & {'disagreement', 'structural error', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'E27-02 final status: exit {code} (1 if any disagreement, structural error or failure; otherwise 2 if any '
          f'missing input; otherwise 0)')
    if write_to is not None:
        write_to.update(fields=fields_out, rows=rows_out, statuses=st, exit=code)
    return code


# ---------- controls in isolated copies ----------

def sub(path, old, new):
    t = path.read_text()
    assert t.count(old) == 1, (path, old, t.count(old))
    path.write_text(t.replace(old, new))


def swap_key(path, a, b):
    t = path.read_text()
    rows = list(csv.DictReader(io.StringIO(t)))
    ia = next(i for i, r in enumerate(rows) if r['denominator'] == a)
    ib = next(i for i, r in enumerate(rows) if r['denominator'] == b)
    assert (rows[ia]['total'], rows[ia]['SAT'], rows[ia]['UNSAT']) == (rows[ib]['total'], rows[ib]['SAT'],
                                                                       rows[ib]['UNSAT'])
    rows[ia]['key'], rows[ib]['key'] = rows[ib]['key'], rows[ia]['key']
    b_ = io.StringIO()
    w = csv.DictWriter(b_, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(b_.getvalue())


P480 = 'positions in the eight timing logs'
W199, S199 = 'worker digest measured later, same-call receipt', '... with a single observation'
T480 = 'ledger,positions in the eight timing logs,positions,480,,,unavailable (blank),'
EDITS = {
    'trace recount 480 -> 481, total kept': lambda w: sub(w / R / TRACE, ',480 ( / ),', ',481 ( / ),'),
    'trace blank split -> 0 / 0, label kept': lambda w: sub(w / R / TRACE, T480,
                                                           T480.replace(',480,,,', ',480,0,0,')),
    'trace blank split -> 0 / 0, label given both zero': lambda w: sub(
        w / R / TRACE, T480, 'ledger,positions in the eight timing logs,positions,480,0,0,"given, both zero",'),
    'record blank split -> 0 / 0, label given both zero': lambda w: sub(
        w / R / RECORD, T480, 'ledger,positions in the eight timing logs,positions,480,0,0,"given, both zero",'),
    'trace keys exchanged between the two 199 (114 / 85) rows': lambda w: swap_key(w / R / TRACE, W199, S199),
    'record keys exchanged between the two 199 (114 / 85) rows': lambda w: swap_key(w / R / RECORD, W199, S199),
    'trace 408 -> 409 in total and recount': lambda w: sub(w / R / TRACE, ',408,,,unavailable (blank),',
                                                           ',409,,,unavailable (blank),') or sub(
        w / R / TRACE, ',408 ( / ),', ',409 ( / ),'),
    'record 408 -> 409': lambda w: sub(w / R / RECORD, ',408,,,unavailable (blank),', ',409,,,unavailable (blank),'),
    'B27-08 record 408 -> 409': lambda w: sub(w / R / 'b27-08-record/record.csv', ',positions on checked originals,408,',
                                              ',positions on checked originals,409,'),
    'i26-01 positions.csv removed': lambda w: (w / R / 'i26-01-log-sections/positions.csv').unlink(),
}
T, D = 'C27-03 trace', 'D27-08 record'
CONTROLS = {  # case: (edits, expected exit, status lines that must appear)
    'complete': ((), 0, [f'{T}: ok', f'{D}: ok']),
    'recount text 480 -> 481, total kept': (
        ('trace recount 480 -> 481, total kept',), 1, [f'{T} | {P480} | recount: disagreement']),
    'blank -> 0 / 0 in the trace, label left blank': (
        ('trace blank split -> 0 / 0, label kept',), 1,
        [f'{T} | {P480} | split state: disagreement', f'{T} | {P480} | value: disagreement']),
    'blank -> 0 / 0 in the trace with a matching label': (
        ('trace blank split -> 0 / 0, label given both zero',), 1,
        [f'{T} | {P480} | split state: disagreement', f'{T} | {P480} | value vs fresh recount: disagreement']),
    'blank -> 0 / 0 in the record with a matching label': (
        ('record blank split -> 0 / 0, label given both zero',), 1,
        [f'{D} | {P480} | split state: disagreement', f'{D} | {P480} | value vs fresh recount: disagreement']),
    'same-value key exchange in the trace': (
        ('trace keys exchanged between the two 199 (114 / 85) rows',), 1,
        [f'{T} | {W199} | key: disagreement', f'{T} | {S199} | key: disagreement']),
    'same-value key exchange in the record': (
        ('record keys exchanged between the two 199 (114 / 85) rows',), 1,
        [f'{D} | {W199} | key: disagreement', f'{D} | {S199} | key: disagreement']),
    'consistent edit of both tables: 408 -> 409 with the recount text': (
        ('trace 408 -> 409 in total and recount', 'record 408 -> 409'), 1,
        [f'{T} | positions on checked originals | value vs fresh recount: disagreement',
         f'{T} | positions on checked originals | recount: disagreement',
         f'{D} | positions on checked originals | value vs fresh recount: disagreement']),
    'consistent edit of three tables: 408 -> 409 also in the B27-08 record the rebuild reads': (
        ('trace 408 -> 409 in total and recount', 'record 408 -> 409', 'B27-08 record 408 -> 409'), 1,
        ['C27-03 rebuilt verdicts: disagreement',
         f'{T} | positions on checked originals | value vs fresh recount: disagreement',
         f'{T} | positions on checked originals | recount: disagreement',
         f'{D} | positions on checked originals | value vs fresh recount: disagreement']),
    'declared input removed: i26-01 positions.csv': (
        ('i26-01 positions.csv removed',), 2, ['C27-03 rebuild: missing input']),
}


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_e27_02_trace.py' in tracked, 'git add this module before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='e27-02-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_e27_02_trace', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='E27-02', command='python3 -B -m experiments.claude_e27_02_trace --check',
                        exit=t['exit'], processes=t['processes'], count=len(files),
                        bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')], modules=MODULES)
        res = {}
        for n, (case, (edits, expect, need)) in enumerate(CONTROLS.items()):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            for e in edits:
                EDITS[e](work)
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            if kinds:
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
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_e27_02_trace', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            lines = p.stdout.splitlines()
            lost = [x for x in need if not any(y.strip().startswith(x) for y in lines)]
            res[case] = dict(edits=list(edits), exit=p.returncode, expected_exit=expect, required=need, lost=lost,
                             head_resolves=head, index_exists=(db / 'index').exists(),
                             stderr_empty=not p.stderr.strip(), input_tree_preserved=a7.hashes(work) == before,
                             lines=lines)
            res[case]['ok'] = (p.returncode == expect and not lost and res[case]['stderr_empty']
                               and res[case]['input_tree_preserved'] and not head and not res[case]['index_exists'])
            print(case, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=keys, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(b.getvalue())


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_e27_02_trace')
    ap.add_argument('--check', action='store_true', help='read-only check')
    ap.add_argument('--outputs-only', action='store_true', help='write fields, rows and summary only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    got = {}
    code = check(got)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / 'fields.csv', got['fields'])
    write_csv(OUT / 'rows.csv', got['rows'])
    rows = got['rows']
    interp = Counter(x for r in rows for x in r['saved_interpretations'].split('|') if x)
    summary = dict(task='E27-02', exit=code, field_checks=len(got['fields']),
                   statuses={t: dict(Counter(x['status'] for x in got['fields'] if x['table'] == t))
                             for t in ('C27-03 trace', 'D27-08 record')},
                   rows=len(rows), recounted_here=sum(r['recounted_here'] == 'yes' for r in rows),
                   not_recounted_here={r['denominator']: r['recounted_here'][4:] for r in rows
                                       if r['recounted_here'] != 'yes'},
                   resting_on_saved_interpretations=sum(r['depends_on_saved_interpretation'] == 'yes' for r in rows),
                   only_row_counts=[r['denominator'] for r in rows if r['depends_on_saved_interpretation'] == 'no'],
                   interpretations=dict(sorted(interp.items())),
                   reproduce='python3 -B -m experiments.claude_e27_02_trace --check', modules=MODULES)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    if a.outputs_only:
        return code
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='E27-02', controls=res), indent=1, sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    ok = code == 0 and manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index']
    for k, r in res.items():
        ok &= r['ok']
        print('##', 'OK ' if r['ok'] else 'BAD', k, '| exit', r['exit'], '(expected', r['expected_exit'], ') lost',
              r['lost'])
        for line in r['lines']:
            if line.startswith('   ') or line.startswith(('C27-03', 'D27-08', 'E27-02 final')):
                print('   ', line[:220])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
