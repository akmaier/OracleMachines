"""L26-05: tie each claim of the coverage report to the checks it rests on, and keep every population row whatever
the checks return. Input: the record written by the L26-01 exporter (coverage.json: rows, both reader runs with their
stage lines, role checks and the named cross-checks). Each row is split into claims; each claim names the reader
stages and the cross-checks it rests on, and gets one status:
  verified                      every stage it needs passed in both runs and every cross-check it needs agrees
  verified: not eligible        a verified comparison claim whose content is that no comparison qualifies
  verified: no checked answer   a verified identity claim whose content is that no checked answer exists (fixed
                                wording in unresolved.csv; the IDs and labels are checked, the absence is recorded)
  check failed: ...             a stage it needs failed, a gate failed, a role check failed, or a cross-check disagrees
  unavailable: ...              no failure, but a stage it needs was not reported or not run, or the reader could
                                not check (exit 2); the claim is neither confirmed nor refuted
A row's status is the worst of its claims (check failed > unavailable > verified). Rows and numbers are never dropped.
Default: run the L26-01 exporter into a temporary directory (options are passed through) and report from its record.
Outputs: experiments/results/l26-05-status/{report.csv, report.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_l26_05_status [--original DIR]
  [--companion-changes DIR] [--record coverage.json] [--out DIR]
Written by Opus (Claude Opus 5.5) for todo.md task L26-05.
"""
import argparse
import copy
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_l26_01_export.py': '24375d14785cca9b5640548110b2af11a0753981e47693a7754713d8d1e84f15'}
R = Path('experiments/results')
OUT = R / 'l26-05-status'
EXPORT = 'experiments.claude_l26_01_export'
GATES = ('file list', 'identity', 'summary')
# population row (prefix) -> claims: (claim, stages, cross-check name prefixes, kind)
CLAIMS = {
    'checked originals': [
        ('312 checked originals, SAT / UNSAT by U24-08 verdict', ('identity', 'summary'), ('checked:',), None),
        ('answers replayed from the U24-08 record', ('answers',), (), None)],
    'timed within 10 s': [
        ('215 selected calls within 10 s (clock + checker), pooled / serial split', ('timing',), ('timed:',), None)],
    'checked originals without a qualifying time': [
        ('97 exclusions, categories and overlapping reasons', ('timing', 'exclusions'),
         ('untimed categories', 'reason '), None)],
    'comparisons of the timed calls': [
        ('comparator kind of each selected call', ('pairs', 'exclusions'), ('comparator kinds',), None),
        ('no selected call has a qualifying comparison', ('eligibility',), ('eligible comparisons',), 'ineligible')],
    'explicit pairs on checked originals': [
        ('24 explicit pairs on 4 checked originals', ('pairs', 'per-original'), ('pairs on checked',), None),
        ('no explicit pair on a checked original qualifies', ('eligibility',), (), 'ineligible')],
    'AS9 inputs outside the 312': [
        ('12 AS9 inputs, rows and pairs per input', ('identity', 'summary', 'per-original'), ('AS9 ',), None),
        ('no AS9 pair qualifies', ('eligibility',), (), 'ineligible')],
    'unresolved X251 labels': [
        ('22 unresolved IDs and labels against P24-08', ('identity',), ('unresolved:',), None),
        ('no checked answer, timing or comparison for the 22', ('identity',), ('unresolved:',), 'no answer')],
    'positions in the eight timing logs': [
        ('480 census positions', ('summary',), (), None)],
    'change log entries': [
        ('complete 23-entry change log for the companion; 17-entry legacy log for the original', ('change log',),
         (), 'roles')],
}
ALL_DATA = 'data CSVs:'  # applies to every claim read from the data CSVs


def stage_state(runs, role, stage):
    s = runs[role]['stages'].get(stage)
    if runs[role]['exit'] == 2:
        return 'unavailable', f'reader could not check ({role}, exit 2)'
    if s is None:
        return 'unavailable', f'{stage} not reported ({role})'
    if s.startswith('NOT CHECKED'):
        return 'failed', f'{stage} not checked after a failed gate ({role})'
    if s.startswith('OK') or (stage == 'change log' and role == 'original' and s.startswith('LEGACY')):
        return 'ok', ''
    return 'failed', f'{stage} failed ({role}): {s}'


def claim_status(rec, stages, prefixes, kind):
    runs, failed, unavailable = rec['reader']['runs'], [], []
    for role in runs:
        for st in dict.fromkeys((*GATES, *stages)):
            state, why = stage_state(runs, role, st)
            (failed if state == 'failed' else unavailable if state == 'unavailable' else []).append(why)
    if kind == 'roles' and all(runs[r]['exit'] != 2 for r in runs):  # a role cannot be judged without a check
        failed += [f'{r} role: ' + '; '.join(runs[r]['role_check']) for r in runs if runs[r]['role_check']]
    if kind != 'roles' and stages != ('change log',):
        prefixes = (*prefixes, ALL_DATA)
    for c in rec['cross_checks']:
        if c['check'].startswith(prefixes) and not c['agree']:
            failed.append(f"cross-check disagrees: {c['check']} ({c['a']!r} vs {c['b']!r})")
    if failed:
        return 'check failed: ' + '; '.join(dict.fromkeys(failed))
    if unavailable:
        return 'unavailable: ' + '; '.join(dict.fromkeys(unavailable))
    return {'ineligible': 'verified: not eligible', 'no answer': 'verified: no checked answer'}.get(kind, 'verified')


def report(rec):
    rows = []
    for row in rec['rows']:
        key = max((k for k in CLAIMS if row['population'].startswith(k)), key=len)
        claims = [dict(claim=c, stages=list(st), cross_checks=list(px), status=claim_status(rec, st, px, kind))
                  for c, st, px, kind in CLAIMS[key]]
        worst = ('check failed' if any(c['status'].startswith('check failed') for c in claims) else
                 'unavailable' if any(c['status'].startswith('unavailable') for c in claims) else 'verified')
        rows.append(dict({k: row[k] for k in ('population', 'total', 'SAT', 'UNSAT', 'subsets',
                                              'overlapping_exclusions', 'disjoint_remainder', 'sources')},
                         status=worst, claims=claims))
    return rows


def export(args, out, env=None):
    p = subprocess.run([sys.executable, '-B', '-m', EXPORT, *args, '--out', str(out)], capture_output=True,
                       text=True, env=env)
    assert not p.stderr, p.stderr
    return p.returncode, json.loads((out / 'coverage.json').read_text())


def write(rows, rec, out, extra=None):
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'report.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['population', 'total', 'SAT', 'UNSAT', 'status', 'claim', 'claim_status'])
        for r in rows:
            for c in r['claims']:
                w.writerow([r['population'], r['total'], r['SAT'], r['UNSAT'], r['status'], c['claim'], c['status']])
    runs = rec['reader']['runs']
    (out / 'report.json').write_text(json.dumps(dict(
        task='L26-05', modules=MODULES, record_task=rec['task'],
        reader=dict(module_sha256=rec['reader']['module_sha256'],
                    runs={k: dict(exit=v['exit'], verdict=v['verdict'], files=v['files'], entries=v['entries'],
                                  role_check=v['role_check'], stages=v['stages']) for k, v in runs.items()}),
        cross_checks=rec['cross_checks'], rows=rows, **(extra or {})), indent=1, sort_keys=True) + '\n')


def summary(rows):
    return {r['population'].split(' (')[0]: dict(status=r['status'], claims={c['claim']: c['status']
                                                                             for c in r['claims']}) for r in rows}


def controls():
    tmp = Path(tempfile.mkdtemp(prefix='l26-05-')).resolve()
    out = {}
    try:
        def case(name, args=(), env=None, edit=None):
            code, rec = export(list(args), tmp / str(len(out)), env)
            if edit:
                rec = copy.deepcopy(rec)
                edit(rec)
            rows = report(rec)
            # rows are kept: the same populations and numbers as the export, whatever the status
            assert [(r['population'], r['total'], r['SAT'], r['UNSAT']) for r in rows] == \
                [(r['population'], r['total'], r['SAT'], r['UNSAT']) for r in rec['rows']]
            out[name] = dict(exporter_exit=code, reader_exits={k: v['exit'] for k, v in rec['reader']['runs'].items()},
                             rows=summary(rows))
            return rows

        case('correct pair')

        def drop_stage(rec):
            del rec['reader']['runs']['companion']['stages']['eligibility']
        case('missing stage (eligibility line absent from the companion run, record copy)', edit=drop_stage)

        def disagree(rec):
            c = next(c for c in rec['cross_checks'] if c['check'] == 'timed: J26-02 vs I26-07 subtotals')
            c['b'] = dict(c['b'], SAT=c['b']['SAT'] + 1, total=c['b']['total'] + 1)
            c['agree'] = False
        case('named cross-check disagrees (timed: J26-02 vs I26-07 subtotals, record copy)', edit=disagree)

        bad = shutil.copytree(R / 'k26-01-complete-changes', tmp / 'dropped')
        lines = (bad / 'changes.csv').read_text().splitlines(keepends=True)
        (bad / 'changes.csv').write_text(''.join(lines[:-1]))
        t = json.loads((bad / 'tables.json').read_text())
        t['files']['changes.csv'] = sha256((bad / 'changes.csv').read_bytes()).hexdigest()
        (bad / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')
        case('invalid companion (last change entry dropped, digest refreshed)', ['--companion-changes', str(bad)])
        stale = shutil.copytree(R / 'k26-01-complete-changes', tmp / 'stale')
        t = json.loads((stale / 'tables.json').read_text())
        t['files']['changes.csv'] = '0' * 64
        (stale / 'tables.json').write_text(json.dumps(t))
        case('invalid companion (stale changes.csv digest)', ['--companion-changes', str(stale)])
        case('two legacy copies', ['--companion-changes', str(R / 'i26-07-corrected-tables')])
        empty = tmp / 'no-git'
        empty.mkdir()
        case('missing history (GIT_DIR empty)', env=dict(os.environ, GIT_DIR=str(empty)))
    finally:
        shutil.rmtree(tmp)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_l26_05_status')
    ap.add_argument('--original')
    ap.add_argument('--companion-changes')
    ap.add_argument('--record', type=Path, help='an existing L26-01 coverage.json instead of a new export')
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--controls', action='store_true', help='also run the controls (writes controls.json)')
    a = ap.parse_args(argv)
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    if a.record:
        rec = json.loads(a.record.read_text())
    else:
        args = [x for k, v in (('--original', a.original), ('--companion-changes', a.companion_changes)) if v
                for x in (k, v)]
        tmp = Path(tempfile.mkdtemp(prefix='l26-05r-')).resolve()
        try:
            _, rec = export(args, tmp)
        finally:
            shutil.rmtree(tmp)
    rows = report(rec)
    write(rows, rec, a.out)
    for r in rows:
        print(f"{r['population']} | {r['total']} {r['SAT']} {r['UNSAT']} | {r['status']}")
        for c in r['claims']:
            print(f"    {c['claim']}: {c['status'][:160]}")
    if a.controls:
        ctl = controls()
        (a.out / 'controls.json').write_text(json.dumps(ctl, indent=1, sort_keys=True) + '\n')
        for name, c in ctl.items():
            st = {k: v['status'] for k, v in c['rows'].items()}
            print(name, c['reader_exits'], '|', ', '.join(f'{k[:22]}: {v}' for k, v in st.items()))
    worst = {r['status'] for r in rows}
    return 1 if 'check failed' in worst else 2 if 'unavailable' in worst else 0


if __name__ == '__main__':
    sys.exit(main())
