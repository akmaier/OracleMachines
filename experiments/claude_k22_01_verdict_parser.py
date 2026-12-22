"""K22-01: an explicit verdict parser for H22-11's archived verification protocol.
H22-11 counts a negative control as passing when the verifier did not accept ('ok': not accepted); J22-10 then classified
the responses, but its fallback calls any non-zero exit with a non-empty last line a semantic rejection. Here a negative is
a rejection only when the response matches the documented verdict and exit of the command H22-11 runs:
  certificate  verifier/verify_certificate_v11.py FILE (its __main__): exactly one stdout line, 'ACCEPT' with exit 0, or
               'REJECT: <reason>' (reason non-empty) with exit 1; nothing on stderr.
  model        H22-11's MODEL one-liner around verify_model.verify: exactly one stdout line, 'None' with exit 0 (accept), or
               one of verify_model.verify's documented reasons ('unknown format', 'cnf hash mismatch', '"true" must be a
               list of positive integers', 'clause N falsified') with exit 1; nothing on stderr.
Everything else is 'unknown' and kept with its full response and the reason it does not match (undocumented exit, signal,
stderr output, verdict contradicting the exit, extra stdout lines, empty output, undocumented reason).
Two inputs are parsed:
  fresh     the 16 J22-10 copies (full copy + one-file omissions of H22-11's 15 DEPS) are rebuilt and H22-11's check is
            run unchanged in each, with its subprocess calls recorded in full (stdout, stderr, exit); only the existing
            verifier commands run, no solver;
  stored    J22-10's diagnostics.json, which keeps only the last stdout line (100 chars) and a stderr tail: a response that
            fits there can be 'consistent' but never a confirmed rejection, since extra stdout lines are not retained.
Inert stubs (J22-10's ten plus exit 1 with ACCEPT, exit 2 with an unknown option, a signal after a REJECT line, mixed
stdout, truncated stderr, undocumented model reason) are run through a full capture and through H22-11's verify().
Output: experiments/results/k22-01-verdict-parser/verdicts.json.
Run from the repository root: python3 -m experiments.claude_k22_01_verdict_parser
Written by Opus (Claude Opus 5.5) for todo.md task K22-01.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from experiments.claude_h22_11_x253_portable import DEPS
from experiments.claude_j22_10_control_diagnostics import norm

OUT = Path('experiments/results/k22-01-verdict-parser')
J22_10 = Path('experiments/results/j22-10-control-diagnostics/diagnostics.json')
MODEL_REASONS = re.compile(r'(unknown format|cnf hash mismatch|"true" must be a list of positive integers|clause [1-9]\d* falsified)')


def parse(kind, rc, stdout, stderr):
    """full response -> (verdict, why); verdict in accept / reject / unknown"""
    lines = stdout.splitlines()
    if rc is None or rc < 0:
        return 'unknown', f'terminated by signal {-rc}' if rc else 'no exit status'
    if rc not in (0, 1):
        return 'unknown', f'undocumented exit {rc}'
    if stderr:
        return 'unknown', 'output on stderr'
    if not lines:
        return 'unknown', 'empty stdout'
    if len(lines) > 1:
        return 'unknown', f'{len(lines)} stdout lines (one documented)'
    v = lines[0]
    if kind == 'cert':
        acc, rej = v == 'ACCEPT', v.startswith('REJECT: ') and v[8:].strip() != ''
    else:
        acc, rej = v == 'None', MODEL_REASONS.fullmatch(v) is not None
    if rc == 0 and acc:
        return 'accept', 'documented acceptance'
    if rc == 1 and rej:
        return 'reject', 'documented rejection'
    if rc == 1 and acc:
        return 'unknown', 'acceptance line with exit 1'
    if rc == 0 and rej:
        return 'unknown', 'rejection line with exit 0'
    return 'unknown', f'undocumented verdict line with exit {rc}'


def parse_stored(kind, rc, last, err):
    """a J22-10 / H22-11 record keeps the last stdout line and a stderr tail only"""
    v, why = parse(kind, rc, last + '\n' if last else '', err)
    if v == 'unknown':
        return v, why
    return f'{v} (consistent, unconfirmed)', 'only the last stdout line is retained'


DRIVER = '''
import json, subprocess, sys
cap = []
class S:
    def run(self, cmd, **kw):
        p = subprocess.run(cmd, **kw)
        cap.append(dict(rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
        return p
res, error = None, None
try:
    import experiments.claude_h22_11_x253_portable as H
    H.subprocess = S()
    res = H.check()
except BaseException as ex:
    error = repr(ex)[-200:]
print(json.dumps(dict(res=res, cap=cap, error=error)))
'''


def run_copy(root):
    env = {k: v for k, v in os.environ.items() if k not in ('SCRATCH', 'PYTHONPATH')}
    p = subprocess.run([sys.executable, '-c', DRIVER], cwd=root, capture_output=True, text=True, env=env, timeout=3600)
    try:
        return json.loads(p.stdout)
    except ValueError:
        return dict(res=None, cap=[], error=norm(p.stderr.strip()[-200:]))


def assess(name, out):
    row = dict(copy=name, check_completed=out['res'] is not None, error=out['error'] and norm(out['error']))
    res = out['res']
    if res is None:
        row.update(calls_recorded=len(out['cap']), positives=None, negatives=None)
        return row
    calls = [('positive', e['source'], None, e['replay']) for e in res['entries']]          # H22-11's call order
    calls += [(c['control'], c['witness'], c.get('source_from'), c['result']) for c in res['controls']]
    kinds = {e['source']: e['kind'] for e in res['entries']}
    assert len(calls) == len(out['cap'])
    pos, neg = [], []
    for (role, wit, src, rec), cap in zip(calls, out['cap']):
        kind = kinds[wit]
        assert rec['rc'] == cap['rc']
        v, why = parse(kind, cap['rc'], cap['stdout'], cap['stderr'])
        sv, swhy = parse_stored(kind, rec['rc'], rec['last'], rec['err'])
        r = dict(role=role, kind=kind, witness=wit, source_from=src, rc=cap['rc'], stdout=norm(cap['stdout']), stderr=norm(cap['stderr']),
                 verdict=v, why=why, stored_verdict=sv, h22_11_accepted=rec['accepted'])
        if role == 'positive':
            pos.append(r)
        else:
            r['h22_11_counted_ok'] = not rec['accepted']
            neg.append(r)
    row.update(positives=pos, negatives=neg,
               positive_verdicts=dict(Counter(r['verdict'] for r in pos)),
               negative_verdicts=dict(Counter(r['verdict'] for r in neg)),
               negative_unknown_reasons=dict(Counter(r['why'] for r in neg if r['verdict'] == 'unknown')),
               negatives_counted_ok_by_h22_11=sum(r['h22_11_counted_ok'] for r in neg),
               negatives_explicitly_rejected=sum(r['verdict'] == 'reject' for r in neg))
    return row


def stubs():
    """(name, verifier body or None (absent), kind, expected strict verdict); a model stub defines verify_model.verify"""
    return [
        ('clean acceptance (certificate)', 'print("ACCEPT")', 'cert', 'accept'),
        ('clean acceptance (model)', 'def verify(p):\n    return True, None', 'model', 'accept'),
        ('clean rejection (certificate)', 'import sys; print("REJECT: clause 3 not implied"); sys.exit(1)', 'cert', 'reject'),
        ('clean rejection (model)', 'def verify(p):\n    return False, "cnf hash mismatch"', 'model', 'reject'),
        ('import failure', 'import verify_certificate_absent_module', 'cert', 'unknown'),
        ('crash', 'print("checking"); 1/0', 'cert', 'unknown'),
        ('verifier script absent', None, 'cert', 'unknown'),
        ('verifier stops on a missing input file', 'open("absent_proof.rup")', 'cert', 'unknown'),
        ('exit 0, garbage verdict line', 'print("~~~ 0x00 ~~~")', 'cert', 'unknown'),
        ('exit 1, empty output', 'import sys; sys.exit(1)', 'cert', 'unknown'),
        ('exit 0, empty output', 'pass', 'cert', 'unknown'),
        ('exit 1 with ACCEPT', 'import sys; print("ACCEPT"); sys.exit(1)', 'cert', 'unknown'),
        ('exit 2 with unknown option', 'import sys; print("usage: verify_certificate_v11.py CERT", file=sys.stderr); '
                                       'print("verify_certificate_v11.py: error: unrecognized arguments: --fast", file=sys.stderr); sys.exit(2)', 'cert', 'unknown'),
        ('signal after a REJECT line', 'import os, signal, sys; print("REJECT: clause 3 not implied", flush=True); os.kill(os.getpid(), signal.SIGKILL)', 'cert', 'unknown'),
        ('mixed stdout (progress line, then REJECT)', 'import sys; print("loaded 12 clauses"); print("REJECT: clause 3 not implied"); sys.exit(1)', 'cert', 'unknown'),
        ('truncated stderr (long warning, then REJECT)', 'import sys; print("W" * 300, file=sys.stderr); print("REJECT: clause 3 not implied"); sys.exit(1)', 'cert', 'unknown'),
        ('model: undocumented reason', 'def verify(p):\n    return False, "REJECT: looks wrong"', 'model', 'unknown'),
    ]


def run_stubs():
    import experiments.claude_h22_11_x253_portable as H
    from experiments.claude_j22_10_control_diagnostics import classify
    rows, here = [], Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, body, kind, exp) in enumerate(stubs()):
            d = Path(tmp) / str(i)
            (d / 'verifier').mkdir(parents=True)
            (d / 'w.json').write_text('{}')
            if body is not None:
                (d / 'verifier' / ('verify_certificate_v11.py' if kind == 'cert' else 'verify_model.py')).write_text(body + '\n')
            cmd = [sys.executable, 'verifier/verify_certificate_v11.py', 'w.json'] if kind == 'cert' else [sys.executable, '-c', H.MODEL, 'w.json']
            p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=60)
            v, why = parse(kind, p.returncode, p.stdout, p.stderr)
            os.chdir(d)
            try:
                r = H.verify(kind, d / 'w.json')
            finally:
                os.chdir(here)
            sv, _ = parse_stored(kind, r['rc'], r['last'], r['err'])
            rows.append(dict(stub=name, kind=kind, rc=p.returncode, stdout=norm(p.stdout)[-200:], stderr=norm(p.stderr)[-200:],
                             verdict=v, why=why, expected=exp, as_expected=v == exp,
                             h22_11_counted_as_rejected=not r['accepted'], j22_10_class=classify(r, kind), stored_verdict=sv))
    return rows


def main():
    assert len(DEPS) == 15
    stub_rows = run_stubs()
    assert all(r['as_expected'] for r in stub_rows), [r for r in stub_rows if not r['as_expected']]
    with tempfile.TemporaryDirectory() as tmp:
        def one(arg):
            i, omit = arg
            d = Path(tmp) / f'c{i}'
            for p in DEPS:
                if p != omit:
                    (d / p).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, d / p)
            subprocess.run(['git', 'init', '-q', str(d)], check=True)
            return assess(omit or 'full copy', run_copy(d))
        with ThreadPoolExecutor(4) as ex:
            rows = list(ex.map(one, enumerate([None] + DEPS)))
    j10 = {r['copy']: r for r in json.loads(J22_10.read_bytes())['copies']}
    stored = []
    for r in rows:
        s = j10[r['copy']]
        r['j22_10_control_classes'] = s.get('control_classes')
        if s['controls'] is None:
            continue
        for c in s['controls']:
            kind = 'cert' if c['control'] == 'omitted proof' else next(p['kind'] for p in s['positives'] if p['source'] == c['witness'])
            sv, why = parse_stored(kind, c['rc'], c['last'], c['err_tail'])
            stored.append(dict(copy=r['copy'], control=c['control'], witness=c['witness'], source_from=c['source_from'],
                               j22_10_class=c['cls'], stored_verdict=sv, why=why))
        if r['negatives'] is not None:
            assert [(c['control'], c['witness'], c['source_from'], c['rc']) for c in s['controls']] == \
                   [(n['role'], n['witness'], n['source_from'], n['rc']) for n in r['negatives']], r['copy']
    done = [r for r in rows if r['check_completed']]
    neg = [n for r in done for n in r['negatives']]
    summ = dict(copies=len(rows), checks_completed=len(done),
                not_completed=sorted(r['copy'] for r in rows if not r['check_completed']),
                full_copy=dict(positives=rows[0]['positive_verdicts'], negatives=rows[0]['negative_verdicts'],
                               unknown_reasons=rows[0]['negative_unknown_reasons']),
                negatives=len(neg), counted_ok_by_h22_11=sum(n['h22_11_counted_ok'] for n in neg),
                explicit_rejections=sum(n['verdict'] == 'reject' for n in neg), unknown=sum(n['verdict'] == 'unknown' for n in neg),
                accepted=sum(n['verdict'] == 'accept' for n in neg),
                unknown_reasons=dict(Counter(n['why'] for n in neg if n['verdict'] == 'unknown')),
                omissions_negatives=dict(n=sum(len(r['negatives']) for r in done[1:]),
                                         counted_ok=sum(n['h22_11_counted_ok'] for r in done[1:] for n in r['negatives']),
                                         explicit_rejections=sum(n['verdict'] == 'reject' for r in done[1:] for n in r['negatives'])),
                per_copy={r['copy']: dict(completed=r['check_completed'], positives=r.get('positive_verdicts'), negatives=r.get('negative_verdicts'),
                                          counted_ok=r.get('negatives_counted_ok_by_h22_11'), j22_10=r['j22_10_control_classes']) for r in rows},
                stored_records=dict(n=len(stored), verdicts=dict(Counter(s['stored_verdict'] for s in stored)),
                                    j22_10_semantic_rejection_vs_stored=dict(Counter(s['stored_verdict'] for s in stored if s['j22_10_class'] == 'semantic rejection'))),
                fresh_vs_j22_10_semantic=dict(Counter((n['verdict']) for r, s in ((r, j10[r['copy']]) for r in done)
                                                      for n, c in zip(r['negatives'], s['controls']) if c['cls'] == 'semantic rejection')),
                stubs=dict(n=len(stub_rows), as_expected=sum(r['as_expected'] for r in stub_rows),
                           h22_11_counted_rejected_but_unknown=[r['stub'] for r in stub_rows if r['h22_11_counted_as_rejected'] and r['verdict'] == 'unknown'],
                           j22_10_semantic_but_unknown=[r['stub'] for r in stub_rows if r['j22_10_class'] == 'semantic rejection' and r['verdict'] != 'reject']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'verdicts.json').write_text(json.dumps(dict(summary=summ, stubs=stub_rows, copies=rows, stored=stored), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
