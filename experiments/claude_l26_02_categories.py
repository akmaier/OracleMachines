"""L26-02: reconcile the named categories of the 215 selected observations by identity, against the raw positions.
Raw reference (never read from a table): for each of the 312 checked originals (U24-08) its digest, ID and verdict;
for the 215 with a selected call, the call's position (F25-08, confirmed by J26-02 as a fit row on the digest in the
history-pinned logs), the position's own digest, log section and class (I26-01 census), the clock mode (pooled or
serial, from the driver at the log's commit, J26-02 reference(), imported unchanged) and the comparator kind (paired,
unpaired, copied, missing, from the raw rows by the H26-07 rule, K26-04 derive(), imported unchanged).
Records reconciled: K26-04 selected.csv (selected, comparator_kind), J26-02 originals.csv (timing_call, timing,
timing_category) and I26-07 coverage.csv (timing_call, timing, comparison, timing_category).
Each category of each record is compared at four levels:
  L0 sorted frequencies    the multiset of counts (what K26-08 compared for comparator kinds)
  L1 named totals          count per category name
  L2 named at each verdict count per (verdict, name)
  L3 identity              per original: digest, ID, verdict, selected call and name; the call must be a raw fit
                           position on the same digest
Controls on temporary copies: two category labels exchanged (the multiset of frequencies is kept), assignments
exchanged within one verdict and across verdicts (totals kept), two calls exchanged (categories kept), each for the
comparator kind, the clock mode and the timing category. Every control must be detected; the levels that detect it
are recorded.
Outputs: experiments/results/l26-02-categories/{observations.csv, counts.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_l26_02_categories
Written by Opus (Claude Opus 5.5) for todo.md task L26-02.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tempfile

MODULES = {'experiments/claude_j26_02_selected_times.py':
           '0f6b106a3e489a97efa14778e1c2d50c601d82740c5a885a8484d81c6994ff1c',
           'experiments/claude_k26_04_eligibility.py':
           'a4d9f7706d1d93a9f86aaa5847859e2fb6b2614544e94083de879106ee17a0e7'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_j26_02_selected_times as j2  # noqa: E402
from experiments import claude_k26_04_eligibility as k4  # noqa: E402

R = Path('experiments/results')
OUT = R / 'l26-02-categories'
RECORDS = {'k26-04 selected.csv': (R / 'k26-04-eligibility/selected.csv',
                                   'daeaa846ff015b4f2e773e193f668b2fa96387e9dc39ce1ee50b303aca73c77f'),
           'j26-02 originals.csv': (R / 'j26-02-selected-times/originals.csv',
                                    '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9'),
           'i26-07 coverage.csv': (R / 'i26-07-corrected-tables/coverage.csv',
                                   'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69')}
CATEGORIES = ('kind', 'mode', 'timing_category')
LONG = {v: k for k, v in k4.KINDS.items()}  # coverage.csv 'comparison' wording -> kind
LEVELS = ('L0 sorted frequencies', 'L1 named totals', 'L2 named at each verdict', 'L3 identity')


def reference():
    """Per digest: id, verdict, timing_category; for the 215 also call, call digest/class/section, mode, kind."""
    ref = j2.reference()
    raw, positions, archive, as9, selected = k4.load_inputs()
    _, sel_rows, _, _ = k4.derive(raw, positions, archive, as9, selected)
    kind = {r['id']: r for r in sel_rows}
    out = {}
    for h, e in ref['exp'].items():
        o = dict(id=e['id'], verdict=e['verdict'], timing_category=e['timing_category'], call='', mode='', kind='')
        if e['timing_call']:
            p = positions[e['timing_call']]
            s = kind[e['id']]
            assert s['selected'] == e['timing_call'] and selected[h] == e['timing_call']
            o.update(call=e['timing_call'], call_digest=p['digest'], call_class=p['cls'],
                     call_section=f"{p['log']} {p['section']}", mode=e['timing'].rsplit(', ', 1)[1],
                     kind=s['comparator_kind'])
        out[h] = o
    return out, {p: (v['digest'], v['cls']) for p, v in positions.items()}


def records(paths, ref):
    """{record: {digest: {id, verdict, call, kind|mode|timing_category}}} normalised from each table's own fields."""
    by_id = {o['id']: h for h, o in ref.items()}
    out = {}
    for name, path in paths.items():
        rows = list(csv.DictReader(io.StringIO(Path(path).read_text())))
        recs = {}
        for r in rows:
            h = r.get('source') or by_id.get(r['id'], 'unknown id ' + r['id'])
            x = dict(id=r['id'], verdict=r['verdict'])
            if name == 'k26-04 selected.csv':
                x.update(call=r['selected'], kind=r['comparator_kind'])
            else:
                x.update(call=r['timing_call'], timing_category=r['timing_category'],
                         mode=r['timing'].rsplit(', ', 1)[1] if r['timing'].startswith('within 10 s, ') else '')
                if name == 'i26-07 coverage.csv':
                    x['kind'] = LONG.get(r['comparison'], '' if not r['timing_call'] else r['comparison'])
            recs.setdefault(h, []).append(x)
        out[name] = recs
    return out


def levels(ref, rec, cat, pos):
    """Findings per level for one category of one record (empty list = agrees)."""
    population = {h for h, o in ref.items() if o[cat]} if cat != 'timing_category' else set(ref)
    mine = {h: xs[0] for h, xs in rec.items() if cat in xs[0] and (xs[0][cat] or cat == 'timing_category')}
    dup = sorted(h for h, xs in rec.items() if len(xs) > 1)
    a = Counter(ref[h][cat] for h in population)
    b = Counter(x[cat] for x in mine.values())
    av = Counter((ref[h]['verdict'], ref[h][cat]) for h in population)
    bv = Counter((x['verdict'], x[cat]) for x in mine.values())
    res = {LEVELS[0]: [] if sorted(a.values()) == sorted(b.values()) else
           [f'frequencies {sorted(b.values())}; raw {sorted(a.values())}'],
           LEVELS[1]: [f'{k}: record {b[k]}, raw {a[k]}' for k in sorted(set(a) | set(b)) if a[k] != b[k]],
           LEVELS[2]: [f'{k[0]} {k[1]}: record {bv[k]}, raw {av[k]}' for k in sorted(set(av) | set(bv))
                       if av[k] != bv[k]]}
    ident = [f'{h[:16]}: repeated' for h in dup]
    ident += [f'{h[:16]}: absent' for h in sorted(population - set(mine))]
    ident += [f'{h[:16]}: not in the raw population' for h in sorted(set(mine) - population)]
    for h in sorted(population & set(mine)):
        o, x = ref[h], mine[h]
        for f in ('id', 'verdict', cat) + (('call',) if cat != 'timing_category' else ()):
            if x[f] != o[f]:
                ident.append(f"{o['id']} {f}: record {x[f]!r}, raw {o[f]!r}")
        if cat != 'timing_category' and pos.get(x['call'], (None, None)) != (h, 'fit'):
            ident.append(f"{o['id']} call {x['call']!r} is not a raw fit position on its digest")
    res[LEVELS[3]] = ident
    return res


def check(paths, ref, pos):
    recs = records(paths, ref)
    return {f'{name} {cat}': levels(ref, rec, cat, pos)
            for name, rec in recs.items() for cat in CATEGORIES if any(cat in xs[0] for xs in rec.values())}


def edit(path, change):
    text = Path(path).read_text()
    rows = list(csv.DictReader(io.StringIO(text)))
    change(rows)
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), lineterminator='\r\n' if '\r\n' in text else '\n')
    w.writeheader()
    w.writerows(rows)
    Path(path).write_text(buf.getvalue())


def swap_labels(field, a, b, wrap=lambda v: v):
    def change(rows):
        for r in rows:
            r[field] = {wrap(a): wrap(b), wrap(b): wrap(a)}.get(r[field], r[field])
    return change


def swap_assignment(field, ids):
    def change(rows):
        i, j = (next(n for n, r in enumerate(rows) if r['id'] == x) for x in ids)
        rows[i][field], rows[j][field] = rows[j][field], rows[i][field]
    return change


def main():
    for name, (p, h) in RECORDS.items():
        assert sha256(p.read_bytes()).hexdigest() == h, name
    ref, pos = reference()
    timed = {h: o for h, o in ref.items() if o['call']}
    assert len(ref) == 312 and len(timed) == 215
    paths = {n: p for n, (p, _) in RECORDS.items()}
    base = check(paths, ref, pos)
    assert all(not f for lv in base.values() for f in lv.values()), base

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'observations.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['id', 'digest', 'verdict', 'call', 'call_digest', 'call_class', 'call_section', 'mode', 'kind'])
        for h, o in sorted(timed.items(), key=lambda x: x[1]['id']):
            w.writerow([o['id'], h, o['verdict'], o['call'], o['call_digest'], o['call_class'], o['call_section'],
                        o['mode'], o['kind']])
    counts = {cat: {v: dict(total=sum(o[cat] == v for o in pop.values()),
                            **{vd: sum(o[cat] == v and o['verdict'] == vd for o in pop.values())
                               for vd in ('SAT', 'UNSAT')})
                    for v in sorted({o[cat] for o in pop.values()})}
              for cat, pop in (('kind', timed), ('mode', timed), ('timing_category', ref))}
    (OUT / 'counts.json').write_text(json.dumps(dict(
        task='L26-02', modules=MODULES, records={n: h for n, (_, h) in RECORDS.items()},
        raw_counts_by_name=counts,
        comparisons={k: {lv: 'agree' if not f else f for lv, f in v.items()} for k, v in base.items()}),
        indent=1, sort_keys=True) + '\n')

    # pick rows for the controls from the raw reference
    def pick(cat, value, verdict):
        return next(o['id'] for o in sorted(timed.values() if cat != 'timing_category' else ref.values(),
                                            key=lambda o: o['id']) if o[cat] == value and o['verdict'] == verdict)
    sel, org, cov = 'k26-04 selected.csv', 'j26-02 originals.csv', 'i26-07 coverage.csv'
    mode_text = lambda v: f'within 10 s, {v}'  # noqa: E731
    same_kind_mode = sorted((o for o in timed.values() if o['kind'] == 'missing' and o['mode'] == 'pooled'
                             and o['verdict'] == 'SAT'), key=lambda o: o['id'])[:2]
    cases = [
        ('unchanged copies', None, None),
        ('kind: labels paired <-> unpaired', sel, swap_labels('comparator_kind', 'paired', 'unpaired')),
        ('kind: labels paired <-> unpaired (coverage wording)', cov,
         swap_labels('comparison', 'paired', 'unpaired', k4.KINDS.get)),
        ('kind: assignment SAT paired <-> SAT unpaired', sel,
         swap_assignment('comparator_kind', (pick('kind', 'paired', 'SAT'), pick('kind', 'unpaired', 'SAT')))),
        ('kind: assignment SAT paired <-> UNSAT unpaired', sel,
         swap_assignment('comparator_kind', (pick('kind', 'paired', 'SAT'), pick('kind', 'unpaired', 'UNSAT')))),
        ('kind: assignment SAT paired <-> SAT unpaired (coverage wording)', cov,
         swap_assignment('comparison', (pick('kind', 'paired', 'SAT'), pick('kind', 'unpaired', 'SAT')))),
        ('mode: labels pooled <-> serial', org, swap_labels('timing', 'pooled', 'serial', mode_text)),
        ('mode: labels pooled <-> serial (coverage)', cov, swap_labels('timing', 'pooled', 'serial', mode_text)),
        ('mode: assignment SAT pooled <-> SAT serial', org,
         swap_assignment('timing', (pick('mode', 'pooled', 'SAT'), pick('mode', 'serial', 'SAT')))),
        ('mode: assignment SAT pooled <-> UNSAT serial', org,
         swap_assignment('timing', (pick('mode', 'pooled', 'SAT'), pick('mode', 'serial', 'UNSAT')))),
        ('timing category: labels unfinished only <-> completed over budget', cov,
         swap_labels('timing_category', 'unfinished only', 'completed over budget')),
        ('timing category: assignment UNSAT unfinished only <-> UNSAT completed over budget', org,
         swap_assignment('timing_category', (pick('timing_category', 'unfinished only', 'UNSAT'),
                                             pick('timing_category', 'completed over budget', 'UNSAT')))),
        ('call: two SAT pooled missing-comparator calls exchanged', sel,
         swap_assignment('selected', [o['id'] for o in same_kind_mode])),
        ('call: the same two calls exchanged (coverage)', cov,
         swap_assignment('timing_call', [o['id'] for o in same_kind_mode])),
    ]
    tmp = Path(tempfile.mkdtemp(prefix='l26-02-')).resolve()
    controls = {}
    try:
        before = {n: sha256(p.read_bytes()).hexdigest() for n, p in paths.items()}
        for case, target, change in cases:
            d = tmp / str(len(controls))
            d.mkdir()
            copies = {n: shutil.copyfile(p, d / f'{n.split()[0]}-{p.name}') for n, p in paths.items()}
            if change:
                edit(copies[target], change)
            res = check(copies, ref, pos)
            flagged = {k: [lv for lv, f in v.items() if f] for k, v in res.items()}
            flagged = {k: v for k, v in flagged.items() if v}
            first = {k: res[k][v[-1]][:2] for k, v in flagged.items()}
            controls[case] = dict(edited=target, detected=bool(flagged), levels=flagged, examples=first)
        assert before == {n: sha256(p.read_bytes()).hexdigest() for n, p in paths.items()}
    finally:
        shutil.rmtree(tmp)
    assert not controls['unchanged copies']['detected']
    assert all(c['detected'] for k, c in controls.items() if k != 'unchanged copies')
    (OUT / 'controls.json').write_text(json.dumps(controls, indent=1, sort_keys=True) + '\n')

    for cat, c in counts.items():
        print(cat, {v: (x['total'], x['SAT'], x['UNSAT']) for v, x in c.items()})
    print('records agree at every level:', sorted(base))
    for k, c in controls.items():
        print(f'{k}: ' + ('; '.join(f"{r}: {', '.join(lv.split()[0] for lv in v)}" for r, v in c['levels'].items())
                          or 'nothing flagged'))


if __name__ == '__main__':
    main()
