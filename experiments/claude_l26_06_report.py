"""L26-06: one verified coverage report with source links.
One command builds it from the accepted pieces, each imported or run unchanged and pinned by sha256:
  L26-01  the export: each reader input assembled once and checked against its role (run as a subprocess)
  L26-02  named categories (comparator kind, clock mode, timing category) by name at each verdict and by identity
  L26-03  the 97 exclusions by identity, exact reason combination and verdict
  L26-05  the claims of each population and their status (verified / not eligible / no checked answer / failed /
          unavailable)
The L26-02 and L26-03 comparisons are added to the export's named cross-checks before the claims are judged, so a
category or exclusion disagreement fails the claim it supports; if they cannot run (for example a historical reference
is unavailable), the claims they support are marked unavailable instead of verified.
Populations kept separate: 312 checked originals (215 timed, 97 without a qualifying time), the comparisons of the 215,
12 AS9 inputs, 22 unresolved labels, 480 calls in the eight logs, 60 explicit pairs (24 on checked originals, 36 on
AS9 inputs) and the change log.
Outputs: experiments/results/l26-06-report/{report.md, report.csv, report.json}
  report.md    the compact table with links to every source
  report.csv   the same rows, one line per population
  report.json  reader version, both input identities, exits, verdicts, assigned roles and role checks, all named
               cross-checks, every claim with its status, the module pins
Read-only reproduction (rebuilds in a temporary directory and compares byte for byte; writes nothing):
  python3 -B -m experiments.claude_l26_06_report --check
Build: python3 -B -m experiments.claude_l26_06_report [--out DIR]  (exit 0 all verified, 1 a check failed, 2 unavailable)
Written by Opus (Claude Opus 5.5) for todo.md task L26-06.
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

MODULES = {'experiments/claude_l26_01_export.py': '24375d14785cca9b5640548110b2af11a0753981e47693a7754713d8d1e84f15',
           'experiments/claude_l26_02_categories.py':
           'f2cb89e89ae40c8375d638067a915f3c17df84875202fa8a32fb02d4919c959c',
           'experiments/claude_l26_03_exclusions.py':
           '3488cce4c8fd5b3176267fe678b45491d0f64c818a45df1c41993c4ecda9d08e',
           'experiments/claude_l26_05_status.py': '848af7f5c518f2ea2c7cc0e3e0635cd9b7b5cb08db2db15d7de8c2d3522cb29f'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_l26_02_categories as l2  # noqa: E402
from experiments import claude_l26_03_exclusions as l3  # noqa: E402
from experiments import claude_l26_05_status as l5  # noqa: E402

R = Path('experiments/results')
OUT = R / 'l26-06-report'
OUTPUTS = ('report.md', 'report.csv', 'report.json')
PAIRS = ('k26-04-eligibility/pairs.csv', 'ab34a717dd8d2772aef8a826516c7f6b0901d9155a872babdf86da85fd02639a')
CMD = 'python3 -B -m experiments.claude_l26_06_report --check'
NAMED = ('comparator kinds', 'timed:', 'untimed categories')  # claim prefixes the L26-02 and L26-03 checks support


def link(p):
    """A source link relative to the report directory."""
    return f'[`{p}`](../{p})'


def named_checks():
    """L26-02 and L26-03 comparisons as named cross-checks (prefixes match the L26-05 claims they support)."""
    ref, pos = l2.reference()
    res = l2.check({n: p for n, (p, _) in l2.RECORDS.items()}, ref, pos)
    prefix = {'kind': 'comparator kinds', 'mode': 'timed:', 'timing_category': 'untimed categories'}
    checks = []
    for key, levels in sorted(res.items()):
        rec, cat = key.rsplit(' ', 1)
        found = {lv: f for lv, f in levels.items() if f}
        checks.append(dict(check=f'{prefix[cat]} {cat} by name at each verdict and by identity: {rec} vs raw '
                                 '(L26-02)', a=found or 'all levels agree', b='raw positions', agree=not found))
    timed = {h: o for h, o in ref.items() if o['call']}
    named = {cat: {f'{v} {vd}': sum(o[cat] == v and o['verdict'] == vd for o in pop.values())
                   for v in sorted({o[cat] for o in pop.values()}) for vd in ('SAT', 'UNSAT')}
             for cat, pop in (('kind', timed), ('mode', timed), ('timing_category', ref))}
    _, _, ex, _ = l3.reference()
    cov = list(csv.DictReader(io.StringIO((R / 'i26-07-corrected-tables/coverage.csv').read_text())))
    found = {k: v for k, v in l3.check(cov, ex).items() if v}
    checks.append(dict(check='untimed categories: exclusions by identity, reason and verdict: i26-07 coverage.csv '
                             'vs raw (L26-03)', a=found or 'all levels agree', b='raw rows', agree=not found))
    combos = Counter((';'.join(t['reasons']), t['verdict']) for t in ex.values())
    return checks, named, {f"{c.replace(';', ' + ')} ({v})": n for (c, v), n in sorted(combos.items())}


def worst(claims):
    st = [c['status'] for c in claims]
    return ('check failed' if any(s.startswith('check failed') for s in st) else
            'unavailable' if any(s.startswith('unavailable') for s in st) else 'verified')


def build(out):
    rec_dir = Path(tempfile.mkdtemp(prefix='l26-06-')).resolve()
    try:
        export_exit, rec = l5.export([], rec_dir)
    finally:
        shutil.rmtree(rec_dir)
    try:
        extra, named, combos = named_checks()
        missing = None
    except (subprocess.SubprocessError, OSError) as e:  # e.g. a historical reference is unavailable
        extra, named, combos = [], None, None
        missing = f'the L26-02 and L26-03 checks could not run ({type(e).__name__})'
    rec['cross_checks'] = rec['cross_checks'] + extra
    rows = l5.report(rec)
    if missing:  # the claims these checks support are not confirmed
        for r in rows:
            for c in r['claims']:
                if any(x.startswith(NAMED) for x in c['cross_checks']) and not c['status'].startswith('check failed'):
                    c['status'] = (c['status'] + '; ' if c['status'].startswith('unavailable') else
                                   'unavailable: ') + missing
    by = {r['population'].split(' (')[0]: r for r in rows}
    pairs = list(csv.DictReader(io.StringIO((R / PAIRS[0]).read_text())))
    assert sha256((R / PAIRS[0]).read_bytes()).hexdigest() == PAIRS[1]

    def claims(*spec):
        return [dict(c, row=k) for k, idx in spec for i, c in enumerate(by[k]['claims']) if idx is None or i in idx]

    def fmt(d, keys):
        return ', '.join(f'{k} {d[f"{k} SAT"] + d[f"{k} UNSAT"]} ({d[f"{k} SAT"]} / {d[f"{k} UNSAT"]})' for k in keys)

    ck, tm, un = by['checked originals'], by['timed within 10 s'], by['checked originals without a qualifying time']
    cp, ep, a9 = by['comparisons of the timed calls'], by['explicit pairs on checked originals'], \
        by['AS9 inputs outside the 312']
    ur, ps, cl = by['unresolved X251 labels'], by['positions in the eight timing logs'], \
        by['change log entries']
    on = [p for p in pairs if p['population'] == 'checked']
    off = [p for p in pairs if p['population'] == 'AS9']
    table = [
        dict(population='Checked originals', total=ck['total'], SAT=ck['SAT'], UNSAT=ck['UNSAT'],
             detail='one row per original; answers replayed', claims=claims(('checked originals', None)),
             sources=['u24-08-archive-table/archive_table.csv', 'i26-07-corrected-tables/coverage.csv']),
        dict(population='… timed within 10 s (selected call, clock + checker)', total=tm['total'], SAT=tm['SAT'],
             UNSAT=tm['UNSAT'], detail=fmt(named['mode'], ('pooled', 'serial')) if named else tm['subsets'],
             claims=claims(('timed within 10 s', None)),
             sources=['j26-02-selected-times/originals.csv', 'l26-02-categories/observations.csv']),
        dict(population='… without a qualifying time', total=un['total'], SAT=un['SAT'], UNSAT=un['UNSAT'],
             detail='; '.join(f'{k}: {n}' for k, n in combos.items()) if combos else un['disjoint_remainder'],
             claims=claims(('checked originals without a qualifying time', None)),
             sources=['l26-03-exclusions/inputs.csv', 'l26-03-exclusions/memberships.csv',
                      'l26-03-exclusions/overruns.csv']),
        dict(population='Comparisons of the 215 timed calls', total=cp['total'], SAT=cp['SAT'], UNSAT=cp['UNSAT'],
             detail=fmt(named['kind'], ('paired', 'unpaired', 'copied', 'missing')) + '; eligible 0' if named
             else cp['subsets'],
             claims=claims(('comparisons of the timed calls', None)),
             sources=['k26-04-eligibility/selected.csv', 'k26-04-eligibility/summary.json']),
        dict(population='AS9 inputs outside the 312 (manifest labels)', total=a9['total'], SAT=a9['SAT'],
             UNSAT=a9['UNSAT'], detail=a9['subsets'].split('; ')[0], claims=claims(('AS9 inputs outside the 312', {0})),
             sources=['i26-07-corrected-tables/outside_312.csv']),
        dict(population='Unresolved X251 labels (no checked file)', total=ur['total'], SAT=ur['SAT'],
             UNSAT=ur['UNSAT'], detail='no checked answer, timing or comparison',
             claims=claims(('unresolved X251 labels', None)), sources=['i26-07-corrected-tables/unresolved.csv']),
        dict(population='Calls in the eight timing logs', total=ps['total'], SAT='', UNSAT='', detail=ps['subsets'],
             claims=claims(('positions in the eight timing logs', None)),
             sources=['i26-07-corrected-tables/tables.json', 'i26-01-log-sections/positions.csv']),
        dict(population='Explicit pairs', total=len(pairs), SAT='', UNSAT='',
             detail=f"on checked originals {len(on)} ({len({p['original'] for p in on})} originals; "
                    f"{sum(p['verdict'] == 'SAT' for p in on)} SAT / {sum(p['verdict'] == 'UNSAT' for p in on)} UNSAT "
                    f"pairs); on AS9 inputs {len(off)}; two completed sides on checked "
                    f"{sum(p['both_completed'] == 'True' for p in on)}; eligible "
                    f"{sum(p['eligible'] == 'True' for p in pairs)}",
             claims=claims(('explicit pairs on checked originals', None), ('AS9 inputs outside the 312', {1})),
             sources=['k26-04-eligibility/pairs.csv']),
        dict(population='Change log (frozen H26 → corrected)', total=cl['total'], SAT='', UNSAT='',
             detail=cl['subsets'], claims=claims(('change log entries', None)),
             sources=['k26-01-complete-changes/changes.csv', 'i26-07-corrected-tables/changes.csv']),
    ]
    assert len(pairs) == 60 and len(on) == ep['total'] == 24
    for t in table:
        t['status'] = worst(t['claims'])
    runs = rec['reader']['runs']
    record = dict(
        task='L26-06', reproduce=CMD, modules=MODULES,
        reader=dict(command=rec['reader']['command'], module='experiments/claude_k26_06_reader.py',
                    module_sha256=rec['reader']['module_sha256']),
        inputs={role: dict(assigned_role=role, expected=rec['reader']['roles'][role], files=runs[role]['files'],
                           entries=runs[role]['entries'], exit=runs[role]['exit'], verdict=runs[role]['verdict'],
                           stages=runs[role]['stages'], role_check=runs[role]['role_check'] or 'passed')
                for role in ('original', 'companion')},
        export_exit=export_exit, export_pins=rec['inputs'],
        cross_checks=rec['cross_checks'], all_cross_checks_agree=all(c['agree'] for c in rec['cross_checks']),
        named_counts=named, exclusion_combinations=combos,
        rows=[dict({k: t[k] for k in ('population', 'total', 'SAT', 'UNSAT', 'detail', 'status', 'sources')},
                   claims=[{k: c[k] for k in ('row', 'claim', 'status', 'stages', 'cross_checks')}
                           for c in t['claims']]) for t in table])
    out.mkdir(parents=True, exist_ok=True)
    (out / 'report.json').write_text(json.dumps(record, indent=1, sort_keys=True, ensure_ascii=False) + '\n')
    with (out / 'report.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['population', 'total', 'SAT', 'UNSAT', 'detail', 'status', 'claims', 'sources'])
        for t in table:
            w.writerow([t['population'], t['total'], t['SAT'], t['UNSAT'], t['detail'], t['status'],
                        '; '.join(f"{c['claim']}: {c['status']}" for c in t['claims']), ' '.join(t['sources'])])
    md = ['# Coverage report (L26-06)', '',
          f"Reader `{record['reader']['module']}` (`{record['reader']['module_sha256'][:12]}…`). "
          f'Reproduce, read-only: `{CMD}`.', '',
          '| Input | Assigned role | Exit | Verdict | Entries | changes.csv | tables.json | Role check |',
          '|---|---|:---:|---|---:|---|---|---|']
    for role in ('original', 'companion'):
        i = record['inputs'][role]
        md.append(f"| {role} | expected exit {i['expected']['exit']}, {i['expected']['label']} | {i['exit']} | "
                  f"{i['verdict'].split(':')[0]} | {i['entries']} | `{i['files'].get('changes.csv', '')[:12]}…` | "
                  f"`{i['files'].get('tables.json', '')[:12]}…` | "
                  f"{i['role_check'] if isinstance(i['role_check'], str) else '; '.join(i['role_check'])} |")
    md += ['', '| Population | Total | SAT | UNSAT | Detail | Status | Claims | Sources |',
           '|---|---:|---:|---:|---|---|---|---|']
    for t in table:
        md.append(f"| {t['population']} | {t['total']} | {t['SAT']} | {t['UNSAT']} | {t['detail']} | {t['status']} | "
                  + '<br>'.join(f"{c['claim']}: **{c['status']}**" for c in t['claims']) + ' | '
                  + '<br>'.join(link(s) for s in t['sources']) + ' |')
    ok = sum(c['agree'] for c in record['cross_checks'])
    md += ['', f"Named cross-checks: {ok} of {len(record['cross_checks'])} agree "
               f"(the export's {len(record['cross_checks']) - len(extra)} and {len(extra)} from L26-02 and L26-03); "
               'each is listed in `report.json`.', '']
    (out / 'report.md').write_text('\n'.join(md))
    return table, record


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_l26_06_report')
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--check', action='store_true', help='rebuild in a temporary directory and compare; write nothing')
    a = ap.parse_args(argv)
    if a.check:
        tmp = Path(tempfile.mkdtemp(prefix='l26-06c-')).resolve()
        try:
            table, record = build(tmp)
            diff = [f for f in OUTPUTS if not (OUT / f).is_file() or (tmp / f).read_bytes() != (OUT / f).read_bytes()]
        finally:
            shutil.rmtree(tmp)
    else:
        table, record = build(a.out)
        diff = None
    for t in table:
        print(f"{t['population']} | {t['total']} {t['SAT']} {t['UNSAT']} | {t['status']}")
    print({r: (i['exit'], i['verdict'].split(':')[0], i['role_check']) for r, i in record['inputs'].items()},
          '| cross-checks', sum(c['agree'] for c in record['cross_checks']), '/', len(record['cross_checks']))
    if diff is not None:
        print('identical to the committed report' if not diff else f'differs from the committed report: {diff}')
        return 1 if diff else 0
    st = {t['status'] for t in table}
    return 1 if 'check failed' in st else 2 if 'unavailable' in st else 0


if __name__ == '__main__':
    sys.exit(main())
