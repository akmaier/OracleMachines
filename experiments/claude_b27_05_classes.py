"""B27-05: reconcile the historical evidence classes of the 215 timed originals with their receipts, keeping input
identity (how the input digest of a call is established) apart from output authentication (whether the call's model or
certificate files are verified).
Input identity: U24-08 qualifying_class (the qualifying call) and strongest_class (the strongest record over all
records of the digest), each with its first record; U24-05 per_input as the independent second reading.
Output authentication: the receipt of the selected call (I26-07 coverage.csv `check`) and the I26-02 relation and
verified record of the selected position and of the first qualifying record.
Reported, each by verdict: qualifying class x receipt (199 / 10 / 6 against 213 / 2); whether the qualifying record is
the selected call; where the strongest record lies (the selected call's row, another call, or a record that is not a
call row) and its class against the qualifying class.
Controls: same-verdict exchanges (class totals per verdict unchanged) of a qualifying class, an all-records class and
a receipt label, each in a copy of the tables; a totals-only comparison misses each, the identity checks catch each.
Outputs: experiments/results/b27-05-classes/{originals.csv, summary.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_b27_05_classes
Written by Opus (Claude Opus 5.5) for todo.md task B27-05.
"""
from collections import Counter, defaultdict
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'b27-05-classes'
PINS = {'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'u24-05-two-summaries/summaries.json': 'fac3e90be0749ce52ae0b1610b75a349627db88d047b5a018885f0675227e38b',
        'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'i26-07-corrected-tables/coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69'}
RECEIPT = {'receipt from the same call': 'verified, selected files, selected call',
           'receipt by content (another call, equal bytes)':
           'verified, selected files, another call with identical bytes'}


def load():
    d = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        assert sha256(b).hexdigest() == h, p
        d[p.split('/')[0]] = json.loads(b) if p.endswith('.json') else list(csv.DictReader(io.StringIO(b.decode())))
    return d


def locate(record, positions):
    """The position a record string points into: the longest position followed by the end, '.', or ' ['."""
    rec = record.split(' [')[0]
    best = ''
    for p in positions:
        if rec.startswith(p) and (len(rec) == len(p) or rec[len(p)] == '.') and len(p) > len(best):
            best = p
    return best


def reconcile(d):
    """Per timed original: identity and authentication side by side; findings if the sources disagree."""
    pos = {p['position']: p for p in d['i26-01-log-sections']}
    i2 = {r['position']: r for r in d['i26-02-verified-vs-selected']}
    j2 = {r['source']: r for r in d['j26-02-selected-times']}
    cov = {r['source']: r for r in d['i26-07-corrected-tables']}
    u5 = {r['source']: r for r in d['u24-05-two-summaries']['per_input']}
    rows, findings = [], []
    for a in d['u24-08-archive-table']:
        if a['timed'] != 'True':
            continue
        h, sel = a['source'], j2[a['source']]['timing_call']
        q_at = locate(a['first_qualifying_record'], pos)
        s_at = locate(a['first_strongest_record'], pos)
        receipt = cov[h]['check']
        rel_sel = i2[sel]['relation']
        if RECEIPT.get(receipt) != rel_sel:
            findings.append(f"{a['id']}: I26-07 receipt {receipt!r} but I26-02 relation of the selected position "
                            f"{rel_sel!r}")
        u = u5.get(h)
        if u is None:
            findings.append(f"{a['id']}: absent from U24-05 per_input")
        else:
            if u['qualifying'] != a['qualifying_class']:
                findings.append(f"{a['id']}: U24-08 qualifying class {a['qualifying_class']!r} but U24-05 "
                                f"{u['qualifying']!r}")
            if u['all_records'] != a['strongest_class']:
                findings.append(f"{a['id']}: U24-08 strongest class {a['strongest_class']!r} but U24-05 "
                                f"{u['all_records']!r}")
            if u['verdict'] != a['verdict']:
                findings.append(f"{a['id']}: verdicts differ")
        if not sel or pos[sel]['digest'] != h or (q_at and pos[q_at]['digest'] != h):
            findings.append(f"{a['id']}: a record is not on the original's digest")
        where = ('the selected call' if s_at == sel else
                 'another call on the digest' if s_at and pos[s_at]['digest'] == h else
                 'not a call row of the 480')
        rows.append(dict(
            id=a['id'], verdict=a['verdict'], source=h, selected=sel,
            qualifying_class=a['qualifying_class'], qualifying_records=a['qualifying_records'],
            first_qualifying_record=a['first_qualifying_record'], qualifying_position=q_at,
            qualifying_is_selected=q_at == sel,
            qualifying_relation=i2[q_at]['relation'] if q_at in i2 else '',
            strongest_class=a['strongest_class'], strongest_records=a['strongest_records'],
            first_strongest_record=a['first_strongest_record'], strongest_position=s_at, strongest_where=where,
            receipt=receipt, selected_relation=rel_sel, selected_verified_record=i2[sel]['verified_record'],
            selected_record_verifier=i2[sel]['record_verifier'], reading=a['timing']))
    return rows, findings


def split(xs):
    c = Counter(x['verdict'] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def tab(xs, *keys):
    g = defaultdict(list)
    for x in xs:
        g[' | '.join(str(x[k]) for k in keys)].append(x)
    return {k: split(v) for k, v in sorted(g.items())}


def class_totals(d):
    """The per-verdict class totals a totals-only comparison would use."""
    a = [r for r in d['u24-08-archive-table'] if r['timed'] == 'True']
    cov = [r for r in d['i26-07-corrected-tables'] if r['timing_call']]
    return dict(qualifying=tab(a, 'qualifying_class', 'verdict'), strongest=tab(a, 'strongest_class', 'verdict'),
                receipt=tab(cov, 'check', 'verdict'))


def controls(d, rows):
    base = class_totals(d)
    out = {}

    def case(name, edit, ids):
        c = copy.deepcopy(d)
        edit(c)
        _, f = reconcile(c)
        out[name] = dict(exchanged=ids, totals_unchanged=class_totals(c) == base, findings=len(f),
                         first_findings=f[:4], detected=bool(f))

    def swap(table, key, field, a_id, b_id):
        def e(c):
            t = {r['id']: r for r in c[table]}
            t[a_id][field], t[b_id][field] = t[b_id][field], t[a_id][field]
        return e

    by = {r['id']: r for r in rows}

    def pick(field, verdict, first):
        a = by[first]
        b = next(r for r in rows if r['verdict'] == verdict and r[field] != a[field] and r['id'] != first)
        return first, b['id']

    out['unchanged'] = dict(findings=len(reconcile(d)[1]), detected=bool(reconcile(d)[1]), totals_unchanged=True)
    a, b = pick('qualifying_class', 'SAT', '02401')
    case(f'qualifying class exchanged between two SAT originals ({a}, {b})',
         swap('u24-08-archive-table', 'id', 'qualifying_class', a, b), [a, b])
    a, b = pick('qualifying_class', 'UNSAT', '02774')
    case(f'qualifying class exchanged between two UNSAT originals ({a}, {b})',
         swap('u24-08-archive-table', 'id', 'qualifying_class', a, b), [a, b])
    a, b = pick('strongest_class', 'UNSAT', '02582')
    case(f'all-records (strongest) class exchanged between two UNSAT originals ({a}, {b})',
         swap('u24-08-archive-table', 'id', 'strongest_class', a, b), [a, b])
    a, b = pick('receipt', 'UNSAT', '02582')
    case(f'receipt label exchanged between two UNSAT originals ({a}, {b})',
         swap('i26-07-corrected-tables', 'id', 'check', a, b), [a, b])
    return out


def main(argv=None):
    d = load()
    rows, findings = reconcile(d)
    assert not findings, findings[:3]
    assert len(rows) == 215
    q = tab(rows, 'qualifying_class')
    assert [v['total'] for v in q.values()] == [6, 10, 199], q
    assert [v['total'] for v in tab(rows, 'receipt').values()] == [2, 213]
    summary = dict(
        task='B27-05', pins=PINS,
        axes=dict(input_identity='how the input digest of a call is established (U24-08 qualifying_class for the '
                                 'qualifying call; strongest_class over all records of the digest)',
                  output_authentication="whether the call's model or certificate files are verified (I26-07 check; "
                                        'I26-02 relation and verified record)'),
        qualifying=tab(rows, 'qualifying_class'), receipt=tab(rows, 'receipt'),
        qualifying_x_receipt=tab(rows, 'qualifying_class', 'receipt'),
        qualifying_record_is_selected=tab(rows, 'qualifying_is_selected'),
        qualifying_record_not_selected=[{k: r[k] for k in ('id', 'verdict', 'qualifying_class', 'qualifying_records',
                                                           'qualifying_position', 'qualifying_relation', 'selected',
                                                           'selected_relation', 'receipt')}
                                        for r in rows if not r['qualifying_is_selected']],
        strongest_where=tab(rows, 'strongest_where'),
        qualifying_x_strongest=tab(rows, 'qualifying_class', 'strongest_class'),
        qualifying_x_strongest_where=tab(rows, 'qualifying_class', 'strongest_where'),
        receipt_x_strongest=tab(rows, 'receipt', 'strongest_class'),
        verifier_of_selected_record=tab(rows, 'selected_record_verifier'),
        reading_x_qualifying=tab(rows, 'reading', 'qualifying_class'),
        not_the_qualifying_class=[{k: r[k] for k in ('id', 'verdict', 'qualifying_class', 'strongest_class',
                                                     'strongest_where', 'first_strongest_record', 'receipt')}
                                  for r in rows if r['qualifying_class'] != 'worker digest in its witness, measured later'])
    ctl = controls(d, rows)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'originals.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='B27-05', controls=ctl), indent=1, sort_keys=True) + '\n')
    for k in ('qualifying_x_receipt', 'qualifying_record_is_selected', 'strongest_where', 'qualifying_x_strongest',
              'qualifying_x_strongest_where', 'receipt_x_strongest', 'verifier_of_selected_record'):
        print(k)
        for a, v in summary[k].items():
            print(f"   {v['total']:>4} {v['SAT']:>4} {v['UNSAT']:>4}  {a}")
    for r in summary['qualifying_record_not_selected']:
        print(r)
    for k, v in ctl.items():
        print(k, '|', v)
    return 1 if any(not v['detected'] or not v['totals_unchanged'] for k, v in ctl.items() if k != 'unchanged') else 0


if __name__ == '__main__':
    sys.exit(main())
