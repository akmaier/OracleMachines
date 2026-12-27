"""D27-03: the granularity of joins on the exit records.
All 38 exit positions are read from the raw K20-20 log (experiments/results/k20-20-exit-records/runs.jsonl, one
line per call). Each is given a digest (its id through the U24-08 archive table), its arm, its line (0-based index in
its log) and its log, and classified from the raw exit fields: clean (return code 0, final event certified for the
row's input digest with the answer of the U24-08 verdict), in budget (the position is one of the 282 related by
I26-02), and receipt scope (inside the 282, or unknown outside them).
The selected calls are J26-02's timing_call positions (215); their digest, arm, line and log come from I26-01, and
their receipt relation from I26-02 (213 with a receipt from the same call).
Each join key (digest, arm, line, their pairs, digest+arm+line, log+line, full position) is applied independently to
every exit and counts the exits it pairs with a selected call, with a selected call that has a same-call receipt,
and with any verified position. Only the full position identifies a call.
Controls on in-memory copies: an exit moved onto a selected call with a same-call receipt (same-call positive), onto
a selected call without one, onto the same line of a wrong log, onto a wrong line of the right log, and its arm
changed.
The derived exit tables of B27-03 and C27-06 are reconciled with the raw log; they are not used for the joins.
Outputs: experiments/results/d27-03-joins/{exits.csv, joins.csv, summary.json, controls.json}
Run from the repository root:  python3 -B -m experiments.claude_d27_03_joins     (reads committed tables, seconds)
Written by Opus (Claude Opus 5.5) for todo.md task D27-03.
"""
import csv
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys

R = Path('experiments/results')
OUT = R / 'd27-03-joins'
RAW = 'k20-20-exit-records/runs.jsonl'
PINS = {RAW: None, 'u24-08-archive-table/archive_table.csv': None, 'i26-01-log-sections/positions.csv': None,
        'j26-02-selected-times/originals.csv': None, 'i26-02-verified-vs-selected/positions.csv': None,
        'b27-03-ledger/exits.csv': None, 'c27-06-scope/exits.csv': None}
SAME = 'verified, selected files, selected call'
KEYS = {  # name: fields of a call
    'digest': ('digest',),
    'arm': ('arm',),
    'line': ('line',),
    'digest+arm': ('digest', 'arm'),
    'digest+line': ('digest', 'line'),
    'arm+line': ('arm', 'line'),
    'digest+arm+line': ('digest', 'arm', 'line'),
    'log+line (full position)': ('log', 'line'),
    'log+line+digest (full position, input checked)': ('log', 'line', 'digest'),
}


def table(rel):
    return list(csv.DictReader(io.StringIO((R / rel).read_text())))


def load():
    u24 = {r['id']: r for r in table('u24-08-archive-table/archive_table.csv')}
    i26 = {r['position']: r for r in table('i26-01-log-sections/positions.csv')}
    j26 = table('j26-02-selected-times/originals.csv')
    rel = {r['position']: r for r in table('i26-02-verified-vs-selected/positions.csv')}
    assert len(u24) == 312 and len(i26) == 480 and len(j26) == 312 and len(rel) == 282

    def call(position, digest, arm):
        p = i26[position]
        return dict(position=position, log=p['log'], line=int(p['index']), digest=digest, arm=arm)

    selected = {}
    for j in j26:
        if j['timing_call']:
            p = i26[j['timing_call']]
            assert p['digest'] == j['source'] == u24[j['id']]['source']
            c = call(j['timing_call'], p['digest'], p['arm'])
            c.update(id=j['id'], relation=rel[c['position']]['relation'] if c['position'] in rel else '')
            selected[c['position']] = c
    assert len(selected) == 215 and sum(c['relation'] == SAME for c in selected.values()) == 213
    verified = {p for p, r in rel.items() if r['relation'].startswith('verified')}
    assert len(verified) == 252
    exits = []
    for n, line in enumerate((R / RAW).read_text().splitlines(), 1):
        d = json.loads(line)
        pos = f'{RAW} line {n} $'
        a = u24[d['id']]
        x, ev = d['exit'], d['exit'].get('last_event') or {}
        answer = '' if ev.get('answer') is None else 'SAT' if ev['answer'] else 'UNSAT'
        clean = (x['returncode'] == 0 and ev.get('final') == 'certified' and ev.get('sha256') == a['source']
                 and answer == a['verdict'])
        c = call(pos, a['source'], d['arm'])
        assert i26[pos]['digest'] == a['source'] and i26[pos]['arm'] == d['arm'] and c['line'] == n - 1
        c.update(id=d['id'], verdict=a['verdict'], returncode=x['returncode'], final=ev.get('final') or '',
                 answer=answer, clean=clean, fits_10s=d.get('fits_10s'), total_cpu=d.get('total_cpu'),
                 in_282=pos in rel, receipt=(rel[pos]['relation'] if pos in rel else 'unknown (outside the 282)'))
        exits.append(c)
    assert len(exits) == 38
    return u24, i26, selected, verified, rel, exits


def kv(c, fields):
    return tuple(c[f] for f in fields)


def joins(exits, selected, verified_calls):
    """For every key: per exit, the selected calls / same-call-receipt calls / verified calls it pairs with."""
    out = {}
    for name, fields in KEYS.items():
        sel, r3, ver = Counter(), Counter(), Counter()
        for c in selected.values():
            sel[kv(c, fields)] += 1
            if c['relation'] == SAME:
                r3[kv(c, fields)] += 1
        for c in verified_calls:
            ver[kv(c, fields)] += 1
        out[name] = [dict(position=e['position'], selected=sel[kv(e, fields)], same_call_receipt=r3[kv(e, fields)],
                          verified=ver[kv(e, fields)]) for e in exits]
    return out


GROUPS = {
    'clean, in budget (in the 282)': lambda e: e['clean'] and e['in_282'],
    'clean, over budget (outside the 282)': lambda e: e['clean'] and not e['in_282'],
    'all clean': lambda e: e['clean'],
    'all 38': lambda e: True,
}


def tabulate(exits, jn):
    rows = []
    for name in KEYS:
        by = {j['position']: j for j in jn[name]}
        for g, f in GROUPS.items():
            es = [e for e in exits if f(e)]
            rows.append(dict(key=name, group=g, exits=len(es),
                             paired_with_a_selected_call=sum(by[e['position']]['selected'] > 0 for e in es),
                             paired_with_a_same_call_receipt=sum(by[e['position']]['same_call_receipt'] > 0
                                                                 for e in es),
                             paired_with_a_verified_position=sum(by[e['position']]['verified'] > 0 for e in es),
                             pairs_with_selected_calls=sum(by[e['position']]['selected'] for e in es)))
    return rows


def joint(exits, jn, key):
    by = {j['position']: j for j in jn[key]}
    return sorted(e['id'] for e in exits if e['clean'] and by[e['position']]['same_call_receipt'])


def controls(exits, selected, verified_calls, rel):
    base = {e['position']: e for e in exits}
    sel_by_id = {c['id']: c for c in selected.values()}
    out = []

    def run(name, eid, change, expect):
        es = [dict(e) for e in exits]
        t = next(e for e in es if e['id'] == eid and e['clean'])
        t.update(change(t))
        jn = joins(es, selected, verified_calls)
        got = {k: joint(es, jn, k) for k in KEYS}
        ok = all(got[k] == v for k, v in expect.items())
        out.append(dict(control=name, exit=t['id'], moved_to=dict(log=t['log'], line=t['line'], arm=t['arm']),
                        joint_by_key=got, expected=expect, as_expected=ok))

    s = sel_by_id['02583']  # selected: D17-02 line 10, same-call receipt; its clean exit is K20-20 line 10
    assert s['relation'] == SAME and s['line'] == 9
    full = 'log+line (full position)'
    checked = 'log+line+digest (full position, input checked)'
    five = ['02583', '02807', '02871', '02895', '02903']
    run('same call: 02583 exit moved onto its selected call', '02583',
        lambda t: dict(log=s['log'], line=s['line'], position=s['position']),
        {full: ['02583'], checked: ['02583'], 'digest+arm+line': ['02583', '02871', '02895'], 'digest': five})
    o = sel_by_id['02582']  # selected S19-02 line 6, receipt only by identical content from another call
    assert o['relation'] != SAME
    run('selected call without a same-call receipt: 02582 exit moved onto S19-02 line 6', '02582',
        lambda t: dict(log=o['log'], line=o['line'], position=o['position']),
        {full: [], checked: [], 'digest': five})
    wrong = 'd17-01-ag1-repeats/runs.jsonl'
    assert wrong != s['log']
    # D17-01 line 10 is the selected call of another original (02807, same-call receipt): the position alone credits
    # it to 02583; the position with the input digest does not
    assert selected[f'{wrong} line 10 $']['id'] == '02807'
    run('wrong log, same line: 02583 exit moved to D17-01 line 10 (02807\'s selected call)', '02583',
        lambda t: dict(log=wrong, line=s['line'], position=f'{wrong} line 10 $'),
        {full: ['02583'], checked: [], 'digest+arm+line': ['02583', '02871', '02895']})
    run('right log, wrong line: 02583 exit moved to D17-02 line 11', '02583',
        lambda t: dict(log=s['log'], line=s['line'] + 1, position=f"{s['log']} line 11 $"),
        {full: [], checked: [], 'digest+arm+line': ['02871', '02895'], 'digest+arm': five})
    run('same call, arm changed: 02583 exit moved onto its selected call as arm v7k23', '02583',
        lambda t: dict(log=s['log'], line=s['line'], position=s['position'], arm='v7k23'),
        {full: ['02583'], checked: ['02583'], 'digest+arm+line': ['02871', '02895'], 'digest': five})
    return out


def reconcile(exits):
    b = {r['position']: r for r in table('b27-03-ledger/exits.csv')}
    c = {r['position']: r for r in table('c27-06-scope/exits.csv')}
    pos = [e['position'] for e in exits]
    return dict(
        positions_equal=sorted(b) == sorted(c) == sorted(pos),
        ids_equal=all(b[e['position']]['id'] == c[e['position']]['id'] == e['id'] for e in exits),
        clean_equal=all((b[e['position']]['state'] == 'clean') == (c[e['position']]['state'] == 'clean') == e['clean']
                        for e in exits),
        in_282_equal=all((b[e['position']]['in_budget_checked'] == 'True') == (c[e['position']]['in_282'] == 'True')
                         == e['in_282'] for e in exits),
        selected_equal=all((c[e['position']]['selected'] == 'True') is False for e in exits))


def write_csv(path, rows):
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(b.getvalue())


def main():
    pins = {k: sha256((R / k).read_bytes()).hexdigest() for k in PINS}
    u24, i26, selected, verified, rel, exits = load()
    verified_calls = [dict(position=p, log=i26[p]['log'], line=int(i26[p]['index']), digest=i26[p]['digest'],
                           arm=i26[p]['arm']) for p in sorted(verified)]
    jn = joins(exits, selected, verified_calls)
    rows = tabulate(exits, jn)
    full = 'log+line (full position)'
    clean_in = sorted(e['id'] for e in exits if e['clean'] and e['in_282'])
    clean_over = sorted(e['id'] for e in exits if e['clean'] and not e['in_282'])
    sel_ids = {c['id']: c for c in selected.values()}
    per_exit = []
    for e in exits:
        s = sel_ids.get(e['id'])
        row = dict(position=e['position'], id=e['id'], verdict=e['verdict'], arm=e['arm'], line=e['line'],
                   returncode=e['returncode'], final=e['final'], answer=e['answer'], clean=e['clean'],
                   fits_10s=e['fits_10s'], total_cpu=e['total_cpu'], in_282=e['in_282'], receipt=e['receipt'],
                   selected_call=s['position'] if s else '', selected_arm=s['arm'] if s else '',
                   selected_line=s['line'] if s else '', selected_relation=s['relation'] if s else '')
        for k in KEYS:
            j = next(x for x in jn[k] if x['position'] == e['position'])
            row[f'{k}: selected / same-call receipt'] = f"{j['selected']} / {j['same_call_receipt']}"
        per_exit.append(row)
    rec = reconcile(exits)
    ctl = controls(exits, selected, verified_calls, rel)
    summary = dict(
        task='D27-03', pins=pins,
        exits=len(exits), clean=len([e for e in exits if e['clean']]), clean_in_budget=clean_in,
        clean_over_budget=clean_over,
        in_282=sum(e['in_282'] for e in exits), outside_282_receipt_unknown=sum(not e['in_282'] for e in exits),
        outside_282_by_state=dict(Counter('clean' if e['clean'] else f"returncode {e['returncode']}, final "
                                          f"{e['final'] or 'none'}" for e in exits if not e['in_282'])),
        selected_calls=len(selected), selected_with_same_call_receipt=sum(c['relation'] == SAME
                                                                          for c in selected.values()),
        joint_clean_exit_and_same_call_receipt_by_key={k: joint(exits, jn, k) for k in KEYS},
        exits_on_a_selected_call_by_full_position=sum(
            next(x for x in jn[full] if x['position'] == e['position'])['selected'] > 0 for e in exits),
        reconciliation_with_b27_03_and_c27_06=rec,
        controls_as_expected=sum(c['as_expected'] for c in ctl), controls=len(ctl))
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / 'exits.csv', per_exit)
    write_csv(OUT / 'joins.csv', rows)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='D27-03', controls=ctl), indent=1, sort_keys=True) + '\n')
    for r in rows:
        if r['group'] != 'all 38':
            print(f"{r['key']:26} {r['group']:38} n={r['exits']:2} selected={r['paired_with_a_selected_call']:2} "
                  f"same-call receipt={r['paired_with_a_same_call_receipt']:2} "
                  f"verified={r['paired_with_a_verified_position']:2}")
    print(json.dumps({k: v for k, v in summary.items() if k != 'pins'}, indent=1))
    for c in ctl:
        print('OK ' if c['as_expected'] else 'BAD', c['control'], c['joint_by_key'][full], c['joint_by_key']['digest+arm+line'])
    ok = (all(rec.values()) and all(c['as_expected'] for c in ctl) and not summary[
        'joint_clean_exit_and_same_call_receipt_by_key'][full] and not summary[
        'joint_clean_exit_and_same_call_receipt_by_key']['log+line+digest (full position, input checked)'] and len(clean_in) == 5 and len(clean_over) == 2)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
