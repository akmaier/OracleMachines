"""A27-02: check the 25 required named comparisons of a coverage report record (the L26-01 export's 18 and the seven
L26-02 / L26-03 checks the L26-06 report adds) one by one, never trusting a stored agreement flag.
The required checks, their reference values and the claims each supports come from a fresh L26-06 build in a temporary
directory (L26-06 imported unchanged and pinned). Each required name is then judged in the saved record:
  verified          present once; its own values agree; the flag says so; both values equal the fresh build
  missing           absent from the saved record                          -> supported claims unavailable
  duplicated        present more than once                                -> supported claims check failed
  disagreement      its own values contradict each other (export checks: a != b; L26-02 / L26-03 checks:
                    a is not 'all levels agree'), whatever the flag says   -> check failed
  stale flag        the stored flag differs from the recomputed agreement  -> check failed
  differs           values agree with each other but not with the fresh build (both sides changed) -> check failed
A saved name that is not required is `unexpected` and fails the claims its name prefix would support (every claim if
none). Order is not evidence: names are matched, not positions. If the fresh build cannot check (a reader exit 2 or
fewer than 25 checks), every check and claim is unavailable. A claim's status is the worst of the checks it cites
(by name prefix; the `data CSVs:` check supports every claim except the change log, as in L26-05) and its fresh status.
Exit 0 every claim verified, 1 a check failed, 2 claims unavailable.
Outputs: experiments/results/a27-02-checks/{checks.csv, claims.csv, controls.json}
Run from the repository root: python3 -B -m experiments.claude_a27_02_checks [--record report.json] [--out DIR]
  [--controls]
Written by Opus (Claude Opus 5.5) for todo.md task A27-02.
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

MODULES = {'experiments/claude_l26_06_report.py': '29b38c47823b19915f65f40fab0faebd95625694c61643866605b56bce0aea82',
           'experiments/claude_l26_05_status.py': '848af7f5c518f2ea2c7cc0e3e0635cd9b7b5cb08db2db15d7de8c2d3522cb29f'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_l26_05_status as l5  # noqa: E402

R = Path('experiments/results')
OUT = R / 'a27-02-checks'
RECORD = (R / 'l26-06-report/report.json', '99ad42839bcdaeb7b0163f13ba745a745584d443829266d89bd1d0be97f93880')
AGREE = 'all levels agree'
SEVERITY = {'verified': 0, 'missing': 1, 'duplicated': 2, 'unexpected': 2, 'disagreement': 2, 'stale flag': 2,
            'differs': 2}


def internal(c):
    """Agreement recomputed from the values alone."""
    if c['check'].endswith(('(L26-02)', '(L26-03)')):
        return c.get('a') == AGREE
    return 'a' in c and 'b' in c and c['a'] == c['b']


def fresh_build(env=None):
    """A fresh L26-06 build in a temporary directory (subprocess, so GIT_DIR applies); the record or a reason."""
    tmp = Path(tempfile.mkdtemp(prefix='a27-02-')).resolve()
    try:
        p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_l26_06_report', '--out', str(tmp)],
                           capture_output=True, text=True, env=env)
        if p.stderr or not (tmp / 'report.json').is_file():
            return None, f'fresh build failed (exit {p.returncode})'
        rec = json.loads((tmp / 'report.json').read_text())
    finally:
        shutil.rmtree(tmp)
    if any(i['exit'] == 2 for i in rec['inputs'].values()) or len(rec['cross_checks']) != 25:
        return rec, f"fresh build could not check (reader exits {[i['exit'] for i in rec['inputs'].values()]}, " \
                    f"{len(rec['cross_checks'])} named checks)"
    return rec, None


def judge_checks(saved, fresh):
    """One verdict per required check, plus one per unexpected saved name."""
    entries = [c for c in saved.get('cross_checks', []) if isinstance(c, dict)]
    by = {}
    for c in entries:
        by.setdefault(c.get('check'), []).append(c)
    out = []
    for f in fresh['cross_checks']:
        name, found = f['check'], by.get(f['check'], [])
        if not found:
            v, why = 'missing', 'absent from the saved record'
        elif len(found) > 1:
            v, why = 'duplicated', f'present {len(found)} times'
        else:
            s = found[0]
            agrees = internal(s)
            if not agrees:
                v, why = 'disagreement', f"values contradict each other ({short(s.get('a'))} vs {short(s.get('b'))})" \
                    + (', stored flag still true' if s.get('agree') is True else '')
            elif s.get('agree') is not True:
                v, why = 'stale flag', f"values agree but the stored flag is {short(s.get('agree'))}"
            elif (s['a'], s['b']) != (f['a'], f['b']):
                v, why = 'differs', f"values agree with each other but not with the fresh build " \
                                    f"({short(s['b'])} vs {short(f['b'])})"
            else:
                v, why = 'verified', ''
        out.append(dict(check=name, verdict=v, why=why, required=True))
    req = {f['check'] for f in fresh['cross_checks']}
    for name in by:
        if name not in req:
            out.append(dict(check=str(name), verdict='unexpected', why='not a required named check', required=False))
    return out


def short(v):
    s = json.dumps(v, sort_keys=True)
    return s if len(s) <= 70 else s[:67] + '...'


def supports(check, claim):
    px = tuple(claim['cross_checks'])
    if claim['stages'] != ['change log']:
        px = (*px, l5.ALL_DATA)
    return check.startswith(px) if px else False


def judge_claims(fresh, checks, blocked=None):
    rows = []
    for r in fresh['rows']:
        claims = []
        for c in r['claims']:
            if blocked:
                status = f'unavailable: saved checks not verified: {blocked}'
            else:
                mine = [k for k in checks if (supports(k['check'], c) if k['required'] else
                                              supports(k['check'], c) or not any(
                                                  supports(k['check'], x) for rr in fresh['rows']
                                                  for x in rr['claims']))]
                bad = [k for k in mine if SEVERITY[k['verdict']] == 2]
                gone = [k for k in mine if k['verdict'] == 'missing']
                if bad or c['status'].startswith('check failed'):
                    status = 'check failed: ' + '; '.join(f"{k['verdict']}: {k['check']}" for k in bad)
                elif gone or c['status'].startswith('unavailable'):
                    status = 'unavailable: missing evidence: ' + '; '.join(k['check'] for k in gone)
                else:
                    status = c['status']
            claims.append(dict(row=c['row'], claim=c['claim'], status=status))
        st = [c['status'] for c in claims]
        rows.append(dict(population=r['population'], total=r['total'], claims=claims,
                         status='check failed' if any(s.startswith('check failed') for s in st) else
                         'unavailable' if any(s.startswith('unavailable') for s in st) else 'verified'))
    return rows


def run(saved, fresh, blocked):
    if blocked:
        checks = [dict(check=c.get('check'), verdict='unavailable', why=blocked, required=True)
                  for c in (fresh or saved)['cross_checks']]
        return checks, judge_claims(fresh or saved, [], blocked)
    checks = judge_checks(saved, fresh)
    return checks, judge_claims(fresh, checks)


def exit_code(rows):
    st = {r['status'] for r in rows}
    return 1 if 'check failed' in st else 2 if 'unavailable' in st else 0


def mutate(c):
    """A contradictory value for one check: an injected difference for L26-02 / L26-03, otherwise b changed."""
    c = copy.deepcopy(c)
    if c['check'].endswith(('(L26-02)', '(L26-03)')):
        c['a'] = {'L3': ['injected difference']}
        return c

    def bump(v):
        if isinstance(v, bool):
            return not v
        if isinstance(v, int):
            return v + 1
        if isinstance(v, list) and v:
            return [bump(v[0])] + v[1:]
        if isinstance(v, dict) and v:
            k = 'total' if 'total' in v else sorted(v)[0]
            return dict(v, **{k: bump(v[k])})
        return f'{v} (changed)'
    c['b'] = bump(c['b'])
    return c


def both_changed(c):
    """Both sides changed alike (internally consistent, but not what the sources give)."""
    if c['check'].endswith(('(L26-02)', '(L26-03)')):
        c = copy.deepcopy(c)
        c['b'] = 'raw positions (changed)'
        return c
    c = mutate(c)
    c['a'] = c['b']
    return c


def controls(saved, fresh):
    names = [c['check'] for c in fresh['cross_checks']]
    out = {}

    def case(rec):
        checks, rows = run(rec, fresh, None)
        return dict(exit=exit_code(rows), checks={k['check']: k['verdict'] for k in checks if k['verdict'] !=
                                                  'verified'},
                    rows={r['population']: r['status'] for r in rows if r['status'] != 'verified'})

    def family(label, edit, expect):
        res = {}
        for i, n in enumerate(names):
            rec = copy.deepcopy(saved)
            edit(rec, i, n)
            res[n] = case(rec)
        verdicts = [r['checks'].get(n, 'verified') for n, r in res.items()]
        out[label] = dict(expected_verdict=expect, detected=sum(v != 'verified' for v in verdicts), of=len(names),
                          verdicts={v: verdicts.count(v) for v in sorted(set(verdicts))},
                          exits=sorted({r['exit'] for r in res.values()}),
                          other_checks_affected=sorted({k for n, r in res.items() for k in r['checks'] if k != n}),
                          per_check=res)

    out['unchanged'] = case(saved)

    def omit(rec, i, n):
        del rec['cross_checks'][i]
    family('omission (each check deleted)', omit, 'missing')

    def dup(rec, i, n):
        rec['cross_checks'].insert(i + 1, copy.deepcopy(rec['cross_checks'][i]))
    family('duplication (each check repeated identically)', dup, 'duplicated')

    def dup_contra(rec, i, n):
        rec['cross_checks'].insert(i + 1, mutate(rec['cross_checks'][i]))
    family('duplication with a contradictory second copy', dup_contra, 'duplicated')

    def rename(rec, i, n):
        rec['cross_checks'][i]['check'] = n + ' (replaced)'
    family('replacement: name replaced by an unrequired name', rename, 'missing')

    def swap_content(rec, i, n):
        # the next check whose values differ (the six L26-02 checks all read 'all levels agree' / 'raw positions')
        cc = rec['cross_checks']
        other = next(cc[(i + j) % len(cc)] for j in range(1, len(cc))
                     if (cc[(i + j) % len(cc)]['a'], cc[(i + j) % len(cc)]['b']) != (cc[i]['a'], cc[i]['b']))
        cc[i] = dict(copy.deepcopy(other), check=n)
    family("replacement: content replaced by the next check's differing values", swap_content, 'differs')

    groups = {}
    for c in saved['cross_checks']:
        groups.setdefault(json.dumps([c['a'], c['b']], sort_keys=True), []).append(c['check'])
    out['checks whose recorded values are identical to another check'] = [g for g in groups.values() if len(g) > 1]

    def contra(rec, i, n):
        rec['cross_checks'][i] = mutate(rec['cross_checks'][i])
    family('contradictory value, stale agreement flag true', contra, 'disagreement')

    def consistent(rec, i, n):
        rec['cross_checks'][i] = both_changed(rec['cross_checks'][i])
    family('both values changed alike, flag true', consistent, 'differs')

    def flag(rec, i, n):
        rec['cross_checks'][i]['agree'] = False
    family('agreement flag false, values unchanged', flag, 'stale flag')

    rec = copy.deepcopy(saved)
    rec['cross_checks'].reverse()
    out['reordering: list reversed'] = case(rec)
    rec = copy.deepcopy(saved)
    c = next(c for c in rec['cross_checks'] if c['check'] == 'checked: U24-08 vs audit.json')
    c['a'] = c['a'][::-1]
    out['reordering inside a value: checked SAT / UNSAT pair reversed on one side, flag true'] = case(rec)
    rec = copy.deepcopy(saved)
    c = next(c for c in rec['cross_checks'] if c['check'] == 'checked: U24-08 vs audit.json')
    c['a'], c['b'] = c['a'][::-1], c['b'][::-1]
    out['reordering inside a value: checked pair reversed on both sides, flag true'] = case(rec)
    rec = copy.deepcopy(saved)
    rec['all_cross_checks_agree'] = True
    rec['cross_checks'] = [mutate(c) if c['check'].startswith('timed: J26-02 vs I26-07') else c
                           for c in rec['cross_checks']]
    out['L26-05 failure as a contradiction: timed 216 against 215, all flags true'] = case(rec)
    return out


def write(out, meta, checks, rows, ctl=None):
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'checks.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['check', 'required', 'verdict', 'why'])
        for k in checks:
            w.writerow([k['check'], k['required'], k['verdict'], k['why']])
    with (out / 'claims.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['population', 'total', 'row_status', 'claim', 'claim_status'])
        for r in rows:
            for c in r['claims']:
                w.writerow([r['population'], r['total'], r['status'], c['claim'], c['status']])
    if ctl is not None:
        (out / 'controls.json').write_text(json.dumps(dict(meta, controls=ctl), indent=1, sort_keys=True,
                                                      ensure_ascii=False) + '\n')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_a27_02_checks')
    ap.add_argument('--record', type=Path, default=RECORD[0], help='a saved L26-06 report.json or L26-01 coverage.json')
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--controls', action='store_true', help='also run the controls (writes controls.json)')
    a = ap.parse_args(argv)
    raw = a.record.read_bytes()
    try:
        saved = json.loads(raw)
        assert isinstance(saved, dict) and isinstance(saved.get('cross_checks', []), list)
    except (ValueError, AssertionError):
        saved = {}
    fresh, blocked = fresh_build()
    checks, rows = run(saved, fresh, blocked)
    meta = dict(task='A27-02', modules=MODULES, record_sha256=sha256(raw).hexdigest())
    ctl = None
    if a.controls:
        base = json.loads(RECORD[0].read_text())
        assert sha256(RECORD[0].read_bytes()).hexdigest() == RECORD[1] and not blocked
        ctl = controls(base, fresh)
        empty = Path(tempfile.mkdtemp(prefix='a27-02g-')).resolve()
        try:
            nf, why = fresh_build(env=dict(os.environ, GIT_DIR=str(empty)))
        finally:
            shutil.rmtree(empty)
        c2, r2 = run(base, nf, why)
        ctl['unchanged record, history unavailable (GIT_DIR empty)'] = dict(
            exit=exit_code(r2), checks=sorted({k['verdict'] for k in c2}), reason=why,
            rows={r['population']: r['status'] for r in r2})
    write(a.out, meta, checks, rows, ctl)
    print('checks:', {v: sum(k['verdict'] == v for k in checks) for v in dict.fromkeys(k['verdict'] for k in checks)})
    for r in rows:
        print(f"{r['population']} | {r['total']} | {r['status']}")
    if ctl:
        for name, c in ctl.items():
            if isinstance(c, list):
                print(f"{name}: {c}")
            elif 'detected' in c:
                print(f"{name}: {c['detected']}/{c['of']} detected {c['verdicts']}, exits {c['exits']}, "
                      f"other checks affected {c['other_checks_affected']}")
            else:
                print(f"{name}: exit {c['exit']} {c['checks']} {c['rows']}")
    return exit_code(rows)


if __name__ == '__main__':
    sys.exit(main())
