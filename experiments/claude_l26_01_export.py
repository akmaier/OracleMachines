"""L26-01: the K26-08 coverage export with each reader input assembled once and checked against its role.
The evening review found that K26-08 took the change count from the pinned K26-01 CSV, accepted LEGACY or OK for both
reader runs and described the second run with the first one's verdict, so two legacy reads were exported as
'companion: complete'. Here each input directory is assembled once in a temporary directory, and its file
identities, entry count, reader exit and stage lines all come from that same directory:
  original   = a copy of --original (default: the I26-07 directory)
  companion  = a copy of --original with changes.csv and tables.json from --companion-changes (default: K26-01)
Each role has an expected identity: original = the reviewed 17-entry I26-07 files, reader exit 4 and change log
LEGACY; companion = the four I26-07 data CSVs with the K26-01 changes.csv and tables.json, exit 0 and change log OK
(complete). The change-log row is 'verified' only if both role checks pass; the companion is called complete only on
exit 0 with a complete change-log stage and the K26-01 files. Data rows are read from the assembled original and
require their reader stages to pass in both runs and the data CSVs to be the reviewed I26-07 bytes. If the reader
reports INCOMPLETE (exit 2) the rows are 'unavailable', not 'check failed'. Rows are written whatever happens.
Population numbers are derived as in K26-08 (its split, fmt, STAGES and PINS imported unchanged, sha pinned).
Outputs: --out (default experiments/results/l26-01-export/){coverage.csv, coverage.json}
Exit: 0 every row verified, 1 a check failed, 2 the reader could not check (history or a source unavailable).
Run from the repository root: python3 -B -m experiments.claude_l26_01_export [--original DIR]
  [--companion-changes DIR] [--out DIR]
Written by Opus (Claude Opus 5.5) for todo.md task L26-01.
"""
import argparse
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

MODULES = {'experiments/claude_k26_08_coverage.py': '6349cb55ffc603f2d978678015c90a39603821d50244d8cdd3ae2e67f090629b',
           'experiments/claude_k26_06_reader.py': 'acbabefa6b6bdb7acdbe2d9dc9d50f02d019c954ea618d596506ed47de079760'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments.claude_k26_08_coverage import PINS, R, READER, STAGES, fmt, split  # noqa: E402

I7 = R / 'i26-07-corrected-tables'
K1 = R / 'k26-01-complete-changes'
OUT = R / 'l26-01-export'
DATA = {'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
        'positions.csv': '5863ea8c58467cde865ea72fd8f3f3eb3480d23255c9d85101bca5d05bc045c2',
        'outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0',
        'unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974'}
ROLES = {
    'original': dict(exit=4, verdict='LEGACY', change_log='LEGACY', entries=17, label='LEGACY 17-entry log',
                     files=dict(DATA, **{
                         'changes.csv': 'f39dcc1cc9255e4d5a12dd0c71b8c2d0101643109d858713677fa35875299cd9',
                         'tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f'})),
    'companion': dict(exit=0, verdict='OK', change_log='OK (complete', entries=23, label='complete 23-entry log',
                      files=dict(DATA, **{
                          'changes.csv': '5774895a6e286e56ffa27d8833c3f8282bebe14882674bdd60e9a11491a9662e',
                          'tables.json': '12b376bd50b1b6f8e3850a1fd99b0e0becd0194c05c2cda2088f1cd6ede75aab'}))}
GATES = ('file list', 'identity', 'summary')
INCOMPLETE = 2


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b.decode()


def rows_of(text):
    return list(csv.DictReader(io.StringIO(text)))


def identities(d):
    return {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(d.iterdir()) if f.is_file()}


def entries(d):
    f = d / 'changes.csv'
    return len(rows_of(f.read_text())) if f.is_file() else None


def read(d, tmp):
    p = subprocess.run([sys.executable, '-B', '-m', READER, '--tables', str(d)], capture_output=True, text=True)
    lines = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
    return dict(exit=p.returncode, verdict=lines[-1] if lines else p.stderr.strip().replace(str(tmp), '<tmp>')[-200:],
                stages={x.split(':')[0]: x.split(': ', 1)[1] for x in lines if x.split(':')[0] in STAGES})


def role_check(role, got):
    """Mismatches between an assembled input and its role, from that directory's own files and reader run."""
    want, bad = ROLES[role], []
    if got['exit'] != want['exit']:
        bad.append(f"reader exit {got['exit']} (expected {want['exit']})")
    if not got['verdict'].startswith(want['verdict'] + ':'):
        bad.append(f"verdict {got['verdict'].split(':')[0]!r} (expected {want['verdict']!r})")
    cl = got['stages'].get('change log', 'absent')
    if not cl.startswith(want['change_log']):
        bad.append(f"change log stage {cl.split(' (')[0]!r} (expected {want['change_log'].split(' (')[0]!r})")
    if got['entries'] != want['entries']:
        bad.append(f"{got['entries']} change entries (expected {want['entries']})")
    if set(got['files']) != set(want['files']):
        bad.append(f"file set {sorted(got['files'])} (expected {sorted(want['files'])})")
    for f in sorted(set(got['files']) & set(want['files'])):
        if got['files'][f] != want['files'][f]:
            bad.append(f"{f} {got['files'][f][:8]} (expected {want['files'][f][:8]})")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_l26_01_export')
    ap.add_argument('--original', type=Path, default=I7)
    ap.add_argument('--companion-changes', type=Path, default=K1)
    ap.add_argument('--out', type=Path, default=OUT)
    a = ap.parse_args(argv)

    archive = rows_of(pinned('u24-08-archive-table/archive_table.csv'))
    j2 = rows_of(pinned('j26-02-selected-times/originals.csv'))
    sel = rows_of(pinned('k26-04-eligibility/selected.csv'))
    prs = rows_of(pinned('k26-04-eligibility/pairs.csv'))
    k4 = json.loads(pinned('k26-04-eligibility/summary.json'))
    audit = json.loads(pinned('cnf-opus-dec26-afternoon-review/audit.json'))

    # assemble each input once; identities, counts, the reader run and the data rows all use that directory
    tmp = Path(tempfile.mkdtemp(prefix='l26-01-')).resolve()
    try:
        dirs = dict(original=tmp / 'original', companion=tmp / 'companion')
        shutil.copytree(a.original, dirs['original'])
        shutil.copytree(a.original, dirs['companion'])
        for f in ('changes.csv', 'tables.json'):
            src = a.companion_changes / f
            if src.is_file():
                shutil.copyfile(src, dirs['companion'] / f)
            else:
                (dirs['companion'] / f).unlink(missing_ok=True)
        inputs = {}
        for role, d in dirs.items():
            before = identities(d)
            got = dict(files=before, entries=entries(d), **read(d, tmp))
            assert identities(d) == before, f'the reader changed the {role} input'
            got['role_check'] = role_check(role, got)
            inputs[role] = got
        od = dirs['original']
        text = {f: (od / f).read_text() if (od / f).is_file() else '' for f in (*DATA, 'tables.json')}
    finally:
        shutil.rmtree(tmp)

    cov, out312, unres = (rows_of(text[f]) for f in ('coverage.csv', 'outside_312.csv', 'unresolved.csv'))
    try:
        t7 = json.loads(text['tables.json'])
        sub, census = t7['subtotals'], t7['census']
    except (ValueError, KeyError):
        t7, sub, census = {}, {}, {}
    data_ok = all(inputs[r]['files'].get(f) == h for r in inputs for f, h in DATA.items())
    unavailable = [r for r in inputs if inputs[r]['exit'] == INCOMPLETE]

    checks = []

    def agree(name, x, y):
        checks.append(dict(check=name, a=x, b=y, agree=x == y))

    def ok(role, stage):
        s = inputs[role]['stages'].get(stage, '')
        return s.startswith(('OK', 'LEGACY')) if stage == 'change log' and role == 'original' else s.startswith('OK')

    def status(stages):
        if unavailable:
            return 'unavailable: reader INCOMPLETE (exit 2) on ' + ', '.join(unavailable)
        bad = [f'{s} ({r}{"" if not inputs[r]["stages"].get(s, "NOT").startswith("NOT") else ", not checked"})'
               for r in inputs
               for s in (*GATES, *stages) if s in STAGES and not ok(r, s)]
        if 'change log' in stages:
            bad += [f'{r} role: ' + '; '.join(inputs[r]['role_check']) for r in inputs if inputs[r]['role_check']]
        elif not data_ok:
            bad.append('data CSVs are not the reviewed I26-07 files')
        return 'check failed: ' + ', '.join(dict.fromkeys(bad)) if bad else 'verified'

    rows = []

    def row(pop, counts, subsets, overlapping, disjoint, sources, stages, verifies):
        rows.append(dict(population=pop, total=counts.get('total', ''), SAT=counts.get('SAT', ''),
                         UNSAT=counts.get('UNSAT', ''), subsets=subsets, overlapping_exclusions=overlapping,
                         disjoint_remainder=disjoint, sources=sources, reader_stages=', '.join(stages),
                         reader_verifies=verifies, status=status(stages)))

    def get(d, *keys):
        for k in keys:
            d = d.get(k, {}) if isinstance(d, dict) else {}
        return d

    # checked originals
    checked = split(archive)
    agree('checked: U24-08 vs audit.json', [checked['SAT'], checked['UNSAT']],
          [audit['checked']['SAT'], audit['checked']['UNSAT']])
    agree('checked: U24-08 vs I26-07 subtotals', checked, get(sub, 'checked'))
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
    agree('timed: J26-02 vs I26-07 subtotals', split(timed), get(sub, 'timed'))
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
        agree(f'reason {k!r} vs I26-07 subtotals', over[k], get(sub, f'reason: {k}'))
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
    agree('eligible comparisons: K26-04 vs I26-07 subtotals', ex['eligible'], get(sub, 'comparison_qualifies'))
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
    agree('pairs on checked: K26-04 vs I26-07 subtotals', len(on), get(sub, 'explicit_pairs_on_312'))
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
    agree('AS9 inputs: outside_312.csv vs tables.json', len(out312), get(t7, 'outside_312', 'as9_inputs'))
    agree('AS9 fit positions: outside_312.csv vs census', sum(int(r['fit']) for r in out312),
          get(census, 'fit_outside_312'))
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
          [get(t7, 'outside_312', 'unresolved'), get(t7, 'outside_312', 'unresolved_labels', 'SAT'),
           get(t7, 'outside_312', 'unresolved_labels', 'UNSAT')])
    row('unresolved X251 labels (no checked file)', ul,
        'checked answer: ' + ', '.join(sorted({r['checked_answer'] for r in unres})) + '; timing: ' +
        ', '.join(sorted({r['timing'] for r in unres})), '', '',
        'i26-07-corrected-tables/unresolved.csv (label, checked_answer, timing, comparison); P24-08',
        ['identity'],
        'IDs and labels against P24-08 and the row count; checked_answer, timing and comparison are fixed wording')

    # census positions
    row('positions in the eight timing logs', dict(total=census.get('total', '')),
        ', '.join(f'{k} {census.get(k, "")}' for k in
                  ('fit_on_checked', 'fit_outside_312', 'over', 'timeout', 'deadline')),
        '', '', 'i26-07-corrected-tables/tables.json census (I26-01 positions)', ['summary'],
        'every census count rebuilt from the raw rows (J26-04)')

    # change log: each count and label from the directory the reader checked, under its role
    def describe(role):
        g = inputs[role]
        what = ROLES[role]['label'] if not g['role_check'] else 'not ' + ROLES[role]['label']
        return f"{role} {g['entries']} entries, exit {g['exit']}, {g['verdict'].split(':')[0]}: {what}"
    row('change log entries (frozen H26 -> corrected)', dict(total=inputs['companion']['entries']),
        '; '.join(describe(r) for r in inputs), '', '',
        'changes.csv of each assembled input: original = --original, companion = --companion-changes '
        '(default i26-07-corrected-tables, k26-01-complete-changes)',
        ['change log'], 'each entry bound to its archived observation or summary with a generated explanation '
                        '(K26-03); exit 0 complete, exit 4 legacy; each input checked against its role')

    agree('data CSVs: original vs companion input', {f: inputs['original']['files'].get(f) for f in DATA},
          {f: inputs['companion']['files'].get(f) for f in DATA})

    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / 'coverage.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (a.out / 'coverage.json').write_text(json.dumps(dict(
        task='L26-01', inputs=PINS, modules=MODULES,
        reader=dict(command=f'python3 -B -m {READER} --tables DIR', module_sha256=MODULES[f'experiments/'
                    'claude_k26_06_reader.py'], roles={r: {k: v for k, v in ROLES[r].items()} for r in ROLES},
                    runs=inputs),
        cross_checks=checks, all_cross_checks_agree=all(c['agree'] for c in checks), rows=rows),
        indent=1, sort_keys=True) + '\n')
    for r in rows:
        print(r['population'], '|', r['total'], r['SAT'], r['UNSAT'], '|', r['status'])
    for role, g in inputs.items():
        print(f"{role}: exit {g['exit']}, {g['entries']} entries, role check",
              'OK' if not g['role_check'] else '; '.join(g['role_check']))
    print('cross-checks', sum(c['agree'] for c in checks), '/', len(checks))
    for c in checks:
        if not c['agree']:
            print('DISAGREE', c['check'])
    if unavailable:
        return INCOMPLETE
    return 0 if all(r['status'] == 'verified' for r in rows) and all(c['agree'] for c in checks) else 1


if __name__ == '__main__':
    sys.exit(main())
