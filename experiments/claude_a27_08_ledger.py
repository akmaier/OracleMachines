"""A27-08: one compact reader check and a claim ledger for the archive coverage report.
Ledger: one row per denominator with its value, its basis and the evidence that reproduces it:
  raw          recomputed here from the raw rows of the eight history-pinned logs (I26-01 census and I26-04 rows via
               K26-04 load_inputs; J26-02 / L26-02 and J26-05 / L26-03 references; K26-04 derive; A27-05 census)
  raw + prior  a raw count split by a prior accepted classification (named in the row)
  prior        a prior accepted result, read from its pinned table and not recomputed here
and a list of claims the evidence does not support. Every row is computed afresh on each run; nothing is copied.
Read-only reader check (writes nothing in the repository; exit 0 all agree, 1 a check failed or differs,
2 evidence unavailable):
  python3 -B -m experiments.claude_a27_08_ledger --check
It rebuilds the ledger in a temporary directory and compares it byte for byte with the committed one, and runs the
supporting checks with their outputs redirected to temporary directories, comparing each with its committed output:
L26-06 report --check; A27-01 saved record; A27-02 named checks; A27-03 linked tables; A27-04 links; A27-05 exits and
A27-06 union (output directory redirected).
Build: python3 -B -m experiments.claude_a27_08_ledger  (writes ledger.csv, ledger.json, then traces the --check
command and writes dependencies.json: every tracked file and historical reference it reads)
Outputs: experiments/results/a27-08-ledger/{ledger.csv, ledger.json, dependencies.json}
Written by Opus (Claude Opus 5.5) for todo.md task A27-08.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {
    'experiments/claude_k26_04_eligibility.py': 'a4d9f7706d1d93a9f86aaa5847859e2fb6b2614544e94083de879106ee17a0e7',
    'experiments/claude_i26_04_explicit_pairs.py': 'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da',
    'experiments/claude_l26_02_categories.py': 'f2cb89e89ae40c8375d638067a915f3c17df84875202fa8a32fb02d4919c959c',
    'experiments/claude_l26_03_exclusions.py': '3488cce4c8fd5b3176267fe678b45491d0f64c818a45df1c41993c4ecda9d08e',
    'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d',
    'experiments/claude_l26_06_report.py': '29b38c47823b19915f65f40fab0faebd95625694c61643866605b56bce0aea82',
    'experiments/claude_a27_01_record.py': 'cf69aa02431e008d9f67b4a32eabf9e9e8cd88f923933f5e8ef154c92d6b4bee',
    'experiments/claude_a27_02_checks.py': '3a2bcaa74628dcb52f216ea9bcefc2d2f52547a214d8a3d3d2e63e82c245a0b3',
    'experiments/claude_a27_03_tables.py': '2096bd987f780be04b826dfd16d173e6d8295873eef01bead595660603110acf',
    'experiments/claude_a27_04_links.py': '41458b0c6f3023f29a6a96af304df65517547298e8ed7a784dcb23d613bcec95',
    'experiments/claude_a27_05_exits.py': 'ab595441378f45d6333a38210df0a04e2fd9388bcc4ee036bb2e58846ebc714c',
    'experiments/claude_a27_06_union.py': '2f3b2f316021afd52843a39e8cc0e966dcf554d0319ce067bd52a563a5ff2436',
}
R = Path('experiments/results')
OUT = R / 'a27-08-ledger'
LEDGER = ('ledger.csv', 'ledger.json')
PINS = {'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'i26-07-corrected-tables/unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974',
        'i26-07-corrected-tables/outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0',
        'k26-01-complete-changes/changes.csv': '5774895a6e286e56ffa27d8833c3f8282bebe14882674bdd60e9a11491a9662e',
        'a27-06-union/counts.json': 'ecae578b95cad73e51df2e9df675253322e260d8c1de9d33de305bb73b71eb9b'}
# supporting checks: (module args with '{out}', committed output directory, outputs compared, exit expected)
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); m.main()')
SUPPORT = {
    'L26-06 report --check': (['-m', 'experiments.claude_l26_06_report', '--check'], None, ()),
    'A27-01 saved record': (['-m', 'experiments.claude_a27_01_record', '--out', '{out}'], 'a27-01-record',
                            ('report.csv', 'report.json')),
    'A27-02 named checks': (['-m', 'experiments.claude_a27_02_checks', '--out', '{out}'], 'a27-02-checks',
                            ('checks.csv', 'claims.csv')),
    'A27-03 linked tables': (['-m', 'experiments.claude_a27_03_tables', '--out', '{out}'], 'a27-03-tables',
                             ('tables.csv', 'findings.json')),
    'A27-04 links': (['-m', 'experiments.claude_a27_04_links', '--out', '{out}'], 'a27-04-links',
                     ('links.csv', 'files.csv', 'summary.json')),
    'A27-05 exits': (['-c', REDIRECT, 'experiments.claude_a27_05_exits', '{out}'], 'a27-05-exits',
                     ('exits.csv', 'unmatched.csv', 'summary.json', 'controls.json')),
    'A27-06 union': (['-c', REDIRECT, 'experiments.claude_a27_06_union', '{out}'], 'a27-06-union',
                     ('union.csv', 'counts.json', 'controls.json')),
}
UNSUPPORTED = [
    ('a coverage or success rate for arbitrary inputs',
     'every count is on a fixed historical archive (312 checked originals); A27-06 derives no rate'),
    ('a matched speed comparison or speedup on any input',
     'no selected call has a qualifying comparison (0 of 215) and no explicit pair qualifies (0 of 60)'),
    ('a timing claim from the five clean exits',
     'they are on calls without a verified receipt (the 30); their originals are timed by other calls, which '
     'record no exit'),
    ('checked answers for the 22 unresolved X251 labels or the 12 AS9 inputs',
     'both enter only as labels (no checked file; manifest labels)'),
    ('authentication of the 30 unmatched in-budget calls by their own receipts',
     'I26-02 finds no verified record for them'),
    ('that L26-08 recomputed the five clean exits',
     'L26-08 carried the five from the Dec 25 noon review; A27-05 recomputes it from the raw rows'),
    ('that any exit count other than the five rests on a recorded exit',
     'the 215 selected, 16 serial and 120 pair sides have no exit record; 31 of the 38 records are SIGXCPU kills'),
]


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def split(rows, key='verdict'):
    c = Counter(r[key] for r in rows)
    return dict(SAT=c['SAT'], UNSAT=c['UNSAT'])


def ledger():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_a27_05_exits as a5
    from experiments import claude_i26_04_explicit_pairs as i4
    from experiments import claude_k26_04_eligibility as k4
    from experiments import claude_l26_02_categories as l2
    from experiments import claude_l26_03_exclusions as l3
    raw, positions, archive, as9, sel = k4.load_inputs()
    ref, _ = l2.reference()
    _, _, ex, _ = l3.reference()
    pairs, _, problems = i4.check(raw, positions)
    assert not problems
    pair_rows, sel_rows, _, _ = k4.derive(raw, positions, archive, as9, sel)
    relation = {r['position']: r['relation'] for r in csv.DictReader(io.StringIO(
        pinned('i26-02-verified-vs-selected/positions.csv').decode()))}
    selected = set(sel.values())
    serial = {o['call'] for o in ref.values() if o['call'] and o['mode'] == 'serial'}
    sides = {r['position'] for _, rs, _ in pairs for r in rs}
    exits, fit, unmatched, ec = a5.census(raw, positions, archive, selected, serial, sides, relation)
    union = json.loads(pinned('a27-06-union/counts.json'))
    unres = list(csv.DictReader(io.StringIO(pinned('i26-07-corrected-tables/unresolved.csv').decode())))
    outside = list(csv.DictReader(io.StringIO(pinned('i26-07-corrected-tables/outside_312.csv').decode())))
    changes = list(csv.DictReader(io.StringIO(pinned('k26-01-complete-changes/changes.csv').decode())))

    chk = [p for p in positions.values() if p['digest'] in archive]
    a9 = [p for p in positions.values() if p['digest'] in as9]
    cls = Counter(p['cls'] for p in positions.values())
    timed = [o for o in ref.values() if o['call']]
    untimed = [o for o in ref.values() if not o['call']]
    reasons = Counter(x for t in ex.values() for x in t['reasons'])
    over = [p for p in chk if p['cls'] == 'over']
    kinds = Counter(o['kind'] for o in timed)
    on = [p for p in pair_rows if p['population'] == 'checked']
    clean_fit = [r for r in exits if r['position'] in fit and r['bound']]
    raw_ev = 'eight history-pinned logs via K26-04 load_inputs (I26-01 census, I26-04 rows)'
    rows = [
        ('positions in the eight timing logs', len(positions), '', '', 'raw',
         f"fit {cls['fit']}, over {cls['over']}, timeout {cls['timeout']}, deadline {cls['deadline']}", raw_ev),
        ('positions on checked originals', len(chk), '', '', 'raw',
         f"on {len({p['digest'] for p in chk})} originals; AS9 {len(a9)} on {len({p['digest'] for p in a9})} "
         'inputs', raw_ev),
        ('in-budget (fit) positions on checked originals', len(fit), '', '', 'raw',
         f"on {len({positions[a]['digest'] for a in fit})} originals", raw_ev),
        ('checked originals', len(ref), *split(ref.values()).values(), 'prior',
         'answers replayed (Dec 24 noon review); verdicts from U24-08 / L22-04', 'U24-08 archive_table.json'),
        ('checked originals with a qualifying in-budget call', len(timed), *split(timed).values(), 'raw',
         'a fit row on the digest under 10 s (clock + checker); the selected position is F25-08\'s',
         'J26-02 reference via L26-02 reference()'),
        ('checked originals without a qualifying time', len(untimed), *split(untimed).values(), 'raw',
         f"{sum(reasons.values())} reason memberships: " + ', '.join(f'{k} {n}' for k, n in sorted(reasons.items())),
         'J26-05 reference via L26-03 reference()'),
        ('timed originals by checker reading', len(timed), '', '', 'raw',
         ', '.join(f"{m} {n} ({split([o for o in timed if o['mode'] == m])['SAT']} / "
                   f"{split([o for o in timed if o['mode'] == m])['UNSAT']})"
                   for m, n in sorted(Counter(o['mode'] for o in timed).items())),
         'producing driver at the log\'s commit (J26-02 reference)'),
        ('over-budget positions on checked originals', len(over), '', '', 'raw',
         f"on {len({p['digest'] for p in over})} originals", raw_ev),
        ('comparisons of the selected calls', len(sel_rows), '', '', 'raw',
         ', '.join(f'{k} {n}' for k, n in sorted(kinds.items())) +
         f"; eligible {sum(r['eligible'] for r in sel_rows)}", 'K26-04 derive'),
        ('explicit pairs', len(pair_rows), '', '', 'raw',
         f"on checked {len(on)} ({len({p['original'] for p in on})} originals), AS9 "
         f"{sum(p['population'] == 'AS9' for p in pair_rows)}; two completed sides on checked "
         f"{sum(p['both_completed'] for p in on)}; eligible {sum(p['eligible'] for p in pair_rows)}",
         'I26-04 check; K26-04 derive'),
        ('exit records in the eight logs', len(exits), '', '', 'raw',
         f"clean {sum(r['clean'] for r in exits)}; signal 24 {sum(r['signal'] == 24 for r in exits)}",
         'A27-05 census'),
        ('clean exits bound to their rows among the in-budget checked positions', len(clean_fit),
         *split(clean_fit).values(), 'raw',
         'final event digest = row input, return code 0, no signal, certified, answer = verdict',
         'A27-05 census'),
        ('in-budget checked positions without a verified receipt', ec['30 of the 282 without a verified receipt']
         ['positions'], '', '', 'raw + prior',
         f"of {len(fit)} (raw); receipt relation from I26-02 (accepted Dec 25); the {len(clean_fit)} clean exits are "
         f"{'all' if all(r['position'] in unmatched for r in clean_fit) else 'not all'} among them",
         'A27-05 census; I26-02 positions.csv'),
        ('exit records on the selected, serial and paired calls',
         ec['215 selected calls']['exit_records'] + ec['16 serial selected calls']['exit_records'] +
         ec['120 sides of the 60 explicit pairs']['exit_records'], '', '', 'raw',
         f"215 selected {ec['215 selected calls']['exit_records']}, 16 serial "
         f"{ec['16 serial selected calls']['exit_records']}, 120 pair sides "
         f"{ec['120 sides of the 60 explicit pairs']['exit_records']}", 'A27-05 census'),
        ('AS9 inputs outside the 312', len(as9), *[sum(r['label'].startswith(v) for r in outside)
                                                    for v in ('SAT', 'UNSAT')], 'raw + prior',
         'digests: positions not on a checked original (raw); labels from the AS9 manifest, not checked answers',
         'K26-04 load_inputs; I26-07 outside_312.csv'),
        ('unresolved X251 labels', len(unres), *[sum(r['label'] == v for r in unres) for v in ('SAT', 'UNSAT')],
         'prior', 'labels only, no checked file (P24-08)', 'I26-07 unresolved.csv'),
        ('change log entries', len(changes), '', '', 'prior',
         'complete 23-entry log; the original is the 17-entry legacy log (K26-01, K26-03; L26-01 roles)',
         'K26-01 changes.csv'),
        ('input evidence classes of the checked originals', union['populations']['checked originals']['total'],
         union['populations']['checked originals']['SAT'], union['populations']['checked originals']['UNSAT'],
         'prior', ', '.join(f"{k} {v['total']}" for k, v in
                            union['disjoint']['input evidence over all records (312)'].items()),
         'U24-08 / U24-05 classes, reconciled by A27-06 counts.json'),
    ]
    out = [dict(denominator=d, total=t, SAT=s, UNSAT=u, basis=b, detail=det, evidence=ev)
           for d, t, s, u, b, det, ev in rows]
    req = {r['denominator']: r['total'] for r in out}
    assert (req['checked originals with a qualifying in-budget call'],
            req['checked originals without a qualifying time'],
            req['in-budget checked positions without a verified receipt'],
            req['clean exits bound to their rows among the in-budget checked positions']) == (215, 97, 30, 5), req
    return out


def write(rows, d):
    d.mkdir(parents=True, exist_ok=True)
    with (d / 'ledger.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (d / 'ledger.json').write_text(json.dumps(dict(
        task='A27-08', reproduce='python3 -B -m experiments.claude_a27_08_ledger --check', modules=MODULES, pins=PINS,
        ledger=rows, basis={b: sum(r['basis'] == b for r in rows) for b in ('raw', 'raw + prior', 'prior')},
        unsupported=[dict(claim=c, why=w) for c, w in UNSUPPORTED],
        supporting_checks={k: dict(command='python3 -B ' + (' '.join(a).replace('{out}', '<temporary directory>')
                                                            if a[0] == '-m' else
                                                            f'-c <output directory redirected> {a[2]} '
                                                            '<temporary directory>'),
                                   compared=list(o)) for k, (a, _, o) in SUPPORT.items()}),
        indent=1, sort_keys=True) + '\n')


def support(tmp):
    res = {}
    for name, (args, committed, outs) in SUPPORT.items():
        out = tmp / name.replace(' ', '_')
        a = [x.replace('{out}', str(out)) for x in args]
        p = subprocess.run([sys.executable, '-B', *a], capture_output=True, text=True)
        r = dict(exit=p.returncode, traceback='Traceback' in p.stderr)
        if committed:
            r['differs'] = [f for f in outs if not (out / f).is_file() or
                            (out / f).read_bytes() != (R / committed / f).read_bytes()]
        else:
            r['says'] = (p.stdout.strip().splitlines() or [''])[-1]
        res[name] = r
    return res


def check():
    tmp = Path(tempfile.mkdtemp(prefix='a27-08-')).resolve()
    try:
        try:
            write(ledger(), tmp / 'ledger')
            diff = [f for f in LEDGER if (tmp / 'ledger' / f).read_bytes() != (OUT / f).read_bytes()]
            unavailable = None
        except subprocess.CalledProcessError as e:  # a historical reference is unavailable
            diff, unavailable = list(LEDGER), f'ledger could not be recomputed ({type(e).__name__})'
        sup = support(tmp)
    finally:
        shutil.rmtree(tmp)
    print('ledger:', unavailable or ('identical to the committed ledger' if not diff else f'differs: {diff}'))
    for k, v in sup.items():
        said = v['says'] if 'says' in v else \
            'outputs ' + ('identical' if not v['differs'] else f"differ: {v['differs']}")
        print(f"{k}: exit {v['exit']} {said}")
    if unavailable or any(v['exit'] == 2 for v in sup.values()):
        return 2
    return 1 if diff or any(v['exit'] or v.get('differs') or v['traceback'] for v in sup.values()) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_a27_08_ledger')
    ap.add_argument('--check', action='store_true', help='read-only: recompute and compare; write nothing')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    rows = ledger()
    write(rows, OUT)
    for r in rows:
        print(f"{r['basis']:12} {r['total']:>4} {r['SAT']!s:>4} {r['UNSAT']!s:>4}  {r['denominator']}: {r['detail']}")
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(subprocess.run(['git', 'ls-files', 'experiments'], capture_output=True, text=True,
                                 check=True).stdout.split('\n'))
    tmp = Path(tempfile.mkdtemp(prefix='a27-08t-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_a27_08_ledger', '--check'])
    finally:
        shutil.rmtree(tmp)
    files = sorted(set(t['opened']) & tracked)
    (OUT / 'dependencies.json').write_text(json.dumps(dict(
        task='A27-08', command='python3 -B -m experiments.claude_a27_08_ledger --check', exit=t['exit'],
        processes=t['processes'], files={f: dict(bytes=Path(f).stat().st_size,
                                                 sha256=sha256(Path(f).read_bytes()).hexdigest()) for f in files},
        count=len(files), bytes=sum(Path(f).stat().st_size for f in files), revisions=t['revisions'],
        git=t['git_subcommands']), indent=1, sort_keys=True) + '\n')
    print('--check (traced): exit', t['exit'], '|', len(files), 'files,', len(t['revisions']), 'references')
    return 0


if __name__ == '__main__':
    sys.exit(main())
