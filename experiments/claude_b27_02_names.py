"""B27-02: judge a saved coverage report against the reviewed list of 25 named comparisons, whatever the fresh build
returns. The required names, their order and the claims each supports come from the reviewed L26-06 report.json
(pinned), cross-checked against the reviewed A27-02 checks.csv; a fresh build that returns fewer (or other) names
never shortens the list.
Prerequisites. Each named check needs one producer: the L26-01 export (18 checks), L26-02 categories (6) or L26-03
exclusions (1). Every claim also needs the two K26-06 readers (original, companion). Each prerequisite is probed in a
subprocess and reported with its status, the exact reason if unavailable, and the checks and claims that depend on it.
Each required name in the saved record is judged (A27-02's verdicts, its helpers imported unchanged and pinned):
  verified, missing, duplicated, disagreement, stale flag, differs  as in A27-02
  unavailable          the name's prerequisite is unavailable, whether or not the fresh build returned values for it
                       (saved entry present once, internally consistent and flagged; saved-side failures still fail)
  not produced         the fresh build lacks the name although its prerequisite reports no failure -> unavailable
  reference disagrees  the fresh build's own values for the name contradict each other -> check failed
A name the fresh build returns outside the 25 is `unexpected in fresh build` (check failed); a saved name outside the
25 is `unexpected`. A claim's status is the worst of its supporting checks (A27-02 prefixes) and the fresh status of
the same claim, which carries the readers. Exit 0 every claim verified, 1 a check failed, 2 otherwise unavailable.
Outputs: experiments/results/b27-02-names/{checks.csv, claims.csv, prerequisites.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_b27_02_names [--record report.json] [--out DIR]
  [--controls]
Written by Opus (Claude Opus 5.5) for todo.md task B27-02.
"""
import argparse
import copy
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

MODULES = {'experiments/claude_a27_02_checks.py': '3a2bcaa74628dcb52f216ea9bcefc2d2f52547a214d8a3d3d2e63e82c245a0b3',
           'experiments/claude_l26_06_report.py': '29b38c47823b19915f65f40fab0faebd95625694c61643866605b56bce0aea82'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_a27_02_checks as a2  # noqa: E402

R = Path('experiments/results')
OUT = R / 'b27-02-names'
REVIEWED = (R / 'l26-06-report/report.json', '99ad42839bcdaeb7b0163f13ba745a745584d443829266d89bd1d0be97f93880')
A27_02 = (R / 'a27-02-checks/checks.csv', '0115a15a05c1af0906bc827524aeb4e26623e515380b1dfbb345feaffe938e5e')
SEVERITY = {**a2.SEVERITY, 'unavailable': 1, 'not produced': 1, 'reference disagrees': 2,
            'unexpected in fresh build': 2}
PRODUCERS = {'L26-01 export': 'the export of the coverage tables (claude_l26_05_status.export)',
             'L26-02 categories': 'claude_l26_02_categories.reference (named categories from the raw positions)',
             'L26-03 exclusions': 'claude_l26_03_exclusions.reference (the 97 exclusions from the raw rows)'}
READERS = 'K26-06 readers (original, companion)'
PROBE = r'''
import json, sys
out = {}
for name, mod in (('L26-02 categories', 'claude_l26_02_categories'), ('L26-03 exclusions', 'claude_l26_03_exclusions')):
    try:
        m = __import__('experiments.' + mod, fromlist=['x'])
        m.reference()
        out[name] = dict(status='available')
    except Exception as e:
        cmd = getattr(e, 'cmd', None)
        out[name] = dict(status='unavailable', reason=type(e).__name__ + (': ' + ' '.join(map(str, cmd)) if cmd else ''))
print(json.dumps(out))
'''


def producer(name):
    return ('L26-02 categories' if name.endswith('(L26-02)') else 'L26-03 exclusions' if name.endswith('(L26-03)')
            else 'L26-01 export')


def reviewed():
    """The reviewed record: its 25 names (in order) and its rows and claims."""
    p, h = REVIEWED
    assert sha256(p.read_bytes()).hexdigest() == h, p
    assert sha256(A27_02[0].read_bytes()).hexdigest() == A27_02[1], A27_02[0]
    rec = json.loads(p.read_text())
    names = [c['check'] for c in rec['cross_checks']]
    a27 = [r['check'] for r in csv.DictReader(io.StringIO(A27_02[0].read_text())) if r['required'] == 'True']
    assert len(names) == len(set(names)) == 25 and names == a27, 'reviewed names disagree with A27-02'
    return names, rec


def fresh(env=None):
    """Fresh L26-06 build and prerequisite probe; returns (record or None, prerequisites)."""
    tmp = Path(tempfile.mkdtemp(prefix='b27-02-')).resolve()
    try:
        p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_l26_06_report', '--out', str(tmp)],
                           capture_output=True, text=True, env=env)
        rec = json.loads((tmp / 'report.json').read_text()) if (tmp / 'report.json').is_file() else None
        build = dict(exit=p.returncode, traceback='Traceback' in p.stderr)
    finally:
        shutil.rmtree(tmp)
    q = subprocess.run([sys.executable, '-B', '-c', PROBE], capture_output=True, text=True, env=env)
    probe = json.loads(q.stdout) if q.stdout.startswith('{') else {
        k: dict(status='unavailable', reason=f'probe failed (exit {q.returncode})') for k in PRODUCERS if k != 'L26-01 export'}
    pre = {'L26-01 export': dict(status='available') if rec is not None and rec.get('export_exit') == 0 else
           dict(status='unavailable', reason='fresh build produced no record' if rec is None else
                f"export exit {rec.get('export_exit')}"), **probe}
    if rec is None:
        pre[READERS] = dict(status='unavailable', reason='fresh build produced no record')
    else:
        bad = {k: v['exit'] for k, v in rec['inputs'].items() if v.get('role_check') != 'passed'}
        pre[READERS] = (dict(status='available') if not bad else
                        dict(status='unavailable', reason='; '.join(f'{k} reader exit {e}' for k, e in sorted(bad.items()))))
    return rec, dict(build=build, prerequisites=pre)


def judge(names, saved, rec, pre):
    """One verdict per required name, then unexpected names on either side."""
    by = {}
    for c in saved.get('cross_checks', []):
        if isinstance(c, dict):
            by.setdefault(c.get('check'), []).append(c)
    fby = {}
    for c in (rec or {}).get('cross_checks', []):
        fby.setdefault(c['check'], []).append(c)
    out = []
    for n in names:
        found, ref, prod = by.get(n, []), fby.get(n, []), producer(n)
        prereq = pre[prod]
        if not found:
            v, why = 'missing', 'absent from the saved record'
        elif len(found) > 1:
            v, why = 'duplicated', f'present {len(found)} times'
        elif not a2.internal(found[0]):
            s = found[0]
            v, why = 'disagreement', f"values contradict each other ({a2.short(s.get('a'))} vs {a2.short(s.get('b'))})"
        elif found[0].get('agree') is not True:
            v, why = 'stale flag', f"values agree but the stored flag is {a2.short(found[0].get('agree'))}"
        elif prereq['status'] != 'available':
            # values from a producer that reports a failure are not evidence, even if it returned them
            v, why = 'unavailable', f"{prod} unavailable: {prereq.get('reason', '')}" + \
                (f'; the fresh build returned its values anyway' if len(ref) == 1 else '')
        elif len(ref) != 1:
            v, why = 'not produced', f'the fresh build returned the name {len(ref)} times; {prod} reports no failure'
        elif not a2.internal(ref[0]):
            v, why = 'reference disagrees', f"fresh values contradict each other ({a2.short(ref[0].get('a'))} vs " \
                                             f"{a2.short(ref[0].get('b'))})"
        elif (found[0]['a'], found[0]['b']) != (ref[0]['a'], ref[0]['b']):
            v, why = 'differs', f"values agree with each other but not with the fresh build " \
                                f"({a2.short(found[0]['b'])} vs {a2.short(ref[0]['b'])})"
        else:
            v, why = 'verified', ''
        out.append(dict(check=n, producer=prod, verdict=v, why=why, required=True))
    for n in fby:
        if n not in names:
            out.append(dict(check=n, producer='', verdict='unexpected in fresh build', why='not a reviewed name',
                            required=False))
    for n in by:
        if n not in names:
            out.append(dict(check=str(n), producer='', verdict='unexpected', why='not a reviewed name', required=False))
    return out


def claims(base, rec, checks, pre):
    """Claims of the reviewed record, judged by their supporting checks and the fresh status of the same claim."""
    fresh_st = {(c['row'], c['claim']): c['status'] for r in (rec or {}).get('rows', []) for c in r['claims']}
    rows = []
    for r in base['rows']:
        out = []
        for c in r['claims']:
            mine = [k for k in checks if a2.supports(k['check'], c) or (not k['required'] and not any(
                a2.supports(k['check'], x) for rr in base['rows'] for x in rr['claims']))]
            needs = sorted({k['producer'] for k in mine if k['producer']} | {READERS})
            gone = [p for p in needs if pre[p]['status'] != 'available']
            bad = [k for k in mine if SEVERITY[k['verdict']] == 2]
            weak = [k for k in mine if SEVERITY[k['verdict']] == 1]
            fs = fresh_st.get((c['row'], c['claim']), 'unavailable: claim absent from the fresh build')
            if bad or fs.startswith('check failed'):
                st = 'check failed: ' + '; '.join(f"{k['verdict']}: {k['check']}" for k in bad) if bad else fs
            elif weak or gone or fs.startswith('unavailable'):
                st = 'unavailable: ' + '; '.join([f"{k['verdict']}: {k['check']}" for k in weak] +
                                                 [f'prerequisite {p} unavailable' for p in gone] +
                                                 ([fs] if fs.startswith('unavailable') and not gone else []))
            else:
                st = 'verified'
            out.append(dict(row=c['row'], claim=c['claim'], checks=len([k for k in mine if k['required']]),
                            prerequisites=needs, status=st))
        s = [c['status'] for c in out]
        rows.append(dict(population=r['population'], total=r['total'], claims=out,
                         status='check failed' if any(x.startswith('check failed') for x in s) else
                         'unavailable' if any(x.startswith('unavailable') for x in s) else 'verified'))
    return rows


def dependents(names, base, pre):
    """Per prerequisite: status, reason, the checks it produces and the claims that depend on it."""
    out = {}
    for p, info in pre.items():
        cks = [n for n in names if producer(n) == p] if p != READERS else []
        cls = [f"{c['row']}: {c['claim']}" for r in base['rows'] for c in r['claims']
               if p == READERS or any(a2.supports(n, c) for n in cks)]
        out[p] = dict(info, produces=PRODUCERS.get(p, 'reader stages of every claim'), checks=cks,
                      n_checks=len(cks), claims=cls, n_claims=len(cls))
    return out


def exit_code(rows):
    st = {r['status'] for r in rows}
    return 1 if 'check failed' in st else 2 if 'unavailable' in st else 0


def evaluate(names, base, saved, rec, pre):
    checks = judge(names, saved, rec, pre)
    rows = claims(base, rec, checks, pre)
    return checks, rows


def controls(names, base, full, nohist):
    """The A27-02 controls repeated with full and with missing history, plus a shortened and an extended fresh
    list. Each saved-record edit is applied to a copy of the reviewed record."""
    out = {}

    def case(saved, ctx):
        rec, pre = ctx
        checks, rows = evaluate(names, base, saved, rec, pre['prerequisites'])
        return dict(exit=exit_code(rows), listed=sum(k['required'] for k in checks),
                    checks={v: sum(k['verdict'] == v for k in checks) for v in sorted({k['verdict'] for k in checks})},
                    rows={r['population']: r['status'] for r in rows if r['status'] != 'verified'})

    def family(label, edit, ctx):
        res = {}
        for i, n in enumerate(names):
            rec = copy.deepcopy(base)
            edit(rec, i, n)
            checks, rows = evaluate(names, base, rec, ctx[0], ctx[1]['prerequisites'])
            res[n] = dict(verdict=next(k['verdict'] for k in checks if k['check'] == n), exit=exit_code(rows),
                          listed=sum(k['required'] for k in checks))
        v = [r['verdict'] for r in res.values()]
        return dict(of=len(names), verdicts={x: v.count(x) for x in sorted(set(v))},
                    exits=sorted({r['exit'] for r in res.values()}), listed=sorted({r['listed'] for r in res.values()}),
                    verified=v.count('verified'))

    def omit(rec, i, n):
        del rec['cross_checks'][i]

    def contra(rec, i, n):
        rec['cross_checks'][i] = a2.mutate(rec['cross_checks'][i])

    def dup(rec, i, n):
        rec['cross_checks'].insert(i + 1, copy.deepcopy(rec['cross_checks'][i]))

    for label, ctx in (('full history', full), ('missing history (GIT_DIR empty)', nohist)):
        out[f'{label}: unchanged'] = case(base, ctx)
        out[f'{label}: missing name (each of the 25 deleted)'] = family('', omit, ctx)
        out[f'{label}: conflicting value (each of the 25, stale flag true)'] = family('', contra, ctx)
        out[f'{label}: duplicated name (each of the 25)'] = family('', dup, ctx)
        rec = copy.deepcopy(base)
        rec['cross_checks'].reverse()
        out[f'{label}: reordered (list reversed)'] = case(rec, ctx)
        rec = copy.deepcopy(base)
        rec['cross_checks'] = rec['cross_checks'][18:] + rec['cross_checks'][:18]
        out[f'{label}: reordered (the seven L26-02 / L26-03 checks first)'] = case(rec, ctx)
    # the fresh build itself returns a shorter or a longer list while every prerequisite reports success
    rec, pre = full
    short = dict(copy.deepcopy(rec), cross_checks=[c for c in rec['cross_checks']
                                                    if c['check'] != names[-1]])
    out['fresh build silently omits one name (prerequisites available)'] = case(base, (short, pre))
    short7 = dict(copy.deepcopy(rec), cross_checks=rec['cross_checks'][:18])
    out['fresh build returns only the 18 export names (prerequisites available)'] = case(base, (short7, pre))
    longer = dict(copy.deepcopy(rec), cross_checks=rec['cross_checks'] + [dict(check='extra (control)', a=1, b=1,
                                                                                agree=True)])
    out['fresh build returns a 26th name'] = case(base, (longer, pre))
    contr = copy.deepcopy(rec)
    contr['cross_checks'][0] = a2.mutate(contr['cross_checks'][0])
    out['fresh build contradicts itself on one name'] = case(base, (contr, pre))
    # the saved record is also shortened to 18, as the fresh build is without history: never success
    rec18 = dict(copy.deepcopy(base), cross_checks=base['cross_checks'][:18])
    out['saved and fresh both shortened to 18 (history missing)'] = case(rec18, nohist)
    out['saved and fresh both shortened to 18 (prerequisites available)'] = case(rec18, (short7, pre))
    return out


def write(out, checks, rows, prereq, ctl=None):
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'checks.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['check', 'producer', 'required', 'verdict', 'why'])
        for k in checks:
            w.writerow([k['check'], k['producer'], k['required'], k['verdict'], k['why']])
    with (out / 'claims.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['population', 'total', 'row_status', 'claim', 'checks', 'prerequisites', 'claim_status'])
        for r in rows:
            for c in r['claims']:
                w.writerow([r['population'], r['total'], r['status'], c['claim'], c['checks'],
                            ' + '.join(c['prerequisites']), c['status']])
    (out / 'prerequisites.json').write_text(json.dumps(prereq, indent=1, sort_keys=True, ensure_ascii=False) + '\n')
    if ctl is not None:
        (out / 'controls.json').write_text(json.dumps(ctl, indent=1, sort_keys=True, ensure_ascii=False) + '\n')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_b27_02_names')
    ap.add_argument('--record', type=Path, default=REVIEWED[0], help='a saved L26-06 report.json')
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--controls', action='store_true', help='also run the controls (writes controls.json)')
    a = ap.parse_args(argv)
    names, base = reviewed()
    try:
        saved = json.loads(a.record.read_bytes())
        assert isinstance(saved, dict) and isinstance(saved.get('cross_checks', []), list)
    except (OSError, ValueError, AssertionError):
        saved = {}
    rec, info = fresh()
    pre = info['prerequisites']
    checks, rows = evaluate(names, base, saved, rec, pre)
    prereq = dict(task='B27-02', modules=MODULES, reviewed=dict(record=str(REVIEWED[0]), sha256=REVIEWED[1],
                                                                a27_02_checks=A27_02[1], names=len(names)),
                  build=info['build'], prerequisites=dependents(names, base, pre))
    ctl = None
    if a.controls:
        empty = Path(tempfile.mkdtemp(prefix='b27-02g-')).resolve()
        try:
            nohist = fresh(env=dict(os.environ, GIT_DIR=str(empty)))
        finally:
            shutil.rmtree(empty)
        ctl = controls(names, base, (rec, info), nohist)
        ctl['missing history: prerequisites'] = dependents(names, base, nohist[1]['prerequisites'])
        ctl['missing history: fresh build'] = dict(nohist[1]['build'], names=len(nohist[0]['cross_checks'])
                                                   if nohist[0] else None)
    write(a.out, checks, rows, prereq, ctl)
    print('checks:', {v: sum(k['verdict'] == v for k in checks) for v in dict.fromkeys(k['verdict'] for k in checks)})
    for p, d in prereq['prerequisites'].items():
        print(f"prerequisite {p}: {d['status']} {d.get('reason', '')} -> {d['n_checks']} checks, {d['n_claims']} claims")
    for r in rows:
        print(f"{r['population']} | {r['total']} | {r['status']}")
    if ctl:
        for k, v in ctl.items():
            if k.startswith('missing history: '):
                continue
            print(f"{k}: exit {v['exits'] if 'exits' in v else v['exit']} listed {v['listed']} {v.get('checks') or v['verdicts']}")
        for p, d in ctl['missing history: prerequisites'].items():
            print(f"  without history, {p}: {d['status']} {d.get('reason', '')}")
    return exit_code(rows)


if __name__ == '__main__':
    sys.exit(main())
