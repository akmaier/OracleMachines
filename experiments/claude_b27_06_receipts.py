"""B27-06: how the 312 checked originals of this archive fall away as receipt requirements tighten.
Consecutive requirements, each on top of the previous one:
  R1  at least one in-budget (fit) position on the original
  R2  ... an in-budget position with a verified receipt for its own files (I26-02 'selected files': the same call or
      another call with identical bytes) whose recorded answer equals the verdict
  R3  ... the selected call (F25-08 / J26-02) has a receipt from that same call
  R4  ... the selected call also has a clean exit bound to it (return code 0, no signal, final event certified on the
      row's digest, answer = verdict)
For every original lost between consecutive requirements the reason is recorded, keeping missing evidence apart from a
wrong answer: missing (no position / no verified record / no exit record), other call (receipt by identical content
only), different files, not clean (exit killed), or wrong answer (a verified record or exit whose answer contradicts the
verdict). An alternative R4' asks for a receipt and a clean exit on any one in-budget call, not only the selected one.
Controls on in-memory copies: a positive control (a clean bound exit added on one selected call), negative controls
(its receipt removed; a killed exit), and wrong-answer controls (a verified record and an exit answer contradicting the
verdict) that must be reported as wrong answers, not as missing evidence.
Sources (pinned, no history): I26-01 positions.csv, I26-02 positions.csv, J26-02 originals.csv, B27-03 exits.csv.
Outputs: experiments/results/b27-06-receipts/{originals.csv, summary.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_b27_06_receipts
Written by Opus (Claude Opus 5.5) for todo.md task B27-06.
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
OUT = R / 'b27-06-receipts'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'b27-03-ledger/exits.csv': '5635b984db9feb43459f6e94de81b4892ace8ec7b3026d53bd74f54cc75a21d5'}
SAME = 'verified, selected files, selected call'
OWN_FILES = (SAME, 'verified, selected files, another call with identical bytes')
LEVELS = ('R0 checked original', 'R1 in-budget position', 'R2 verified receipt on an in-budget position',
          'R3 receipt on the selected call', 'R4 clean exit on the selected call')


def load():
    d = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        assert sha256(b).hexdigest() == h, p
        d[p.split('/')[0]] = list(csv.DictReader(io.StringIO(b.decode())))
    return d


def exit_state(x, verdict):
    """(ok, reason) for one exit record against the verdict."""
    if x is None:
        return False, 'missing: no exit record'
    if x['state'] != 'clean':
        return False, f"not clean: {x['state']}"
    if x['answer'] != str(verdict == 'SAT'):
        return False, 'wrong answer: exit answer contradicts the verdict'
    if x['bound'] != 'True':
        return False, 'not bound: ' + x['why']
    return True, ''


def evaluate(d):
    fit = defaultdict(list)
    for p in d['i26-01-log-sections']:
        if p['cls'] == 'fit':
            fit[p['digest']].append(p['position'])
    rel = {r['position']: r for r in d['i26-02-verified-vs-selected']}
    ex = {x['position']: x for x in d['b27-03-ledger']}
    rows = []
    for o in sorted(d['j26-02-selected-times'], key=lambda r: r['id']):
        h, v, sel = o['source'], o['verdict'], o['timing_call']
        ps = fit.get(h, [])
        level, lost = 0, ''
        own = [a for a in ps if rel[a]['relation'] in OWN_FILES]
        wrong = [a for a in own if rel[a]['record_label'] != v]
        good = [a for a in own if rel[a]['record_label'] == v]
        if not ps:
            lost = 'missing: no in-budget position'
        else:
            level = 1
            if not good:
                kinds = Counter(rel[a]['relation'] for a in ps)
                lost = ('wrong answer: verified record contradicts the verdict' if wrong else
                        'different files only' if kinds.get('verified, different files') else
                        'missing: no verified record')
            else:
                level = 2
                if not sel or sel not in rel or rel[sel]['relation'] != SAME or rel[sel]['record_label'] != v:
                    r = rel.get(sel, {}).get('relation', '')
                    lost = ('wrong answer: verified record contradicts the verdict'
                            if r == SAME and rel[sel]['record_label'] != v else
                            'other call: receipt by identical content only' if r in OWN_FILES else
                            'missing: no receipt on the selected call')
                else:
                    level = 3
                    ok, why = exit_state(ex.get(sel), v)
                    if ok:
                        level = 4
                    else:
                        lost = why
        # R4': a receipt for the call's own files and a clean bound exit on one and the same in-budget call
        any_call = [a for a in good if exit_state(ex.get(a), v)[0]]
        clean_elsewhere = [a for a in ps if exit_state(ex.get(a), v)[0] and a not in good]
        rows.append(dict(id=o['id'], verdict=v, source=h, selected=sel, fit_positions=len(ps),
                         own_file_receipts=len(own), selected_relation=rel[sel]['relation'] if sel in rel else '',
                         selected_exit=ex[sel]['state'] if sel in ex else '', level=level, reached=LEVELS[level],
                         lost_next=lost, receipt_and_clean_exit_on_one_call=len(any_call),
                         clean_exit_without_receipt=len(clean_elsewhere)))
    return rows


def split(xs):
    c = Counter(x['verdict'] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def summarize(rows):
    steps = []
    for k in range(1, len(LEVELS)):
        kept = [r for r in rows if r['level'] >= k]
        lost = [r for r in rows if r['level'] == k - 1]
        reasons = defaultdict(list)
        for r in lost:
            reasons[r['lost_next']].append(r)
        steps.append(dict(requirement=LEVELS[k], kept=split(kept), lost=split(lost),
                          lost_by_reason={x: dict(split(v), ids=sorted(r['id'] for r in v) if len(v) <= 20 else
                                                  f'{len(v)} ids, see originals.csv') for x, v in sorted(reasons.items())}))
    alt = [r for r in rows if r['receipt_and_clean_exit_on_one_call']]
    return dict(levels=steps, start=split(rows),
                alternative_R4_any_one_call=dict(split(alt), ids=sorted(r['id'] for r in alt)),
                originals_with_a_clean_exit_on_a_call_without_receipt=dict(
                    split([r for r in rows if r['clean_exit_without_receipt']]),
                    ids=sorted(r['id'] for r in rows if r['clean_exit_without_receipt'])),
                wrong_answers=split([r for r in rows if r['lost_next'].startswith('wrong answer')]))


def controls(d, rows):
    by = {r['id']: r for r in rows}
    j = {r['id']: r for r in d['j26-02-selected-times']}
    target = '00003'
    sel = j[target]['timing_call']
    out = {}

    def case(name, edit, expect):
        c = copy.deepcopy(d)
        edit(c)
        r = {x['id']: x for x in evaluate(c)}[target]
        others = sum(x['level'] != by[x['id']]['level'] for x in evaluate(c) if x['id'] != target)
        out[name] = dict(id=target, reached=r['reached'], lost_next=r['lost_next'], expected=expect,
                         ok=(r['reached'], r['lost_next'].split(':')[0]) == expect, other_originals_changed=others)

    def add_exit(state='clean', answer='True'):
        def e(c):
            c['b27-03-ledger'].append(dict(position=sel, state=state, answer=answer,
                                           bound='True' if state == 'clean' and answer == 'True' else 'False',
                                           why='' if state == 'clean' and answer == 'True' else 'control'))
        return e

    def set_rel(field, value):
        def e(c):
            next(r for r in c['i26-02-verified-vs-selected'] if r['position'] == sel)[field] = value
        return e
    case('unchanged', lambda c: None, (LEVELS[3], 'missing'))
    case('positive: a clean bound exit added on the selected call', add_exit(), (LEVELS[4], ''))
    case('negative: the clean exit added, but the receipt removed (no verified record)',
         lambda c: (add_exit()(c), set_rel('relation', 'no verified record')(c)), (LEVELS[1], 'missing'))
    case('negative: the receipt only by identical content', set_rel(
        'relation', 'verified, selected files, another call with identical bytes'), (LEVELS[2], 'other call'))
    case('negative: a killed exit added on the selected call', add_exit(state='killed, no final event'),
         (LEVELS[3], 'not clean'))
    case('wrong answer: the verified record says UNSAT', set_rel('record_label', 'UNSAT'),
         (LEVELS[1], 'wrong answer'))
    case('wrong answer: a clean exit answering UNSAT', add_exit(answer='False'), (LEVELS[3], 'wrong answer'))
    return out


def main(argv=None):
    d = load()
    rows = evaluate(d)
    assert len(rows) == 312
    s = summarize(rows)
    ctl = controls(d, rows)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'originals.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (OUT / 'summary.json').write_text(json.dumps(dict(task='B27-06', pins=PINS, **s), indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='B27-06', controls=ctl), indent=1, sort_keys=True) + '\n')
    print('start', s['start'])
    for st in s['levels']:
        print(st['requirement'], 'kept', st['kept'], 'lost', st['lost'])
        for k, v in st['lost_by_reason'].items():
            print('   ', k, v)
    print("R4' any one call:", s['alternative_R4_any_one_call'])
    print('clean exit on a call without receipt:', s['originals_with_a_clean_exit_on_a_call_without_receipt'])
    print('wrong answers:', s['wrong_answers'])
    for k, v in ctl.items():
        print(('ok ' if v['ok'] else 'BAD'), k, '|', v['reached'], '|', v['lost_next'], '| others', v['other_originals_changed'])
    return 0 if all(v['ok'] and not v['other_originals_changed'] for v in ctl.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
