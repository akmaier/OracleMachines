"""C27-03: every number in the B27-08 reader traced to its source.
For each of the 42 record rows: the source key resolves; the committed record equals the source in total, SAT and
UNSAT; a blank split (unavailable) is kept apart from a split of zero; SAT + UNSAT = total when both are given; the
unit is stated; and where the primary tables allow it, the row is recounted independently of its producer from
  I26-01 positions.csv (the 480 positions), J26-02 originals.csv (the 312 and their selected calls),
  I26-02 positions.csv (receipt relation of the 282), U24-08 archive_table.csv (verdicts, classes),
  I26-04 pairs.csv (the 60 pairs) and B27-03 exits.csv (the 38 exit records; the ledger's own output).
Per original, the verdict labels of J26-02, U24-08, I26-02 and I26-01 must agree.
Every number in the record's prose (limits, unsupported inferences, indistinguishable alternatives) is matched to
keyed data: the declared denominator, another row with that value (listed), an original ID among the 312, or none
(unverified).
Controls on temporary copies: edits that keep the totals and swap two labels.
Outputs: experiments/results/c27-03-trace/{rows.csv, prose.csv, summary.json, controls.json}
Exit 0 when every row resolves, equals its source, is consistent and agrees with any recount, and the verdict labels
agree; else 1; 2 if a source file is missing.
Run from the repository root:  python3 -B -m experiments.claude_c27_03_trace
Written by Opus (Claude Opus 5.5) for todo.md task C27-03.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

MODULES = {'experiments/claude_b27_08_record.py': '2c2e375faa1c0ce74be96a79e1afb4dc51fda2fe5e8f27509d4fd285bf1630d5'}
R = Path('experiments/results')
OUT = R / 'c27-03-trace'
SOURCES = ['b27-08-record/record.csv', 'b27-08-record/record.json', 'b27-03-ledger/ledger.csv',
           'b27-03-ledger/exits.csv', 'b27-04-mixed/summary.json', 'b27-05-classes/summary.json',
           'b27-06-receipts/summary.json', 'i26-01-log-sections/positions.csv', 'i26-02-verified-vs-selected/positions.csv',
           'j26-02-selected-times/originals.csv', 'u24-08-archive-table/archive_table.csv',
           'i26-04-explicit-pairs/pairs.csv']
SAME, OTHER = 'verified, selected files, selected call', 'verified, selected files, another call with identical bytes'
FAIL = ('over', 'timeout', 'deadline')
UNIT = {  # unit of every row, by denominator
    'positions in the eight timing logs': 'positions', 'positions on checked originals': 'positions',
    'in-budget (fit) positions on checked originals': 'positions', 'checked originals': 'originals',
    'checked originals with a qualifying in-budget call': 'originals',
    'checked originals without a qualifying time': 'originals', 'reason memberships of the 97 exclusions':
    'reason memberships', 'timed originals by checker reading': 'originals',
    'over-budget positions on checked originals': 'positions', 'comparisons of the selected calls': 'selected calls',
    'explicit pairs': 'pairs', 'selected, serial and paired positions, united by identity': 'positions',
    'exit records on the united selected, serial and paired positions': 'exit records',
    'exit records in the eight logs': 'exit records', 'clean exits in the eight logs': 'exit records',
    'clean exits on in-budget calls on checked originals': 'exit records',
    'exits killed by signal 24 after a final certified event': 'exit records',
    'in-budget checked positions without a verified receipt': 'positions', 'AS9 inputs outside the 312': 'inputs',
    'unresolved X251 labels': 'labels', 'change log entries': 'log entries',
    'input evidence classes of the checked originals': 'originals'}


def read(rel):
    return (R / rel).read_text()


def rows_of(rel):
    return list(csv.DictReader(io.StringIO(read(rel))))


def resolve(src, key):
    """(found, {total, SAT, UNSAT}) for a record row's source link; '' for a split the source leaves blank."""
    if src.endswith('.csv'):
        row = next((r for r in rows_of(src) if r['denominator'] == key[0]), None)
        if row is None:
            return False, None
        return True, dict(total=int(row['total']), SAT=row['SAT'] and int(row['SAT']),
                          UNSAT=row['UNSAT'] and int(row['UNSAT']))
    v = json.loads(read(src))
    for k in key:
        try:
            v = v[k]
        except (KeyError, IndexError, TypeError):
            return False, None
    return True, dict(total=v.get('total'), SAT=v.get('SAT', ''), UNSAT=v.get('UNSAT', ''))


def split(ids, verdict):
    c = Counter(verdict[i] for i in ids)
    return dict(total=len(ids), SAT=c['SAT'], UNSAT=c['UNSAT'])


def recount():
    """{denominator: (unit, {total, SAT, UNSAT}, how)} counted from the primary tables, not from the producers."""
    P = rows_of('i26-01-log-sections/positions.csv')
    J = rows_of('j26-02-selected-times/originals.csv')
    I = {r['position']: r for r in rows_of('i26-02-verified-vs-selected/positions.csv')}
    U = rows_of('u24-08-archive-table/archive_table.csv')
    E = rows_of('b27-03-ledger/exits.csv')
    pairs = rows_of('i26-04-explicit-pairs/pairs.csv')
    verdict = {j['id']: j['verdict'] for j in J}
    out = {}

    def put(den, unit, total, how, sat='', unsat=''):
        out[den] = (unit, dict(total=total, SAT=sat, UNSAT=unsat), how)

    def put_ids(den, unit, ids, how):
        out[den] = (unit, split(ids, verdict), how)

    by_digest = {j['source']: j['id'] for j in J}
    chk = [dict(p, row_key=p['row_key'] or by_digest[p['digest']]) for p in P if p['in_312'] == 'True']
    put('positions in the eight timing logs', 'positions', len(P), 'I26-01: all rows')
    put('positions on checked originals', 'positions', len(chk), 'I26-01: in_312')
    put('in-budget (fit) positions on checked originals', 'positions', sum(p['cls'] == 'fit' for p in chk),
        'I26-01: in_312 and cls fit')
    put('over-budget positions on checked originals', 'positions', sum(p['cls'] == 'over' for p in chk),
        'I26-01: in_312 and cls over')
    put_ids('checked originals', 'originals', [u['id'] for u in U], 'U24-08: all rows')
    put_ids('input evidence classes of the checked originals', 'originals', [u['id'] for u in U],
            'U24-08: one class row per original')
    timed = [j['id'] for j in J if j['timing_category'] == 'within 10 s']
    fit_ids = sorted({p['row_key'] for p in chk if p['cls'] == 'fit'})
    assert sorted(timed) == fit_ids, 'J26-02 timed originals differ from I26-01 fit originals'
    put_ids('checked originals with a qualifying in-budget call', 'originals', timed,
            'J26-02: timing_category within 10 s (= I26-01 originals with a fit position)')
    put_ids('checked originals without a qualifying time', 'originals',
            [j['id'] for j in J if j['timing_category'] != 'within 10 s'], 'J26-02: other timing categories')
    put('timed originals by checker reading', 'originals',
        sum(j['timing'] in ('within 10 s, pooled', 'within 10 s, serial') for j in J), 'J26-02: pooled + serial')
    put('explicit pairs', 'pairs', len(pairs), 'I26-04: pairs.csv rows')
    put('exit records in the eight logs', 'exit records', len(E), 'B27-03 exits.csv rows')
    sel_pos = {j['timing_call'] for j in J if j['timing_category'] == 'within 10 s'}
    put('exit records on the united selected, serial and paired positions', 'exit records',
        sum(e['in_union'] == 'True' for e in E), 'B27-03 exits.csv: in_union')
    for den, rows, how in (('clean exits in the eight logs', [e for e in E if e['state'] == 'clean'], 'state clean'),
                           ('clean exits on in-budget calls on checked originals',
                            [e for e in E if e['state'] == 'clean' and e['in_budget_checked'] == 'True'],
                            'state clean and in_budget_checked'),
                           ('exits killed by signal 24 after a final certified event',
                            [e for e in E if e['state'] == 'killed after a final certified event'],
                            'state killed after a final certified event')):
        c = Counter(e['verdict'] for e in rows)
        put(den, 'exit records', len(rows), 'B27-03 exits.csv: ' + how, c['SAT'], c['UNSAT'])
    put('in-budget checked positions without a verified receipt', 'positions',
        sum(r['relation'] == 'no verified record' for r in I.values()), 'I26-02: relation no verified record')
    as9 = defaultdict(set)
    for p in P:
        if p['in_312'] == 'False':
            as9[p['label'].split()[0]].add(p['digest'])
    put('AS9 inputs outside the 312', 'inputs', len(as9['SAT'] | as9['UNSAT']),
        'I26-01: distinct digests not in the 312, by AS9 label', len(as9['SAT']), len(as9['UNSAT']))
    # mixed outcomes (I26-01 positions of the timed originals)
    by = defaultdict(list)
    for p in chk:
        by[p['row_key']].append(p)
    mixed, within, log_only, across, only_fit, single, reps = [], [], [], [], [], [], []
    for i in timed:
        ps = by[i]
        cls = {p['cls'] for p in ps}
        if cls & set(FAIL):
            mixed.append(i)
            cond, logs = defaultdict(set), defaultdict(set)
            for p in ps:
                cond[(p['log'], p['section'], p['arm'])].add(p['cls'] == 'fit')
                logs[p['log']].add(p['cls'] == 'fit')
            if any(len(v) == 2 for v in cond.values()):
                within.append(i)
            elif any(len(v) == 2 for v in logs.values()):
                log_only.append(i)
            else:
                across.append(i)
        else:
            only_fit.append(i)
            if len(ps) == 1:
                single.append(i)
            elif len({(p['log'], p['section'], p['arm']) for p in ps}) == 1:
                reps.append(i)
    how = 'I26-01 positions of the 215 by original; condition = (log, section, arm), a missing arm kept as its own value'
    for den, ids in (('timed originals with mixed outcomes', mixed),
                     ('... fit and failure in one condition (a true repetition)', within),
                     ('... fit and failure in one log, across arms only', log_only),
                     ('... fit and failure only across logs', across),
                     ('timed originals with only in-budget positions', only_fit),
                     ('... with a single observation', single), ('... with three repetitions of one condition', reps)):
        put_ids(den, 'originals', ids, how)
    # classes and receipts: U24-08 qualifying class x I26-02 relation of the selected call
    cls_of = {u['id']: u['qualifying_class'] for u in U}
    selected = {j['id']: j['timing_call'] for j in J if j['timing_category'] == 'within 10 s'}
    rel = {i: I[c]['relation'] for i, c in selected.items()}
    for den, q, r in (('worker digest measured later, same-call receipt', 'worker digest in its witness, measured later',
                       SAME), ('pre-call table and check, same-call receipt', 'pre-call table and check', SAME),
                      ('pre-call table and check, receipt by identical content', 'pre-call table and check', OTHER),
                      ('digest in own row, same-call receipt', 'digest in own row', SAME)):
        put_ids(den, 'originals', [i for i in selected if cls_of[i] == q and rel[i] == r],
                'U24-08 qualifying_class x I26-02 relation at the J26-02 selected call')
    # receipt requirements
    by_id = defaultdict(list)
    for r in I.values():
        by_id[r['id']].append(r)
    r1 = timed
    r2 = [i for i in r1 if any(x['relation'] in (SAME, OTHER) and x['record_label'] == verdict[i] for x in by_id[i])]
    r3 = [i for i in r2 if rel[i] == SAME]
    answer = {'True': 'SAT', 'False': 'UNSAT'}  # exits.csv records the boolean answer (satisfiable)
    clean = [e for e in E if e['state'] == 'clean' and answer.get(e['answer']) == e['verdict']]
    assert len(clean) == 7, 'clean exits whose answer equals the verdict'
    r4 = [i for i in r3 if any(e['position'] == selected[i] for e in clean)]
    r4b = sorted({e['id'] for e in clean if e['position'] in I and I[e['position']]['relation'] in (SAME, OTHER)})
    wrong = sorted({x['id'] for x in I.values() if x['relation'] != 'no verified record' and x['record_label']
                    and x['record_label'] != verdict[x['id']]} |
                   {e['id'] for e in E if e['position'] in sel_pos and e['answer'] and answer[e['answer']] != e['verdict']})
    how = 'I26-02 relations and labels, J26-02 selected calls, B27-03 exits.csv'
    for den, ids in (('R1 at least one in-budget position', r1),
                     ('R2 an own-file verified receipt on an in-budget position', r2),
                     ('R3 a receipt on the selected call', r3), ('R4 a clean exit on the selected call', r4),
                     ("R4' a receipt and a clean exit on any one call", r4b), ('originals lost for a wrong answer', wrong)):
        put_ids(den, 'originals', ids, how)
    # verdict labels per original across the tables
    labels = defaultdict(set)
    for name, rows, key in (('J26-02', J, 'verdict'), ('U24-08', U, 'verdict'),
                            ('I26-02', list(I.values()), 'verdict'), ('I26-01', chk, 'label')):
        for r in rows:
            labels[r['id'] if 'id' in r else r['row_key']].add((name, r[key]))
    disagree = sorted(i for i, s in labels.items() if len({v for _, v in s}) > 1)
    return out, dict(originals=len(labels), disagreeing=disagree)


UNIT_FROM_GROUP = {'mixed outcomes': 'originals', 'classes and receipts': 'originals',
                   'receipt requirements': 'originals'}


def trace():
    b8 = __import__('experiments.claude_b27_08_record', fromlist=['x'])
    record = rows_of('b27-08-record/record.csv')
    re_counts, labels = recount()
    rows = []
    for r in record:
        src = r['source'][len('experiments/results/'):]
        key = json.loads(r['key'])
        key = key[1:] if src.endswith('.csv') else key
        found, v = resolve(src, key)
        given = [r['SAT'] != '', r['UNSAT'] != '']
        rec = dict(total=int(r['total']), SAT=r['SAT'] and int(r['SAT']), UNSAT=r['UNSAT'] and int(r['UNSAT']))
        problems = []
        if not found:
            problems.append('key does not resolve')
        elif [str(v['total']), str(v['SAT']), str(v['UNSAT'])] != [r['total'], r['SAT'], r['UNSAT']]:
            problems.append(f"record {rec} differs from source {v}")
        if given[0] != given[1]:
            problems.append('split half given')
        if all(given) and rec['SAT'] + rec['UNSAT'] != rec['total']:
            problems.append('SAT + UNSAT differs from total')
        unit = UNIT.get(r['denominator']) or UNIT_FROM_GROUP[r['group']]
        rc = re_counts.get(r['denominator'])
        if rc:
            if rc[0] != unit:
                problems.append(f'unit {unit} but recount counts {rc[0]}')
            if rc[1]['total'] != rec['total']:
                problems.append(f"recount total {rc[1]['total']}")
            if all(given) and (rc[1]['SAT'], rc[1]['UNSAT']) != (rec['SAT'], rec['UNSAT']):
                problems.append(f"recount split {rc[1]['SAT']} / {rc[1]['UNSAT']}")
        split_state = ('given' if all(given) and (rec['SAT'] or rec['UNSAT']) else 'given, both zero' if all(given)
                       else 'unavailable (blank)')
        rows.append(dict(group=r['group'], denominator=r['denominator'], unit=unit, total=r['total'], SAT=r['SAT'],
                         UNSAT=r['UNSAT'], split=split_state, source=r['source'], key=r['key'], resolves=found,
                         equals_source=found and not any(p.startswith('record') for p in problems),
                         recount='' if not rc else f"{rc[1]['total']} ({rc[1]['SAT']} / {rc[1]['UNSAT']})",
                         recount_from='' if not rc else rc[2],
                         recount_split_where_record_blank='' if not rc or all(given) or rc[1]['SAT'] == '' else
                         f"{rc[1]['SAT']} / {rc[1]['UNSAT']}",
                         verdict='ok' if not problems else '; '.join(problems)))
    return rows, labels, b8


NUM = re.compile(r"(?<![\w.'-])(\d+(?:\.\d+)?)(?![\w.]|-\d)")
NOT_COUNT = re.compile(r'(?:Dec|Jan) \d+|signal \d+|return code -?\d+|\d+ s\b')
ID = re.compile(r'(?<![\w-])(0\d{4}|[0-9a-f]{16})(?![\w-])')


def prose(rows, ids):
    rec = json.loads(read('b27-08-record/record.json'))
    by_value = defaultdict(set)
    for r in rows:
        for f in ('total', 'SAT', 'UNSAT'):
            if r[f] != '':
                by_value[r[f]].add(r['denominator'])
    items = [(f"limit: {x['limit']}", x['value'], x['denominator']) for x in rec['limits']]
    items += [(f"unsupported: {x['claim']}", x['claim'] + ' | ' + x['why'], '') for x in rec['unsupported']]
    items += [(f"indistinguishable: {x['population']}", ' | '.join([x['population'], x['alternative_a'],
              x['alternative_b'], x['why_not_distinguishable']]), '') for x in rec['indistinguishable']]
    out = []
    by_den = {r['denominator']: r for r in rows}
    sums = {}  # totals of two rows in one group that add up to a number
    for a in rows:
        for b in rows:
            if a['group'] == b['group'] and a['denominator'] < b['denominator']:
                sums.setdefault(str(int(a['total']) + int(b['total'])), f"{a['denominator']} + {b['denominator']}")
    for where, text, den in items:
        for m in ID.finditer(text):
            out.append(dict(where=where, number=m.group(1), kind='original ID',
                            match='an original among the 312' if m.group(1) in ids else 'unverified',
                            rows=''))
        for m in NOT_COUNT.finditer(text):
            out.append(dict(where=where, number=m.group(0), kind='not a count (date, signal, code or seconds)',
                            match='not matched', rows=''))
        stripped = NOT_COUNT.sub(' ', ID.sub(' ', text))
        for m in NUM.finditer(stripped):
            n = m.group(1)
            d = by_den.get(den)
            if d and n in (d['total'], d['SAT'], d['UNSAT']):
                match, cand = 'declared denominator', den
            elif n in by_value:
                match, cand = f'value of {len(by_value[n])} other row(s)', ' | '.join(sorted(by_value[n]))
            elif n in sums:
                match, cand = 'sum of two rows', sums[n]
            else:
                match, cand = 'unverified', ''
            out.append(dict(where=where, number=n, kind='count', match=match, rows=cand))
    return out


CONTROLS = [
    ('swap SAT and UNSAT of R3 in b27-06 summary (123 / 90 -> 90 / 123)', 'b27-06-receipts/summary.json',
     lambda d: d['levels'][2]['kept'].update(SAT=90, UNSAT=123)),
    ('swap the labels of two ledger rows with equal totals and different splits (215 123/92 and 215 blank)',
     'b27-03-ledger/ledger.csv', ('checked originals with a qualifying in-budget call',
                                  'timed originals by checker reading')),
    ('swap the labels of two ledger rows with equal totals and equal splits (312 169/143)', 'b27-03-ledger/ledger.csv',
     ('checked originals', 'input evidence classes of the checked originals')),
    ('swap the labels R1 and R2 in b27-06 summary (both 215 123/92)', 'b27-06-receipts/summary.json',
     lambda d: (d['levels'][0].update(requirement=d['levels'][1]['requirement']),
                d['levels'][1].update(requirement='R1 in-budget position'),
                d['levels'].__setitem__(slice(0, 2), d['levels'][1::-1]))),
    ('swap the verdict labels of a timed SAT and a timed UNSAT original in J26-02 (00003 and the first timed UNSAT)',
     'j26-02-selected-times/originals.csv', 'verdict'),
    ('swap the keys of two record rows (R1 and R3) in record.csv', 'b27-08-record/record.csv', 'key'),
]


def swap_csv(path, col, a, b):
    t = path.read_text()
    rows = list(csv.DictReader(io.StringIO(t)))
    fields = list(rows[0].keys())
    ia = next(i for i, r in enumerate(rows) if a(r))
    ib = next(i for i, r in enumerate(rows) if b(r))
    rows[ia][col], rows[ib][col] = rows[ib][col], rows[ia][col]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator='\r\n' if '\r\n' in t else '\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue())


def run(silent=False):
    rows, labels, _ = trace()
    ids = {r['id'] for r in rows_of('j26-02-selected-times/originals.csv')}
    pr = prose(rows, ids)
    bad = [r for r in rows if r['verdict'] != 'ok']
    return rows, labels, pr, bad


def controls():
    global R
    base = R
    res = []
    for label, rel, edit in CONTROLS:
        tmp = Path(tempfile.mkdtemp(prefix='c27-03-'))
        try:
            for s in SOURCES:
                (tmp / s).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(base / s, tmp / s)
            p = tmp / rel
            if callable(edit):
                d = json.loads(p.read_text())
                edit(d)
                p.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')
            elif isinstance(edit, tuple):
                a, b = edit
                swap_csv(p, 'denominator', lambda r: r['denominator'] == a, lambda r: r['denominator'] == b)
            elif edit == 'verdict':
                J = list(csv.DictReader(io.StringIO(p.read_text())))
                u = next(j['id'] for j in J if j['verdict'] == 'UNSAT' and j['timing_category'] == 'within 10 s')
                swap_csv(p, 'verdict', lambda r: r['id'] == '00003', lambda r, u=u: r['id'] == u)
            elif edit == 'key':
                swap_csv(p, 'key', lambda r: r['denominator'].startswith('R1 '),
                         lambda r: r['denominator'].startswith('R3 '))
            R = tmp
            try:
                rows, labels, _, bad = run()
            except AssertionError as e:
                rows, labels, bad = [], dict(disagreeing=[]), [dict(denominator='(recount)', verdict=str(e))]
            finally:
                R = base
            res.append(dict(control=label, detected=bool(bad or labels['disagreeing']),
                            rows_flagged=[f"{b['denominator']}: {b['verdict']}" for b in bad],
                            verdict_label_disagreements=labels['disagreeing']))
        finally:
            shutil.rmtree(tmp)
    return res


def main():
    for p, h in MODULES.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    missing = [s for s in SOURCES if not (R / s).is_file()]
    if missing:
        print('missing source files:', ', '.join(missing))
        return 2
    rows, labels, pr, bad = run()
    ctl = controls()
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with (OUT / 'rows.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    with (OUT / 'prose.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['where', 'number', 'kind', 'match', 'rows'], lineterminator='\n')
        w.writeheader()
        w.writerows(pr)
    same = defaultdict(list)  # rows that a label swap cannot tell apart by value
    for r in rows:
        same[(r['unit'], r['total'], r['SAT'], r['UNSAT'])].append(r['denominator'])
    kinds = Counter(p['match'] if not p['match'].startswith('value of') else 'value of other row(s)' for p in pr)
    summ = dict(task='C27-03', rows=len(rows), resolve=sum(r['resolves'] for r in rows),
                equal_source=sum(bool(r['equals_source']) for r in rows),
                recounted=sum(bool(r['recount']) for r in rows), not_recounted=[r['denominator'] for r in rows
                                                                               if not r['recount']],
                split=dict(Counter(r['split'] for r in rows)), units=dict(Counter(r['unit'] for r in rows)),
                problems=[f"{b['denominator']}: {b['verdict']}" for b in bad], verdict_labels=labels,
                value_identical_rows=[sorted(v) for v in same.values() if len(v) > 1],
                prose_numbers=len(pr), prose_matches=dict(kinds),
                prose_unverified=[f"{p['where']}: {p['number']}" for p in pr if p['match'] == 'unverified'])
    (OUT / 'summary.json').write_text(json.dumps(summ, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='C27-03', controls=ctl), indent=1, sort_keys=True) + '\n')
    for r in rows:
        print(f"{r['total']:>4} {r['SAT']:>4} {r['UNSAT']:>4} {r['unit']:<18} {r['split']:<20} "
              f"rc {r['recount'] or '-':<16} {r['verdict'][:60]} | {r['denominator'][:55]}")
    print({k: v for k, v in summ.items() if k not in ('not_recounted', 'prose_unverified')})
    print('not recounted:', summ['not_recounted'])
    print('prose unverified:', summ['prose_unverified'])
    for c in ctl:
        print('control:', c['detected'], '|', c['control'], '|', c['rows_flagged'][:3], c['verdict_label_disagreements'][:4])
    return 1 if bad or labels['disagreeing'] else 0


if __name__ == '__main__':
    sys.exit(main())
