"""L26-03: an independently checkable exclusion table for the 97 checked originals without a qualifying time.
Reference from the raw records only (J26-05 reference(), imported unchanged, sha256 pinned): for each exclusion its
reasons, each from one named source condition:
  no timing row          no position on the digest among the 480 rows of the eight history-pinned logs
  over 10 s              a completed position whose printed clock + checker is 10 s or more (cls 'over')
  did not finish         a timeout or deadline position (the printed 10.0 is a placeholder, not a time)
  timeout-only files     U24-08 timeout_only
  X251: other evidence   P24-08 category 'other completed evidence'
Outputs list the 97 inputs by exact reason combination and verdict, all 107 reason memberships with their evidence,
every one of the 17 over-budget positions with its original's status, and every input with an unfinished row.
Reconciled by identity, by name and by (combination, verdict) with: I26-07 coverage.csv timing_missing and
timing_category, I26-07 tables.json 'reason: *' subtotals, J26-05 exclusions.csv and the evening review's audit.json
(disjoint, overlapping, overruns).
Controls on temporary copies of coverage.csv: a duplicate reason, a missing input, a repeated input row, a reason moved
between two inputs (totals kept), and two combinations exchanged across verdicts (totals kept).
Outputs: experiments/results/l26-03-exclusions/{inputs.csv, memberships.csv, overruns.csv, unfinished.csv,
summary.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_l26_03_exclusions
Written by Opus (Claude Opus 5.5) for todo.md task L26-03.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

MODULES = {'experiments/claude_j26_05_exclusions_comparisons.py':
           '32a0cdfcd90c37f48f3b7cd2ffec1b45b109ea420472c6f2523a81eb00d4cc3b'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_j26_05_exclusions_comparisons as j5  # noqa: E402

R = Path('experiments/results')
OUT = R / 'l26-03-exclusions'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-07-corrected-tables/coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
        'i26-07-corrected-tables/tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f',
        'j26-05-exclusions-comparisons/exclusions.csv':
        '7c776cc28aa46d41e44eefab1e31eb69c2883d69476ff8675d77a06a0b7b6ea7',
        'cnf-opus-dec26-evening-review/audit.json': '3b9d450ae41b76970a7ddec55b917287118fb7fed3a5bfc3ce84fd7af06b4a54'}
EVIDENCE = {'no timing row': 'no position on the digest among the 480 rows of the eight logs (I26-01 census)',
            'over 10 s': 'completed position(s) with printed clock + checker >= 10 s',
            'did not finish': 'timeout or deadline position(s); printed 10.0 is a placeholder',
            'timeout-only files': 'U24-08 archive row timeout_only',
            'X251: other evidence': "P24-08 unknowns: category 'other completed evidence'"}


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b.decode()


def reference():
    ref = j5.reference()
    pos = {p['position']: p for p in csv.DictReader(io.StringIO(pinned('i26-01-log-sections/positions.csv')))}
    ex = {h: t for h, t in ref['trace'].items() if t['kind'] == 'exclusion'}
    calls = {h: t['call'] for h, t in ref['trace'].items() if t['kind'] == 'recorded call'}
    return ref, pos, ex, calls


def combo(reasons):
    return ';'.join(reasons)


def check(rows, ex):
    """Findings by level for a coverage-like table (id, source, verdict, timing_category, timing_missing)."""
    mine = {}
    for r in rows:
        if r['timing_category'] != 'within 10 s':
            mine.setdefault(r['source'], []).append(r)
    f = {'inputs': [], 'memberships by name': [], 'combination by verdict': [], 'identity': []}
    for h in sorted(set(ex) - set(mine)):
        f['inputs'].append(f"{ex[h]['id']}: missing")
    for h in sorted(set(mine) - set(ex)):
        f['inputs'].append(f"{mine[h][0]['id']}: not an exclusion in the raw rows")
    for h, rs in sorted(mine.items()):
        if len(rs) > 1:
            f['inputs'].append(f"{rs[0]['id']}: {len(rs)} rows")
    got = [(h, r) for h, rs in mine.items() for r in rs]
    a = Counter(x for t in ex.values() for x in t['reasons'])
    b = Counter(x for _, r in got for x in r['timing_missing'].split(';') if x)
    f['memberships by name'] = [f'{k}: table {b[k]}, raw {a[k]}' for k in sorted(set(a) | set(b)) if a[k] != b[k]]
    if sum(b.values()) != sum(a.values()):
        f['memberships by name'].append(f'all reasons: table {sum(b.values())}, raw {sum(a.values())}')
    av = Counter((combo(t['reasons']), t['verdict']) for t in ex.values())
    bv = Counter((r['timing_missing'], r['verdict']) for _, r in got)
    f['combination by verdict'] = [f'{k[0]} | {k[1]}: table {bv[k]}, raw {av[k]}' for k in sorted(set(av) | set(bv))
                                   if av[k] != bv[k]]
    for h, r in got:
        t = ex.get(h)
        if t is None:
            continue
        rs = r['timing_missing'].split(';')
        if len(set(rs)) != len(rs):
            f['identity'].append(f"{t['id']}: repeated reason in {r['timing_missing']!r}")
        for k, want in (('id', t['id']), ('verdict', t['verdict']), ('timing_category', t['category']),
                        ('timing_missing', combo(t['reasons']))):
            if r[k] != want:
                f['identity'].append(f"{t['id']} {k}: table {r[k]!r}, raw {want!r}")
    return f


def write(name, header, rows):
    with (OUT / name).open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    ref, pos, ex, calls = reference()
    archive = ref['archive']
    assert len(ex) == 97
    by_id = lambda h: archive[h]['id']  # noqa: E731

    # 1. the 97 inputs by exact combination and verdict
    inputs = sorted(ex.items(), key=lambda x: (combo(x[1]['reasons']), x[1]['verdict'], x[1]['id']))
    combos = Counter((combo(t['reasons']), t['verdict']) for t in ex.values())
    # 2. all reason memberships with their evidence
    members = []
    for h, t in inputs:
        for k in t['reasons']:
            if k == 'over 10 s':
                ev = '; '.join(f"{at} = {pos[at]['clock_plus_checker']}" for at in t['over_rows'])
            elif k == 'did not finish':
                ev = '; '.join(f"{n} in {s}" for s, n in sorted(t['unfinished_by_log'].items()))
            elif k == 'no timing row':
                ev = '0 of 480 positions'
            else:
                ev = EVIDENCE[k]
            members.append((t['id'], h, t['verdict'], k, ev))
    assert len(members) == 107
    # 3. every over-budget position, with its original's status
    over = [at for at in pos if pos[at]['cls'] == 'over']
    over_rows = []
    for at in over:
        h = pos[at]['digest']
        assert h in archive, at  # every overrun is on a checked original
        if h in ex:
            status = 'excluded: every completed call over budget'
        else:
            c = calls[h]
            status = f"timed: selected call {c} = {pos[c]['clock_plus_checker']} s"
        over_rows.append((at, by_id(h), archive[h]['verdict'], pos[at]['clock_field'], pos[at]['clock'],
                          pos[at]['checker_cpu'], pos[at]['clock_plus_checker'], status))
    per_original = Counter(r[1] for r in over_rows)
    assert sum(per_original.values()) == 17 and len(per_original) == 6
    assert [r['position'] for r in ref['over'] if r['population'] == 'checked'] == over
    # 4. every input with an unfinished row (excluded or timed)
    unfinished = {}
    for at, p in pos.items():
        if p['cls'] in ('timeout', 'deadline') and p['digest'] in archive:
            unfinished.setdefault(p['digest'], Counter())[f"{p['log']} {p['section']} {p['cls']}"] += 1
    unf_rows = [(by_id(h), h, archive[h]['verdict'],
                 'excluded: ' + combo(ex[h]['reasons']) if h in ex else 'timed: selected call ' + calls[h],
                 sum(c.values()), '; '.join(f'{n} {k}' for k, n in sorted(c.items())))
                for h, c in sorted(unfinished.items(), key=lambda x: by_id(x[0]))]
    dnf = {h for h, t in ex.items() if 'did not finish' in t['reasons']}
    assert dnf == {h for h in unfinished if h in ex}

    # reconciliation with the records
    cov = list(csv.DictReader(io.StringIO(pinned('i26-07-corrected-tables/coverage.csv'))))
    sub = json.loads(pinned('i26-07-corrected-tables/tables.json'))['subtotals']
    j5x = {r['source']: r for r in csv.DictReader(io.StringIO(pinned('j26-05-exclusions-comparisons/exclusions.csv')))}
    audit = json.loads(pinned('cnf-opus-dec26-evening-review/audit.json'))
    recon = {'coverage.csv by level': {k: v or 'agree' for k, v in check(cov, ex).items()}}
    by_reason = {k: dict(total=sum(k in t['reasons'] for t in ex.values()),
                         SAT=sum(k in t['reasons'] and t['verdict'] == 'SAT' for t in ex.values()),
                         UNSAT=sum(k in t['reasons'] and t['verdict'] == 'UNSAT' for t in ex.values()))
                 for k in j5.REASONS}
    recon['tables.json reason subtotals'] = 'agree' if all(sub[f'reason: {k}'] == v for k, v in by_reason.items()) \
        else {k: [sub[f'reason: {k}'], v] for k, v in by_reason.items()}
    recon['j26-05 exclusions.csv by identity'] = [
        t['id'] for h, t in ex.items()
        if (j5x.get(h, {}).get('reasons'), j5x.get(h, {}).get('category')) != (combo(t['reasons']), t['category'])] \
        or ('agree' if set(j5x) == set(ex) else 'different inputs')
    disjoint = Counter(combo(t['reasons']) for t in ex.values())
    recon['audit.json disjoint'] = 'agree' if dict(disjoint) == audit['disjoint'] else [dict(disjoint),
                                                                                         audit['disjoint']]
    recon['audit.json overlapping'] = 'agree' if {k: v['total'] for k, v in by_reason.items()} == \
        audit['overlapping'] else 'disagree'
    recon['audit.json overruns'] = 'agree' if dict(per_original) == audit['overruns'] else [dict(per_original),
                                                                                             audit['overruns']]
    assert all(v == 'agree' or (isinstance(v, dict) and all(x == 'agree' for x in v.values()))
               for v in recon.values()), recon

    # controls on copies of coverage.csv (in memory; nothing on disk is changed)
    excl = sorted((r for r in cov if r['timing_category'] != 'within 10 s'), key=lambda r: r['id'])
    one = next(r for r in excl if r['timing_missing'] == 'no timing row')
    x251 = next(r for r in excl if 'X251: other evidence' in r['timing_missing'] and
                r['timing_missing'].startswith('no timing row'))
    sat = next(r for r in excl if r['verdict'] == 'SAT' and r['timing_missing'] == 'no timing row')
    uns = next(r for r in excl if r['verdict'] == 'UNSAT' and r['timing_missing'] != 'no timing row'
               and r['timing_category'] == 'missing')

    def variant(change):
        rows = [dict(r) for r in cov]
        change(rows)
        return rows

    def setf(i, **kw):
        return lambda rows: next(r for r in rows if r['id'] == i).update(kw)

    def both(*fs):
        return lambda rows: [fn(rows) for fn in fs]

    cases = {
        'unchanged': lambda rows: None,
        f"duplicate reason ({one['id']}: 'no timing row;no timing row')":
            setf(one['id'], timing_missing='no timing row;no timing row'),
        f"missing input ({one['id']} row removed)": lambda rows: rows.remove(next(r for r in rows
                                                                                  if r['id'] == one['id'])),
        f"repeated input row ({one['id']})": lambda rows: rows.append(dict(next(r for r in rows
                                                                               if r['id'] == one['id']))),
        f"reason moved ('X251: other evidence' from {x251['id']} to {one['id']}; totals kept)":
            both(setf(x251['id'], timing_missing=x251['timing_missing'].replace(';X251: other evidence', '')),
                 setf(one['id'], timing_missing='no timing row;X251: other evidence')),
        f"combinations exchanged across verdicts ({sat['id']} SAT <-> {uns['id']} UNSAT; totals kept)":
            both(setf(sat['id'], timing_missing=uns['timing_missing']),
                 setf(uns['id'], timing_missing=sat['timing_missing'])),
    }
    controls = {}
    for name, change in cases.items():
        res = check(variant(change), ex)
        controls[name] = dict(detected_at=[k for k, v in res.items() if v],
                              findings={k: v[:3] for k, v in res.items() if v})
    assert not controls['unchanged']['detected_at']
    assert all(c['detected_at'] for k, c in controls.items() if k != 'unchanged')

    OUT.mkdir(parents=True, exist_ok=True)
    write('inputs.csv', ['combination', 'verdict', 'id', 'digest', 'category', 'reasons', 'over_rows',
                         'unfinished_rows'],
          [(combo(t['reasons']), t['verdict'], t['id'], h, t['category'], len(t['reasons']), len(t['over_rows']),
            len(t['unfinished_rows'])) for h, t in inputs])
    write('memberships.csv', ['id', 'digest', 'verdict', 'reason', 'evidence'], members)
    write('overruns.csv', ['position', 'original', 'verdict', 'clock_field', 'clock', 'checker', 'sum',
                           'original_status'], over_rows)
    write('unfinished.csv', ['original', 'digest', 'verdict', 'status', 'unfinished_rows', 'by_section'], unf_rows)
    summary = dict(
        task='L26-03', modules=MODULES, inputs=PINS,
        exclusions=dict(total=len(ex), **Counter(t['verdict'] for t in ex.values())),
        by_combination_and_verdict={f'{c} | {v}': n for (c, v), n in sorted(combos.items())},
        memberships=dict(total=len(members), by_reason=by_reason),
        overruns=dict(total=len(over_rows), originals=len(per_original), per_original=dict(sorted(
            per_original.items())), excluded_originals=sorted({r[1] for r in over_rows if r[7].startswith('excl')}),
            timed_originals=sorted({r[1] for r in over_rows if r[7].startswith('timed')}),
            rows_on_excluded=sum(r[7].startswith('excl') for r in over_rows),
            rows_on_timed=sum(r[7].startswith('timed') for r in over_rows)),
        unfinished=dict(inputs=len(unf_rows), excluded=sum(r[3].startswith('excl') for r in unf_rows),
                        timed=sum(r[3].startswith('timed') for r in unf_rows),
                        rows=sum(r[4] for r in unf_rows)),
        reconciliation=recon)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(controls, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: summary[k] for k in ('exclusions', 'by_combination_and_verdict', 'overruns', 'unfinished')},
                     indent=1))
    for k, c in controls.items():
        print(k, '->', c['detected_at'])


if __name__ == '__main__':
    main()
