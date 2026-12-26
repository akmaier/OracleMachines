"""K26-08: one coverage and limitations row per population, from accepted evidence, with the reader's verdicts.
Each number is computed from a pinned file and, where a second accepted record gives it too, checked against that
record (the afternoon review's audit.json, the I26-07 tables.json subtotals, the K26-04 summary). Every row names its
sources (file and column or field) and the K26-06 reader stages that verify it.
Populations: checked originals; timed within 10 s (pooled and serial); untimed checked originals (disjoint
categories and overlapping reasons); comparisons of the timed calls; explicit pairs on checked originals; the 12 AS9
inputs; the 22 unresolved X251 labels; the 480 census positions; the change log.
The K26-06 reader is run on the I26-07 directory and on the complete companion and its stage lines are recorded.
Every row is written whatever the reader returns; a failing stage marks the rows it verifies as 'check failed'.
Outputs: experiments/results/k26-08-coverage/{coverage.csv, coverage.json}
Run from the repository root: python3 -B -m experiments.claude_k26_08_coverage
Written by Opus (Claude Opus 5.5) for todo.md task K26-08.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
I7 = R / 'i26-07-corrected-tables'
K1 = R / 'k26-01-complete-changes'
OUT = R / 'k26-08-coverage'
READER = 'experiments.claude_k26_06_reader'
PINS = {'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'i26-07-corrected-tables/coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
        'i26-07-corrected-tables/tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f',
        'i26-07-corrected-tables/outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0',
        'i26-07-corrected-tables/unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974',
        'k26-01-complete-changes/changes.csv': '5774895a6e286e56ffa27d8833c3f8282bebe14882674bdd60e9a11491a9662e',
        'k26-04-eligibility/selected.csv': 'daeaa846ff015b4f2e773e193f668b2fa96387e9dc39ce1ee50b303aca73c77f',
        'k26-04-eligibility/pairs.csv': 'ab34a717dd8d2772aef8a826516c7f6b0901d9155a872babdf86da85fd02639a',
        'k26-04-eligibility/summary.json': '8b87471a06d1293053c349f0d099f5299ec56e56b678703f660bb44cb0358eed',
        'cnf-opus-dec26-afternoon-review/audit.json':
        '4faa6361c9ca01d690a811a8ac9869378acfaa4fd43aec8dfc177b1d8003ef6e'}
STAGES = ('file list', 'identity', 'summary', 'answers', 'timing', 'pairs', 'exclusions', 'per-original',
          'change log', 'eligibility')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b.decode()


def table(p):
    return list(csv.DictReader(io.StringIO(pinned(p))))


def split(rows, key='verdict'):
    c = Counter(r[key] for r in rows)
    return dict(total=len(rows), SAT=c['SAT'], UNSAT=c['UNSAT'])


def fmt(c):
    return f"{c['total']} ({c['SAT']} SAT / {c['UNSAT']} UNSAT)"


def reader(args):
    p = subprocess.run([sys.executable, '-B', '-m', READER, *args], capture_output=True, text=True)
    lines = p.stdout.splitlines()
    return dict(exit=p.returncode, verdict=lines[-1] if lines else p.stderr.strip()[-200:],
                stages={x.split(':')[0]: x.split(': ', 1)[1] for x in lines if x.split(':')[0] in STAGES})


def main():
    archive = table('u24-08-archive-table/archive_table.csv')
    j2 = table('j26-02-selected-times/originals.csv')
    cov = table('i26-07-corrected-tables/coverage.csv')
    t7 = json.loads(pinned('i26-07-corrected-tables/tables.json'))
    sub, census = t7['subtotals'], t7['census']
    out312 = table('i26-07-corrected-tables/outside_312.csv')
    unres = table('i26-07-corrected-tables/unresolved.csv')
    changes = table('k26-01-complete-changes/changes.csv')
    sel = table('k26-04-eligibility/selected.csv')
    prs = table('k26-04-eligibility/pairs.csv')
    k4 = json.loads(pinned('k26-04-eligibility/summary.json'))
    audit = json.loads(pinned('cnf-opus-dec26-afternoon-review/audit.json'))

    checks = []

    def agree(name, a, b):
        checks.append(dict(check=name, a=a, b=b, agree=a == b))

    # the reader on both table sets (recorded whatever it returns)
    tmp = Path(tempfile.mkdtemp(prefix='k26-08-')).resolve()
    try:
        comp = tmp / 'companion'
        shutil.copytree(I7, comp)
        for f in ('changes.csv', 'tables.json'):
            shutil.copyfile(K1 / f, comp / f)
        runs = dict(original=reader([]), companion=reader(['--tables', str(comp)]))
    finally:
        shutil.rmtree(tmp)
    runs['companion']['verdict'] = runs['companion']['verdict'].replace(str(tmp), '<tmp>')

    def status(stages):
        bad = [s for s in stages for k in ('original', 'companion')
               if not runs[k]['stages'].get(s, '').startswith(('OK', 'LEGACY'))]
        if bad:
            return 'check failed: ' + ', '.join(sorted(set(bad)))
        legacy = [s for s in stages if runs['original']['stages'].get(s, '').startswith('LEGACY')]
        return 'verified' + ('; original: LEGACY 17-entry log, companion: complete' if legacy else '')

    rows = []

    def row(pop, counts, subsets, overlapping, disjoint, sources, stages, verifies):
        rows.append(dict(population=pop, total=counts.get('total', ''), SAT=counts.get('SAT', ''),
                         UNSAT=counts.get('UNSAT', ''), subsets=subsets, overlapping_exclusions=overlapping,
                         disjoint_remainder=disjoint, sources=sources, reader_stages=', '.join(stages),
                         reader_verifies=verifies, status=status(stages)))

    # checked originals
    checked = split(archive)
    agree('checked: U24-08 vs audit.json', [checked['SAT'], checked['UNSAT']],
          [audit['checked']['SAT'], audit['checked']['UNSAT']])
    agree('checked: U24-08 vs I26-07 subtotals', checked, sub['checked'])
    row('checked originals', checked, '', '', '',
        'u24-08-archive-table/archive_table.csv (verdict); i26-07 tables.json subtotals.checked',
        ['identity', 'summary', 'answers'],
        'one row per original with ID, source digest and verdict from U24-08; answers from the U24-08 replay record')

    # timed within 10 s, pooled and serial
    timed = [r for r in j2 if r['timing_category'] == 'within 10 s']
    pooled = [r for r in timed if r['timing'].endswith('pooled')]
    serial = [r for r in timed if r['timing'].endswith('serial')]
    assert len(pooled) + len(serial) == len(timed)
    agree('timed: J26-02 vs audit.json', [split(timed)['SAT'], split(timed)['UNSAT']],
          [audit['timed']['SAT'], audit['timed']['UNSAT']])
    agree('timed: J26-02 vs I26-07 subtotals', split(timed), sub['timed'])
    agree('timed: J26-02 vs K26-04 selected', split(timed), split(sel))
    row('timed within 10 s (selected call, clock + checker)', split(timed),
        f'pooled {fmt(split(pooled))}; serial {fmt(split(serial))}', '', '',
        'j26-02-selected-times/originals.csv (timing_category, timing); f25-08 companion.csv (position)',
        ['timing'],
        'the selected call, its printed clock + checker sum, the serial or pooled label from the driver at the '
        "log's commit, the timing logs and the category")

    # untimed checked originals
    untimed = [r for r in cov if r['timing_category'] != 'within 10 s']
    cats = {k: split([r for r in untimed if r['timing_category'] == k])
            for k in ('missing', 'completed over budget', 'unfinished only')}
    reasons = sorted({x for r in untimed for x in r['timing_missing'].split(';') if x})
    over = {k: split([r for r in untimed if k in r['timing_missing'].split(';')]) for k in reasons}
    combos = Counter(r['timing_missing'] for r in untimed)
    agree('untimed categories vs audit.json other', {k: v['total'] for k, v in cats.items()}, audit['other'])
    for k in reasons:
        agree(f'reason {k!r} vs I26-07 subtotals', over[k], sub[f'reason: {k}'])
    row('checked originals without a qualifying time', split(untimed),
        '; '.join(f'{k} {fmt(v)}' for k, v in cats.items()),
        '; '.join(f'{k} {v["total"]}' for k, v in over.items()),
        '; '.join(f'{k}: {n}' for k, n in sorted(combos.items())),
        'i26-07-corrected-tables/coverage.csv (timing_category, timing_missing); tables.json subtotals reason: *',
        ['timing', 'exclusions'],
        'each exclusion and its reasons against the raw rows of the eight logs (J26-05); the category (J26-02)')

    # comparisons of the timed calls
    kinds = Counter(r['comparator_kind'] for r in sel)
    ex = k4['selected']['exclusions']
    agree('comparator kinds: K26-04 vs audit.json',
          sorted(kinds.values()), sorted(audit['comparisons'].values()))
    agree('eligible comparisons: K26-04 vs I26-07 subtotals', ex['eligible'], sub['comparison_qualifies'])
    row('comparisons of the timed calls', dict(split(sel), eligible=ex['eligible']),
        '; '.join(f'{k} {fmt(split([r for r in sel if r["comparator_kind"] == k]))}' for k in
                  ('paired', 'unpaired', 'copied', 'missing')) + f"; eligible {ex['eligible']}",
        '; '.join(f'{k} {n}' for k, n in ex['by_requirement_overlapping'].items() if n),
        '; '.join(f'{k}: {n}' for k, n in ex['combinations'].items()),
        'k26-04-eligibility/selected.csv (comparator_kind, missing, eligible); summary.json selected.exclusions',
        ['pairs', 'exclusions', 'eligibility'],
        'both endpoints of every named comparator (J26-01); eligibility derived from raw pairs, costs, loads and '
        'exits before the stored flag is read (K26-04)')

    # explicit pairs on checked originals
    on = [p for p in prs if p['population'] == 'checked']
    by_orig = {p['original']: p['verdict'] for p in on}
    agree('pairs on checked: K26-04 vs I26-07 subtotals', len(on), sub['explicit_pairs_on_312'])
    row('explicit pairs on checked originals',
        dict(total=len(on), SAT=sum(p['verdict'] == 'SAT' for p in on), UNSAT=sum(p['verdict'] == 'UNSAT' for p in on)),
        f"{len(by_orig)} originals ({Counter(by_orig.values())['SAT']} SAT / {Counter(by_orig.values())['UNSAT']} "
        f"UNSAT); outcomes " + ', '.join(f'{k} {n}' for k, n in sorted(Counter(p['outcome'] for p in on).items()))
        + f"; two completed sides {sum(p['both_completed'] == 'True' for p in on)}; eligible "
          f"{sum(p['eligible'] == 'True' for p in on)}",
        '; '.join(f'{k} {n}' for k, n in k4['pairs']['checked']['by_requirement_overlapping'].items() if n), '',
        'k26-04-eligibility/pairs.csv (population, outcome, missing, eligible)',
        ['pairs', 'per-original', 'eligibility'],
        'pair identity and counts per original (J26-01, I26-08); eligibility per pair (K26-04)')

    # AS9 inputs
    off = [p for p in prs if p['population'] == 'AS9']
    lab = Counter(r['label'].split()[0] for r in out312)
    agree('AS9 inputs: outside_312.csv vs tables.json', len(out312), t7['outside_312']['as9_inputs'])
    agree('AS9 fit positions: outside_312.csv vs census', sum(int(r['fit']) for r in out312),
          census['fit_outside_312'])
    row('AS9 inputs outside the 312 (manifest labels, not checked answers)',
        dict(total=len(out312), SAT=lab['SAT'], UNSAT=lab['UNSAT']),
        f"{sum(int(r['rows']) for r in out312)} T19-15 rows ({sum(int(r['fit']) for r in out312)} fit, "
        f"{sum(int(r['timeout']) for r in out312)} timeout); {len(off)} pairs (" +
        ', '.join(f'{k} {n}' for k, n in sorted(Counter(p['outcome'] for p in off).items())) +
        f"); eligible {sum(p['eligible'] == 'True' for p in off)}",
        '; '.join(f'{k} {n}' for k, n in k4['pairs']['as9']['by_requirement_overlapping'].items() if n), '',
        'i26-07-corrected-tables/outside_312.csv (label, rows, fit, timeout, explicit_pairs); k26-04 pairs.csv',
        ['identity', 'summary', 'per-original', 'eligibility'],
        'digests from the AS9 manifest by position, row and pair counts per input; the kind column is fixed wording')

    # unresolved X251 labels
    ul = split(unres, 'label')
    agree('unresolved: unresolved.csv vs tables.json', [ul['total'], ul['SAT'], ul['UNSAT']],
          [t7['outside_312']['unresolved'], t7['outside_312']['unresolved_labels']['SAT'],
           t7['outside_312']['unresolved_labels']['UNSAT']])
    row('unresolved X251 labels (no checked file)', ul,
        'checked answer: ' + ', '.join(sorted({r['checked_answer'] for r in unres})) + '; timing: ' +
        ', '.join(sorted({r['timing'] for r in unres})), '', '',
        'i26-07-corrected-tables/unresolved.csv (label, checked_answer, timing, comparison); P24-08',
        ['identity'],
        'IDs and labels against P24-08 and the row count; checked_answer, timing and comparison are fixed wording')

    # census positions
    row('positions in the eight timing logs', dict(total=census['total']),
        ', '.join(f'{k} {census[k]}' for k in ('fit_on_checked', 'fit_outside_312', 'over', 'timeout', 'deadline')),
        '', '', 'i26-07-corrected-tables/tables.json census (I26-01 positions)', ['summary'],
        'every census count rebuilt from the raw rows (J26-04)')

    # change log
    row('change log entries (frozen H26 -> corrected)', dict(total=len(changes)),
        f"K26-01 complete {len(changes)}; I26-07 legacy {audit['entries']}", '', '',
        'k26-01-complete-changes/changes.csv; i26-07-corrected-tables/changes.csv',
        ['change log'], 'each entry bound to its archived observation or summary with a generated explanation '
                        '(K26-03); exit 0 complete, exit 4 legacy')

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'coverage.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (OUT / 'coverage.json').write_text(json.dumps(dict(
        task='K26-08', inputs=PINS, reader=dict(command=f'python3 -B -m {READER} [--tables DIR]', runs=runs),
        cross_checks=checks, all_cross_checks_agree=all(c['agree'] for c in checks), rows=rows),
        indent=1, sort_keys=True) + '\n')
    for r in rows:
        print(r['population'], '|', r['total'], r['SAT'], r['UNSAT'], '|', r['status'])
    print('cross-checks', sum(c['agree'] for c in checks), '/', len(checks), '| reader',
          {k: v['exit'] for k, v in runs.items()})
    for c in checks:
        if not c['agree']:
            print('DISAGREE', c)


if __name__ == '__main__':
    main()
