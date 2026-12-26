"""J26-05: trace the 97 exclusions and the comparison descriptions of the I26-07 coverage table to the raw rows.
Every value below is rebuilt from the eight history-pinned logs (I26-01 history / census and I26-04 raw_rows,
imported unchanged, sha256 pinned) and the pinned records, never from the table:
  exclusions (97, no F25-08 recorded call)
    category      missing (no row) / unfinished only (only timeouts or deadlines) / completed over budget
    reasons       timing_missing, in the fixed order: 'no timing row' (no row), 'over 10 s' (a completed row over
                  budget), 'did not finish' (an unfinished row), 'timeout-only files' (U24-08 timeout_only), 'X251:
                  other evidence' (P24-08 category 'other completed evidence')
    rows          rows_all_sections / rows_fit / rows_over / rows_unfinished / sections_with_rows
    observation   'missing: no row in the eight timing logs'; for an unfinished-only input the counts of timeouts
                  and deadlines with the placeholder note; for an overrun every over row in log order as
                  '<position> <clock field> <clock> + checker <checker> = <decimal sum>'
    comparison    'not applicable (no timing call)', same fields and qualifies both False
  comparisons (215 recorded calls), by H26-07's rule applied to the raw rows of the call's log:
    paired, same run                 another arm on the same digest in the same log with the same pair index
    other arm, same log (unpaired)   another arm on the same digest in the same log, no common pair index
    copied into the row (other run)  none of the above, and the row itself carries ag1 / ag1_cpu / ag1_route /
                                     r19_08 / t19_24 values from earlier runs
    missing                          none of these
  The observation names the first other-arm row with the most required fields (clock, result, load, checker cost
  of a certified row; then exits on both sides) as '<position> <arm> <result> <clock>', a timeout clock as a
  placeholder; copied values are rendered from the row with timeout clocks marked as placeholders.
Categories traced separately: the nine K20-22 r1901 timeouts (d9748eb3), all 17 over-budget rows of the 480, the
unpaired other-arm calls and the copied values.
Controls on temporary copies: an invented comparison (on a call with none, on an exclusion, and copied values shown as
a pair), an erased timeout (r1901 shown as missing, 'did not finish' dropped, a placeholder shown as a time), an
erased comparison, an overrun dropped or re-summed.
Outputs: experiments/results/j26-05-exclusions-comparisons/{exclusions.csv, comparisons.csv, traced.json,
controls.json}
Run from the repository root: python3 -B -m experiments.claude_j26_05_exclusions_comparisons
Written by Opus (Claude Opus 5.5) for todo.md task J26-05.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tempfile

R = Path('experiments/results')
TABLES = R / 'i26-07-corrected-tables'
OUT = R / 'j26-05-exclusions-comparisons'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4'}
TABLE_PINS = {'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
REASONS = ('no timing row', 'over 10 s', 'did not finish', 'timeout-only files', 'X251: other evidence')
COPIED = ('ag1', 'ag1_cpu', 'ag1_route', 'r19_08', 't19_24')
UNFINISHED = ('timeout', 'deadline')
PLACEHOLDER = '(printed 10.0 is a placeholder, no time)'
FIELDS = ('timing_missing', 'rows_all_sections', 'rows_fit', 'rows_over', 'rows_unfinished', 'sections_with_rows',
          'comparison', 'comparison_observation', 'comparison_same_fields', 'comparison_qualifies')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def has(r, k):
    return k in r and r[k] is not None


def reference():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_i26_01_log_sections as i1
    from experiments import claude_i26_04_explicit_pairs as i4
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors, errors[0]
    raw = {k: v[0] for k, v in i4.raw_rows(logs).items()}
    order = list(pos)  # I26-01 order: log, section, row
    f25 = {r['source']: r for r in csv.DictReader(io.StringIO(pinned('f25-08-companion/companion.csv').decode()))}
    x251 = {m['source'] for m in json.loads(pinned('p24-08-unknowns/unknowns.json'))['misses']
            if m['category'] == 'other completed evidence'}

    def required(at):
        r, p = raw[at], pos[at]
        miss = [k for k in (p['clock_field'], 'result', 'load') if not has(r, k)]
        if r['result'] == 'certified' and not has(r, 'checker_cpu'):
            miss.append('checker_cpu')
        return miss

    def shown(at):
        r, p = raw[at], pos[at]
        clock = PLACEHOLDER if p['cls'] in UNFINISHED else str(r[p['clock_field']])
        return f"{at} {r.get('arm')} {r['result']} {clock}"

    def copied(v):
        text = json.dumps(v, default=str)
        return text.replace('{"result": "timeout", "cpu": "10.0"}',
                            '{"result": "timeout", "cpu": "10.0 (placeholder, no time)"}')

    exp, trace = {}, {}
    for h, a in archive.items():
        rows = [at for at in order if pos[at]['digest'] == h]
        c = Counter(pos[at]['cls'] for at in rows)
        e = dict(rows_all_sections=str(len(rows)), rows_fit=str(c['fit']), rows_over=str(c['over']),
                 rows_unfinished=str(c['timeout'] + c['deadline']),
                 sections_with_rows=';'.join(sorted({f"{pos[at]['log']} {pos[at]['section']}" for at in rows})))
        t = dict(id=a['id'], verdict=a['verdict'], source=h)
        s = f25.get(h)
        if s is None:
            over = [at for at in rows if pos[at]['cls'] == 'over']
            reasons = dict(zip(REASONS, (not rows, bool(over), bool(c['timeout'] + c['deadline']),
                                         archive[h].get('timeout_only') in (True, 'True'), h in x251)))
            category = 'missing' if not rows else 'unfinished only' if not over else 'completed over budget'
            if not rows:
                obs = 'missing: no row in the eight timing logs'
            elif not over:
                obs = ('unavailable: only unfinished rows in the eight logs '
                       f"({c['timeout']} timeouts, {c['deadline']} deadlines; printed 10.0 placeholders, no time)")
            else:
                obs = 'over: ' + '; '.join(
                    f"{at} {pos[at]['clock_field']} {raw[at][pos[at]['clock_field']]} + checker "
                    f"{raw[at]['checker_cpu']} = "
                    f"{Decimal(str(raw[at][pos[at]['clock_field']])) + Decimal(str(raw[at]['checker_cpu']))}"
                    for at in over)
            e.update(timing_missing=';'.join(k for k, on in reasons.items() if on),
                     comparison='not applicable (no timing call)', comparison_observation=obs,
                     comparison_same_fields='False', comparison_qualifies='False')
            t.update(kind='exclusion', category=category, reasons=[k for k, on in reasons.items() if on],
                     over_rows=over, unfinished_rows=[at for at in rows if pos[at]['cls'] in UNFINISHED],
                     unfinished_by_log=dict(Counter(f"{pos[at]['log']} {pos[at]['section']}" for at in rows
                                                    if pos[at]['cls'] in UNFINISHED)))
        else:
            at = s['position']
            r, log = raw[at], pos[at]['log']
            others = [o for o in order if o != at and pos[o]['log'] == log and pos[o]['digest'] == h
                      and 'arm' in r and raw[o].get('arm') != r.get('arm')]
            paired = [o for o in others if 'pair' in r and raw[o].get('pair') == r['pair']]
            copies = [k for k in COPIED if has(r, k)]
            kind, obs = (('paired, same run', paired) if paired else
                         ('other arm, same log (unpaired)', others) if others else
                         ('copied into the row (other run)', []) if copies else ('missing', []))
            own = required(at)
            best = None
            for o in obs:
                cand = (not required(o) and not own, has(raw[o], 'exit') and has(r, 'exit'))
                if best is None or cand > best[1]:
                    best = (o, cand)
            e.update(timing_missing='',
                     comparison=kind,
                     comparison_observation=shown(best[0]) if best else
                     ';'.join(f'{k}={copied(r[k])}' for k in copies),
                     comparison_same_fields=str(bool(best and best[1][0])),
                     comparison_qualifies=str(bool(best and all(best[1]) and kind == 'paired, same run')))
            t.update(kind='recorded call', call=at, comparison=kind, other_arm_rows=others,
                     chosen=best[0] if best else '', copied_fields=copies)
        exp[h] = e
        trace[h] = t
    over_all = [dict(position=at, original=archive[pos[at]['digest']]['id'] if pos[at]['digest'] in archive else '',
                     population='checked' if pos[at]['digest'] in archive else 'AS9 outside the 312',
                     recorded_call_exists=pos[at]['digest'] in f25, clock=str(raw[at][pos[at]['clock_field']]),
                     checker=str(raw[at].get('checker_cpu')), sum=pos[at]['clock_plus_checker'])
                for at in order if pos[at]['cls'] == 'over']
    r1901 = [dict(position=at, arm=raw[at].get('arm'), result=raw[at]['result'],
                  printed_clock=str(raw[at][pos[at]['clock_field']]), checker=str(raw[at].get('checker_cpu')))
             for at in order if pos[at]['section'] == 'r1901.rows']
    return dict(exp=exp, trace=trace, archive=archive, over=over_all, r1901=r1901)


def check(d, ref):
    problems = []
    cov = list(csv.DictReader(io.StringIO((d / 'coverage.csv').read_text())))
    for r in cov:
        e = ref['exp'].get(r['source'])
        if e is None or ref['archive'][r['source']]['id'] != r['id']:
            problems.append(f"{r['id']}: id and source disagree")
            continue
        for f in FIELDS:
            if r[f] != e[f]:
                problems.append(f"{r['id']} {f}: table {r[f]!r}; records {e[f]!r}")
    return problems


def main():
    for f, h in TABLE_PINS.items():
        assert sha256((TABLES / f).read_bytes()).hexdigest() == h, f
    real = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    ref = reference()
    problems = check(TABLES, ref)
    assert not problems, problems
    tr = ref['trace']
    ex = [t for t in tr.values() if t['kind'] == 'exclusion']
    rc = [t for t in tr.values() if t['kind'] == 'recorded call']
    assert len(ex) == 97 and len(rc) == 215
    assert len(ref['r1901']) == 9 and all(x['result'] == 'timeout' and x['checker'] == 'None' for x in ref['r1901'])
    assert len(ref['over']) == 17

    cases = []
    tmp = Path(tempfile.mkdtemp(prefix='j26-05-'))
    try:
        def ctrl(name, edits, must):
            d = tmp / f'case{len(cases)}'
            shutil.copytree(TABLES, d)
            rows = list(csv.DictReader(io.StringIO((d / 'coverage.csv').read_text())))
            for rid, field, old, new in edits:
                r = next(x for x in rows if x['id'] == rid)
                assert old in r[field], (rid, field, r[field])
                r[field] = r[field].replace(old, new, 1) if old else new
            with (d / 'coverage.csv').open('w', newline='') as fh:
                w = csv.DictWriter(fh, list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
            probs = check(d, ref)
            assert bool(probs) == bool(must), (name, probs)
            for m in must:
                assert any(m in x for x in probs), (name, m, probs)
            cases.append(dict(case=name, rejected=bool(probs), problems=probs))

        d97 = 'd9748eb30378b8eb'
        k22 = next(t['id'] for t in rc if t['comparison'] == 'missing')
        ctrl('positive: unchanged copy', [], [])
        ctrl(f'invented comparison: {k22} (pooled, no other arm) given an unpaired other-arm certified observation',
             [(k22, 'comparison', 'missing', 'other arm, same log (unpaired)'),
              (k22, 'comparison_observation', '', 'k20-22-replay-cpu/run.json $.y2018.rows[0] v7j certified 0.7')],
             [f"{k22} comparison: table 'other arm, same log (unpaired)'; records 'missing'"])
        ctrl('invented comparison: exclusion 02870 given a paired observation',
             [('02870', 'comparison', 'not applicable (no timing call)', 'paired, same run')],
             ["02870 comparison: table 'paired, same run'"])
        ctrl('invented comparison: copied K20-21 values for 4779d39ea2f2b052 shown as a pair in the same run',
             [('4779d39ea2f2b052', 'comparison', 'copied into the row (other run)', 'paired, same run'),
              ('4779d39ea2f2b052', 'comparison_same_fields', 'False', 'True')],
             ["4779d39ea2f2b052 comparison: table 'paired, same run'; records 'copied into the row (other run)'"])
        ctrl('erased timeout: d9748eb3 shown as missing (r1901 timeouts dropped)',
             [(d97, 'comparison_observation', '', 'missing: no row in the eight timing logs'),
              (d97, 'timing_missing', 'did not finish', 'no timing row')],
             [f'{d97} timing_missing', f'{d97} comparison_observation'])
        ctrl("erased timeout: 'did not finish' dropped from 02870",
             [('02870', 'timing_missing', 'over 10 s;did not finish', 'over 10 s')],
             ["02870 timing_missing: table 'over 10 s;X251: other evidence'"])
        ctrl("erased timeout: 02401's comparator timeout shown as 'timeout 10.0'",
             [('02401', 'comparison_observation', PLACEHOLDER, '10.0')],
             ['02401 comparison_observation'])
        ctrl('erased timeout: a copied K20-21 timeout shown as "cpu": "10.0"',
             [('abd18d3ca409479a', 'comparison_observation', '"10.0 (placeholder, no time)"', '"10.0"')],
             ['abd18d3ca409479a comparison_observation'])
        ctrl('erased comparison: 02582 other-arm observation removed (shown as missing)',
             [('02582', 'comparison', 'other arm, same log (unpaired)', 'missing'),
              ('02582', 'comparison_observation', '', ''), ('02582', 'comparison_same_fields', 'True', 'False')],
             ["02582 comparison: table 'missing'"])
        ctrl('overrun dropped: the last s19-02 row removed from 02870',
             [('02870', 'comparison_observation', '; s19-02-quiet/runs.jsonl line 25 $ worker_cpu 8.537 + checker '
               '3.487 = 12.024', '')], ['02870 comparison_observation'])
        ctrl('overrun re-summed: 01257 10.135 shown as 9.135',
             [('01257', 'comparison_observation', '= 10.135', '= 9.135')], ['01257 comparison_observation'])
    finally:
        shutil.rmtree(tmp)
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())} == real

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'exclusions.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, ['id', 'verdict', 'source', 'category', 'reasons', 'over_rows', 'unfinished_rows',
                                'unfinished_by_log'], lineterminator='\n')
        w.writeheader()
        for t in sorted(ex, key=lambda t: t['id']):
            w.writerow(dict(id=t['id'], verdict=t['verdict'], source=t['source'], category=t['category'],
                            reasons=';'.join(t['reasons']), over_rows=';'.join(t['over_rows']),
                            unfinished_rows=len(t['unfinished_rows']),
                            unfinished_by_log=json.dumps(t['unfinished_by_log'], sort_keys=True)))
    with (OUT / 'comparisons.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, ['id', 'verdict', 'source', 'call', 'comparison', 'other_arm_rows', 'chosen',
                                'copied_fields'], lineterminator='\n')
        w.writeheader()
        for t in sorted(rc, key=lambda t: t['id']):
            w.writerow(dict(id=t['id'], verdict=t['verdict'], source=t['source'], call=t['call'],
                            comparison=t['comparison'], other_arm_rows=';'.join(t['other_arm_rows']),
                            chosen=t['chosen'], copied_fields=';'.join(t['copied_fields'])))
    summary = dict(
        exclusions=dict(Counter(f"{t['category']} {t['verdict']}" for t in ex)),
        reasons=dict(Counter(x for t in ex for x in t['reasons'])),
        comparisons=dict(Counter(t['comparison'] for t in rc)),
        unpaired_other_arm_rows=sum(len(t['other_arm_rows']) for t in rc
                                    if t['comparison'] == 'other arm, same log (unpaired)'),
        over_rows={f'{k[0]}, {k[1]}': n for k, n in sorted(Counter(
            (o['population'], 'original has a recorded call' if o['recorded_call_exists'] else 'original excluded')
            for o in ref['over']).items())})
    (OUT / 'traced.json').write_text(json.dumps(dict(
        task='J26-05', modules=MODULES, inputs=PINS, tables=TABLE_PINS, summary=summary, r1901=ref['r1901'],
        over_rows=ref['over']), indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='J26-05', tables_digests=real, tables_unchanged=True,
                                                       cases=cases), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, sort_keys=True))
    for c in cases:
        print(' ', 'REJECT' if c['rejected'] else 'pass  ', c['case'], '|', (c['problems'] or [''])[0][:90])


if __name__ == '__main__':
    main()
