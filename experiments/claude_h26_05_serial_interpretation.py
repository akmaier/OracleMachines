"""H26-05: do repeated calls change the interpretation of the serial subset?
Inputs (pinned): E25-05 positions.csv (all 282 qualifying positions), the F25-08 companion (215 selected readings:
16 serial, 199 pooled) and H26-04's log_originals.csv (every row of the eight logs, by log and original).
Each qualifying position gets
  kind      pooled (K20-22 'pooled, no exit'), serial ('serial, no exit') or serial with exit ('clean exit', K20-20);
  relation  to its original's selected receipt (F25-08 receipt_run, receipt_call):
              same call      the position's run and tag are the receipt's call (E25-05 exact);
              by content     another call with the same set of role digests (same_run_tag, other_run_bytes);
              different set  verified, another set of role digests (not a match);
              unmatched      no verified record (E25-05 unsupported).
Per original: the kinds among all qualifying positions, among the matched ones and in F25-08's selection (both kinds,
serial only, pooled only); its serial positions by relation; the spread of its serial readings (clock + checker as
printed); and its other rows in the eight logs (over 10 s, failed) from H26-04, split by whether the row's arm is the
selected call's arm (the five logs with arms re-read with F25-02's parser, imported unchanged). Then, per verdict, which originals
remain under each stricter reading: serial required; serial with a receipt from the same call; serial with a recorded
exit; serial with every logged call of the original qualifying; and the same in the selected call's arm only. Two controls on copies of positions.csv: one omitted
match (02401's only matched position) and one duplicate position (02582's selected S19-02 position); the check must
name each. No producer, solver or checker is run and no time is measured.
Outputs: experiments/results/h26-05-serial-interpretation/{originals.csv, positions.csv, interpretation.json}
Run from the repository root: python3 -B -m experiments.claude_h26_05_serial_interpretation
Written by Opus (Claude Opus 5.5) for todo.md task H26-05.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path

from experiments import claude_f25_02_timing_fields as f2

R = Path('experiments/results')
OUT = R / 'h26-05-serial-interpretation'
PINS = {'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'h26-04-union-by-log/log_originals.csv': '56141114765e7dda9161ad93a5fd7a2b19b61abdcda2119e5e55eb822190c89b'}
MODULE = ('experiments/claude_f25_02_timing_fields.py', '4db29e894f65de55174d53e09a1d63fedbfe6f147ddb5f0f89c2971fd649a1f3')
LOGS = {'d17-01-ag1-repeats/runs.jsonl': '42d2751c4419876010ba40c6bfbf8142dc4025fea95602863caed3e7966f09d2',
        'd17-02-budget/runs.jsonl': '57bbeaed7305eabb8d6e7814de7266786ce2ef36dd76d63864f97438e501dd56',
        'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687',
        'r19-02-low-load/runs.jsonl': 'c6d908f0743ae612a2f4445cfdf13b6452f545690b4c5f7efdc5d5a33c0c00e6',
        's19-02-quiet/runs.jsonl': 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4'}
KIND = {'pooled, no exit': 'pooled', 'serial, no exit': 'serial', 'clean exit': 'serial with exit'}
RELATION = {'exact': 'same call', 'same_run_tag': 'by content', 'other_run_bytes': 'by content',
            'different_set': 'different set', 'unsupported': 'unmatched'}
MATCHED = ('same call', 'by content')


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode())))


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def classify(positions, companion):
    """Returns (errors, per-position rows, per-original rows). Errors name duplicate or missing positions."""
    errors = []
    seen = Counter(p['position'] for p in positions)
    for k in sorted(k for k, c in seen.items() if c > 1):
        errors.append(f'positions: {k} appears {seen[k]} times')
    by_pos = {p['position']: p for p in positions}
    selected = {c['source']: c for c in companion}
    for c in companion:
        p = by_pos.get(c['position'])
        if p is None:
            errors.append(f"companion {c['id']}: selected position {c['position']} is not among the positions")
        elif p['source'] != c['source']:
            errors.append(f"companion {c['id']}: selected position {c['position']} belongs to another original")
    rows = []
    for p in positions:
        c = selected.get(p['source'])
        if c is None:
            errors.append(f"positions: {p['position']} ({p['id']}) has no selected reading")
            continue
        rel = RELATION[p['cls']]
        if rel == 'same call':
            assert (p['run'], p['tag']) == (c['receipt_run'], c['receipt_call']), p['position']
        reading = (Decimal(p['final_cpu']) + Decimal(p['checker_cpu'])) if p['final_cpu'] and p['checker_cpu'] else None
        rows.append(dict(position=p['position'], id=p['id'], source=p['source'], verdict=c['verdict'],
                         kind=KIND[p['clock']], relation=rel, e25_class=p['cls'], run=p['run'], tag=p['tag'],
                         receipt_call=f"{c['receipt_run']} {c['receipt_call']}",
                         selected=p['position'] == c['position'], clock_plus_checker='' if reading is None else
                         str(reading)))
    return errors, rows


def originals(rows, companion, others):
    out = []
    for c in sorted(companion, key=lambda c: (c['pooled'], c['id'])):
        mine = [r for r in rows if r['source'] == c['source']]
        kinds_all = {r['kind'] for r in mine}
        kinds_matched = {r['kind'] for r in mine if r['relation'] in MATCHED}
        serial = [r for r in mine if r['kind'] != 'pooled']
        smatched = [r for r in serial if r['relation'] in MATCHED]
        readings = sorted(Decimal(r['clock_plus_checker']) for r in smatched if r['clock_plus_checker'])
        o = others.get(c['source'], {})

        def kinds(ks):
            p, s = 'pooled' in ks, bool(ks - {'pooled'})
            return 'both' if p and s else 'pooled only' if p else 'serial only' if s else 'none'
        out.append(dict(id=c['id'], source=c['source'], verdict=c['verdict'], selected=c['pooled'].split(',')[0],
                        selected_relation='same call' if c['receipt_is_match'] == 'yes' else 'by content',
                        kinds_all_positions=kinds(kinds_all), kinds_matched=kinds(kinds_matched),
                        positions=len(mine), matched=sum(r['relation'] in MATCHED for r in mine),
                        serial_same_call=sum(r['relation'] == 'same call' for r in serial),
                        serial_by_content=sum(r['relation'] == 'by content' for r in serial),
                        serial_different_set=sum(r['relation'] == 'different set' for r in serial),
                        serial_unmatched=sum(r['relation'] == 'unmatched' for r in serial),
                        serial_with_exit_matched=sum(r['kind'] == 'serial with exit' for r in smatched),
                        serial_reading_min=str(readings[0]) if readings else '',
                        serial_reading_max=str(readings[-1]) if readings else '',
                        other_rows_over_10s=o.get('over_10_s', 0), other_rows_failed=o.get('failed', 0),
                        not_qualifying_same_arm=o.get('same_arm', 0), not_qualifying_other_arm=o.get('other_arm', 0)))
    return out


def split(xs):
    c = Counter(x['verdict'] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def main():
    pos_b, comp_b = pinned('e25-05-timing-companion/positions.csv'), pinned('f25-08-companion/companion.csv')
    positions, companion = table(pos_b), table(comp_b)
    assert len(positions) == 282 and len(companion) == 215
    others = {}
    for lo in table(pinned('h26-04-union-by-log/log_originals.csv')):
        d = others.setdefault(lo['source'], Counter())
        d['over_10_s'] += int(lo['over_10_s'])
        d['failed'] += int(lo['failed'])
    # the arm of each not-qualifying row (the five logs with arms), against the selected call's arm
    assert sha256(Path(MODULE[0]).read_bytes()).hexdigest() == MODULE[1]
    sel_arm = {c['id']: c['match_tag'].rsplit('_', 1)[1] for c in companion if c['pooled'].startswith('serial')}
    for log, h in LOGS.items():
        data = (R / log).read_bytes()
        assert sha256(data).hexdigest() == h, log
        for r in f2.parse(log, data).values():
            i = r.get('id')
            if i in sel_arm and (r['result'] != 'certified' or r.get('fits_10s') is False or (
                    'fits_10s' not in r and Decimal(str(r['cpu'])) + Decimal(str(r['checker_cpu'])) > 10)):
                src = next(c['source'] for c in companion if c['id'] == i)
                others[src]['same_arm' if r.get('arm') == sel_arm[i] else 'other_arm'] += 1
    errors, rows = classify(positions, companion)
    assert not errors, errors
    orig = originals(rows, companion, others)

    # counts of kinds, at three levels
    levels = {}
    for level, key in (('all 282 qualifying positions', 'kinds_all_positions'),
                       ('252 matched positions', 'kinds_matched')):
        levels[level] = {k: split([o for o in orig if o[key] == k]) for k in ('both', 'serial only', 'pooled only')}
    levels['F25-08 selection'] = {k: split([o for o in orig if o['selected'] == s]) for k, s in
                                  (('serial', 'serial'), ('pooled', 'pooled'))}
    assert levels['all 282 qualifying positions']['both']['total'] == 0
    assert levels['252 matched positions']['serial only'] == dict(total=16, SAT=9, UNSAT=7)
    serial16 = [o for o in orig if o['selected'] == 'serial']
    assert {o['id'] for o in serial16} == {o['id'] for o in orig if o['kinds_matched'] == 'serial only'}

    # stricter readings, per verdict
    def reading(name, keep, base):
        kept = [o for o in base if keep(o)]
        lost = [o for o in base if not keep(o)]
        return dict(reading=name, kept=split(kept), lost=split(lost),
                    lost_ids={v: sorted(o['id'] for o in lost if o['verdict'] == v) for v in ('SAT', 'UNSAT')})
    readings = [
        reading('any qualifying timing (pooled or serial)', lambda o: True, orig),
        reading('serial required', lambda o: o['selected'] == 'serial', orig),
        reading('serial, receipt from the same call', lambda o: o['serial_same_call'] > 0, serial16),
        reading('serial, recorded exit', lambda o: o['serial_with_exit_matched'] > 0, serial16),
        reading('serial, every logged call of the original qualifying (no row over 10 s or failed)',
                lambda o: o['other_rows_over_10s'] == 0 and o['other_rows_failed'] == 0, serial16),
        reading('serial, every logged call in the selected call\'s arm qualifying',
                lambda o: o['not_qualifying_same_arm'] == 0, serial16)]
    for o in serial16:
        assert o['not_qualifying_same_arm'] + o['not_qualifying_other_arm'] == \
            o['other_rows_over_10s'] + o['other_rows_failed'], o['id']
    for r in readings[1:2]:
        assert len(r['lost_ids']['SAT']) == 114 and len(r['lost_ids']['UNSAT']) == 85
        r['lost_ids'] = 'the 199 pooled-only originals (114 SAT, 85 UNSAT); see originals.csv'

    # repeated serial calls: do they change a reading?
    repeated = [dict(id=o['id'], verdict=o['verdict'], matched_serial=o['serial_same_call'] + o['serial_by_content'],
                     same_call=o['serial_same_call'], by_content=o['serial_by_content'],
                     reading_min=o['serial_reading_min'], reading_max=o['serial_reading_max'])
                for o in serial16 if o['serial_same_call'] + o['serial_by_content'] > 1]
    assert all(Decimal(r['reading_max']) <= 10 for r in repeated if r['reading_max'])

    # controls on copies of positions.csv
    lines = pos_b.decode().split('\n')
    head, body = lines[0], [l for l in lines[1:] if l]
    omit = next(l for l in body if l.startswith('r19-02-low-load/runs.jsonl line 1 $,02401,'))
    dup = next(l for l in body if l.startswith('s19-02-quiet/runs.jsonl line 6 $,02582,'))
    controls = {}
    for name, new in (('omitted match: 02401 R19-02 line 1 (its only matched position) removed',
                       [l for l in body if l != omit]),
                      ('duplicate position: 02582 S19-02 line 6 (its selected reading) listed twice',
                       body[:body.index(dup) + 1] + [dup] + body[body.index(dup) + 1:])):
        copy = table(('\n'.join([head] + new) + '\n').encode())
        errs, crow = classify(copy, companion)
        naive = Counter(r['kind'] for r in crow)
        controls[name] = dict(errors=errs, naive_position_counts=dict(sorted(naive.items())))
        assert errs, name
    assert any('02401' in e and 'not among the positions' in e for e in controls[next(iter(controls))]['errors'])

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('positions.csv', rows), ('originals.csv', orig)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    out = dict(task='H26-05', inputs=dict(PINS, **LOGS), module=dict(zip(('path', 'sha256'), MODULE)),
               positions=dict(total=len(rows), by_kind=dict(Counter(r['kind'] for r in rows)),
                              by_relation=dict(Counter(r['relation'] for r in rows)),
                              by_kind_and_relation=dict(sorted(Counter(f"{r['kind']} / {r['relation']}"
                                                                       for r in rows).items()))),
               kinds=levels,
               selected_serial=dict(split(serial16), by_relation=dict(Counter(o['selected_relation']
                                                                              for o in serial16))),
               readings=readings, repeated_serial=repeated, controls=controls,
               files={n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('positions.csv', 'originals.csv')})
    (OUT / 'interpretation.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: out[k] for k in ('positions', 'kinds', 'selected_serial', 'readings', 'repeated_serial',
                                          'controls')}, indent=1))


if __name__ == '__main__':
    main()
