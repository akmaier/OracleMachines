"""A27-01: verify a saved L26-01 coverage record against a freshly checked export instead of trusting it.
L26-05 `--record` judged a saved record by its own stage lines and agreement flags, so a record with a named check
deleted, or with the timed total changed to 216, was reported verified. Here the saved record is only data:
  1. the L26-01 exporter is run afresh (same input options) into a temporary directory;
  2. if a fresh reader run cannot check (exit 2), nothing in the saved record can be verified and every claim is
     `unavailable: saved record not verified ...`; the saved numbers are still shown;
  3. otherwise the saved record is compared with the fresh one field by field:
       rows           matched by population; totals, SAT / UNSAT, subsets, exclusions, remainder, sources, position
       row identity   populations missing, added or moved; total = SAT + UNSAT inside each saved row
       cross-checks   matched by name; values and agreement flags; missing, added or duplicated names
       reader runs    exit, verdict, entries, file digests, role checks and every stage line
       record         task, inputs, modules, reader module and command, all_cross_checks_agree
     a value that differs fails the claims it supports (`check failed: saved ... differs from the fresh export`);
     an item absent from the saved record makes those claims `unavailable: ... missing from the saved record`;
  4. each claim's status is the worse of that comparison and the L26-05 status of the fresh record.
The nine fresh populations always appear; a saved row the fresh export lacks is shown as well, failed.
Exit 0 every row verified, 1 a check failed, 2 claims unavailable.
Outputs: experiments/results/a27-01-record/{report.csv, report.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_a27_01_record [--record coverage.json]
  [--original DIR] [--companion-changes DIR] [--out DIR] [--controls]
Written by Opus (Claude Opus 5.5) for todo.md task A27-01.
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

MODULES = {'experiments/claude_l26_05_status.py': '848af7f5c518f2ea2c7cc0e3e0635cd9b7b5cb08db2db15d7de8c2d3522cb29f',
           'experiments/claude_l26_01_export.py': '24375d14785cca9b5640548110b2af11a0753981e47693a7754713d8d1e84f15'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_l26_05_status as l5  # noqa: E402

R = Path('experiments/results')
OUT = R / 'a27-01-record'
RECORD = (R / 'l26-01-export/coverage.json', 'c5b1b29f4daf41640bac500c5c839a230cb68e7a8c4c44a0e3ca0a9ba4b22f66')
ROW_FIELDS = ('total', 'SAT', 'UNSAT', 'subsets', 'overlapping_exclusions', 'disjoint_remainder', 'sources')
RUN_FIELDS = ('exit', 'verdict', 'entries', 'files', 'role_check')
RECORD_FIELDS = ('task', 'inputs', 'modules', 'all_cross_checks_agree')
MISSING = object()


def claims_of(population):
    keys = [k for k in l5.CLAIMS if population.startswith(k)]
    return l5.CLAIMS[max(keys, key=len)] if keys else []


class Issues:
    """Comparison findings, each scoped to every claim, one row, some stages or some cross-check names."""
    def __init__(self):
        self.items = []

    def add(self, kind, why, row=None, stages=None, check=None):
        self.items.append(dict(kind=kind, why=why, row=row, stages=stages, check=check))

    def for_claim(self, population, stages, prefixes, kind):
        if kind != 'roles' and tuple(stages) != ('change log',):
            prefixes = (*prefixes, l5.ALL_DATA)
        uses = set(l5.GATES) | set(stages)
        hit = [i for i in self.items
               if (i['row'] is None and i['stages'] is None and i['check'] is None)
               or (i['row'] is not None and i['row'] == population)
               or (i['stages'] is not None and uses & set(i['stages']))
               or (i['check'] is not None and i['check'].startswith(prefixes))]
        return [i for i in hit if i['kind'] == 'failed'], [i for i in hit if i['kind'] == 'unavailable']


def num(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def compare(saved, fresh):
    iss = Issues()
    differ = lambda what, s, f, **kw: iss.add(  # noqa: E731
        'unavailable' if s is MISSING else 'failed',
        f'{what} missing from the saved record' if s is MISSING else
        f'saved {what} differs from the fresh export ({short(s)} vs {short(f)})', **kw)
    for k in RECORD_FIELDS:
        if saved.get(k, MISSING) != fresh.get(k):
            differ(k, saved.get(k, MISSING), fresh.get(k))
    sr, fr = saved.get('reader', {}), fresh['reader']
    for k in ('module_sha256', 'command', 'roles'):
        if sr.get(k, MISSING) != fr.get(k):
            differ(f'reader {k}', sr.get(k, MISSING), fr.get(k))
    for role, frun in fr['runs'].items():
        srun = sr.get('runs', {}).get(role, MISSING)
        if srun is MISSING:
            differ(f'{role} reader run', MISSING, '...')
            continue
        for k in RUN_FIELDS:  # entries and role checks bear on the change-log claim; the rest on every claim
            if srun.get(k, MISSING) != frun[k]:
                differ(f'{role} {k}', srun.get(k, MISSING), frun[k],
                       **({'stages': ['change log']} if k in ('entries', 'role_check') else {}))
        for st in sorted(set(frun['stages']) | set(srun.get('stages', {}))):
            s, f = srun.get('stages', {}).get(st, MISSING), frun['stages'].get(st, MISSING)
            if s != f:
                if f is MISSING:
                    iss.add('failed', f'saved {role} stage {st!r} is not in the fresh export', stages=[st])
                else:
                    differ(f'{role} stage {st!r}', s, f, stages=[st])
    for role in set(sr.get('runs', {})) - set(fr['runs']):
        iss.add('failed', f'saved reader run {role!r} is not in the fresh export')
    # named cross-checks, matched by name
    snames = [c.get('check') for c in saved.get('cross_checks', [])]
    fchecks = {c['check']: c for c in fresh['cross_checks']}
    for name in sorted(set(snames) | set(fchecks), key=str):
        n = snames.count(name)
        if n > 1:
            iss.add('failed', f'named check {name!r} appears {n} times in the saved record', check=name)
        elif name not in fchecks:
            iss.add('failed', f'saved named check {name!r} is not in the fresh export', check=str(name))
        elif n == 0:
            iss.add('unavailable', f'named check {name!r} missing from the saved record', check=name)
        else:
            s = next(c for c in saved['cross_checks'] if c.get('check') == name)
            for k in ('a', 'b', 'agree'):
                if s.get(k, MISSING) != fchecks[name][k]:
                    differ(f'{k!r} of named check {name!r}', s.get(k, MISSING), fchecks[name][k], check=name)
    if list(dict.fromkeys(n for n in snames if n in fchecks)) != [n for n in fchecks if n in snames]:
        iss.add('failed', 'named checks of the saved record are in a different order')
    # rows: identity, position, internal sums and every value
    spops = [r.get('population') for r in saved.get('rows', [])]
    fpops = [r['population'] for r in fresh['rows']]
    srows = {r.get('population'): r for r in saved.get('rows', [])}
    for p in fpops:
        if p not in srows:
            iss.add('unavailable', 'row missing from the saved record', row=p)
    for i, p in enumerate(spops):
        if spops.count(p) > 1:
            iss.add('failed', f'population appears {spops.count(p)} times in the saved record', row=p)
        if p not in fpops:
            iss.add('failed', 'saved population is not in the fresh export', row=p)
            continue
        if [q for q in spops if q in fpops].index(p) != [q for q in fpops if q in spops].index(p):
            iss.add('failed', f'saved row position {i + 1} differs from the fresh export '
                              f'({fpops.index(p) + 1})', row=p)
        s, f = srows[p], next(r for r in fresh['rows'] if r['population'] == p)
        for k in ROW_FIELDS:
            if s.get(k, MISSING) != f[k]:
                differ(k, s.get(k, MISSING), f[k], row=p)
        t, a, b = num(s.get('total')), num(s.get('SAT')), num(s.get('UNSAT'))
        if None not in (t, a, b) and t != a + b:
            iss.add('failed', f'saved total {t} is not SAT + UNSAT ({a} + {b})', row=p)
    return iss


def short(v):
    s = '(absent)' if v is MISSING else json.dumps(v, sort_keys=True) if not isinstance(v, str) else repr(v)
    return s if len(s) <= 80 else s[:77] + '...'


def worst(statuses):
    return ('check failed' if any(s.startswith('check failed') for s in statuses) else
            'unavailable' if any(s.startswith('unavailable') for s in statuses) else 'verified')


def verify(saved, fresh, fresh_error=None):
    """One row per fresh population (and per saved population the fresh export lacks), with claims and statuses."""
    blocked = fresh_error or (fresh and any(r['exit'] == 2 for r in fresh['reader']['runs'].values()) and
                              'fresh export could not check (reader exit 2)')
    iss = None if blocked else compare(saved, fresh)
    srows = {}
    for r in saved.get('rows', []):
        srows.setdefault(r.get('population'), r)
    pops = [r['population'] for r in fresh['rows']] if fresh else []
    pops += [p for p in srows if p not in pops]
    rows = []
    for p in pops:
        s = srows.get(p, {})
        f = next((r for r in fresh['rows'] if r['population'] == p), None) if fresh else None
        claims = []
        for c, st, px, kind in claims_of(str(p)) or [('population not in the fresh export', (), (), None)]:
            if blocked:
                status = f'unavailable: saved record not verified: {blocked}'
            else:
                base = l5.claim_status(fresh, st, px, kind) if f else 'verified'  # compare() fails such a row
                failed, unav = iss.for_claim(p, st, px, kind)
                if failed or base.startswith('check failed'):
                    status = 'check failed: ' + '; '.join(dict.fromkeys(
                        [i['why'] for i in failed] + ([base[len('check failed: '):]]
                                                      if base.startswith('check failed') else [])))
                elif unav or base.startswith('unavailable'):
                    status = 'unavailable: ' + '; '.join(dict.fromkeys(
                        [i['why'] for i in unav] + ([base[len('unavailable: '):]]
                                                    if base.startswith('unavailable') else [])))
                else:
                    status = base
            claims.append(dict(claim=c, stages=list(st), cross_checks=list(px), status=status))
        shown = {k: s.get(k, '') for k in ROW_FIELDS}
        fresh_values = {k: f[k] for k in ROW_FIELDS if f and s.get(k, MISSING) != f[k]}
        rows.append(dict(population=p, in_saved=p in srows, in_fresh=f is not None, **shown,
                         fresh_values=fresh_values, status=worst([c['status'] for c in claims]), claims=claims))
    return rows, (iss.items if iss else [])


def fresh_export(args, env=None):
    tmp = Path(tempfile.mkdtemp(prefix='a27-01-')).resolve()
    try:
        code, rec = l5.export(args, tmp, env)
        return code, rec, None
    except (AssertionError, OSError, ValueError, subprocess.SubprocessError) as e:
        return None, None, f'fresh export failed ({type(e).__name__})'
    finally:
        shutil.rmtree(tmp)


def write(rows, issues, meta, out):
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'report.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['population', 'total', 'SAT', 'UNSAT', 'fresh_values', 'status', 'claim', 'claim_status'])
        for r in rows:
            fv = '; '.join(f'{k} {v}' for k, v in r['fresh_values'].items() if k in ('total', 'SAT', 'UNSAT'))
            for c in r['claims']:
                w.writerow([r['population'], r['total'], r['SAT'], r['UNSAT'], fv, r['status'], c['claim'],
                            c['status']])
    (out / 'report.json').write_text(json.dumps(dict(meta, rows=rows, differences=issues), indent=1,
                                                 sort_keys=True) + '\n')


def exit_code(rows):
    w = {r['status'] for r in rows}
    return 1 if 'check failed' in w else 2 if 'unavailable' in w else 0


def summary(rows):
    return {str(r['population']).split(' (')[0]: dict(
        status=r['status'], total=r['total'], **({'fresh_total': r['fresh_values']['total']}
                                                 if 'total' in r['fresh_values'] else {}),
        claims={c['claim']: c['status'] for c in r['claims'] if c['status'] != 'verified'}) for r in rows}


def controls():
    """Temporary copies of the committed record; the L26-05 --record result beside the corrected one."""
    base = json.loads(RECORD[0].read_text())
    target = 'timed: J26-02 vs I26-07 subtotals'
    tmp = Path(tempfile.mkdtemp(prefix='a27-01c-')).resolve()
    out = {}
    try:
        code, fresh, err = fresh_export([])
        assert code == 0 and not err

        def edit_check(f):
            return lambda r: f(next(c for c in r['cross_checks'] if c['check'] == target), r)
        edits = {
            'unchanged': lambda r: None,
            'L26-05 failure 1: named timing check deleted': edit_check(lambda c, r: r['cross_checks'].remove(c)),
            'L26-05 failure 2: timed total 215 -> 216': lambda r: r['rows'][1].update(total=216),
            'timed total and SAT both raised (216 = 124 + 92)': lambda r: r['rows'][1].update(total=216, SAT=124),
            'agreement flag false, values unchanged': edit_check(lambda c, r: c.update(agree=False)),
            'contradictory value, stale agreement flag': edit_check(
                lambda c, r: c.update(b=dict(c['b'], total=216, SAT=124))),
            'named check duplicated': edit_check(lambda c, r: r['cross_checks'].append(copy.deepcopy(c))),
            'timing stage line deleted (companion)': lambda r: r['reader']['runs']['companion']['stages'].pop(
                'timing'),
            'subset text changed (pooled 199 -> 198)': lambda r: r['rows'][1].update(
                subsets=r['rows'][1]['subsets'].replace('pooled 199', 'pooled 198')),
            'row dropped (unresolved labels)': lambda r: r['rows'].pop(6),
            'two rows swapped in position': lambda r: r['rows'].__setitem__(slice(1, 3), r['rows'][2:0:-1]),
            'population renamed': lambda r: r['rows'][4].update(population='explicit pairs on all inputs'),
            'stale input digest (j26-02 originals.csv)': lambda r: r['inputs'].update(
                {'j26-02-selected-times/originals.csv': '0' * 64}),
            'companion entries 23 -> 17': lambda r: r['reader']['runs']['companion'].update(entries=17),
        }
        for name, edit in edits.items():
            rec = copy.deepcopy(base)
            edit(rec)
            path = tmp / f'{len(out)}.json'
            path.write_text(json.dumps(rec))
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_l26_05_status', '--record',
                                str(path), '--out', str(tmp / f'{len(out)}-l26')], capture_output=True, text=True)
            if p.stderr:  # L26-05 stopped with a traceback; keep its last line
                old = dict(exit=p.returncode, error=p.stderr.strip().splitlines()[-1])
            else:
                old = dict(exit=p.returncode, rows={r['population'].split(' (')[0]: [r['total'], r['status']]
                                                    for r in json.loads((tmp / f'{len(out)}-l26/report.json')
                                                                        .read_text())['rows']})
            rows, _ = verify(rec, fresh)
            out[name] = dict(
                record_sha256=sha256(path.read_bytes()).hexdigest(), l26_05=old,
                a27_01=dict(exit=exit_code(rows), rows=summary(rows)))
        # an unchanged record without history: nothing can be verified
        empty = tmp / 'no-git'
        empty.mkdir()
        code, nf, err = fresh_export([], env=dict(os.environ, GIT_DIR=str(empty)))
        rows, _ = verify(base, nf, err)
        out['unchanged record, history unavailable (GIT_DIR empty)'] = dict(
            record_sha256=RECORD[1], fresh_exporter_exit=code, a27_01=dict(exit=exit_code(rows), rows=summary(rows)))
        # a genuine record from other inputs: two legacy copies
        code, legacy, err = fresh_export(['--companion-changes', str(R / 'i26-07-corrected-tables')])
        rows, _ = verify(legacy, fresh)
        out['genuine two-legacy record checked against the default inputs'] = dict(
            fresh_exporter_exit=code, a27_01=dict(exit=exit_code(rows), rows=summary(rows)))
    finally:
        shutil.rmtree(tmp)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_a27_01_record')
    ap.add_argument('--record', type=Path, default=RECORD[0], help='a saved L26-01 coverage.json')
    ap.add_argument('--original')
    ap.add_argument('--companion-changes')
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--controls', action='store_true', help='also run the controls (writes controls.json)')
    a = ap.parse_args(argv)
    raw = a.record.read_bytes()
    try:
        saved = json.loads(raw)
        assert isinstance(saved, dict)
    except (ValueError, AssertionError):
        saved = {}
    args = [x for k, v in (('--original', a.original), ('--companion-changes', a.companion_changes)) if v
            for x in (k, v)]
    code, fresh, err = fresh_export(args)
    rows, issues = verify(saved, fresh, err)
    rec_name = str(a.record) if not a.record.is_absolute() else a.record.name
    write(rows, issues, dict(task='A27-01', modules=MODULES, record=rec_name, record_sha256=sha256(raw).hexdigest(),
                             fresh_export=dict(args=args, exit=code, error=err)), a.out)
    for r in rows:
        fv = ''.join(f' (fresh {k} {v})' for k, v in r['fresh_values'].items() if k in ('total', 'SAT', 'UNSAT'))
        print(f"{r['population']} | {r['total']} {r['SAT']} {r['UNSAT']}{fv} | {r['status']}")
        for c in r['claims']:
            if c['status'] != 'verified':
                print(f"    {c['claim']}: {c['status'][:200]}")
    if a.controls:
        ctl = controls()
        (a.out / 'controls.json').write_text(json.dumps(ctl, indent=1, sort_keys=True) + '\n')
        for name, c in ctl.items():
            old = c.get('l26_05', {})
            print(f"{name}: L26-05 exit {old.get('exit', '-')} | A27-01 exit {c['a27_01']['exit']} |",
                  {k: v['status'] for k, v in c['a27_01']['rows'].items() if v['status'] != 'verified'})
    return exit_code(rows)


if __name__ == '__main__':
    sys.exit(main())
