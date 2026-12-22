"""H22-07: the v4 fast JSON protocol and the line-based protocol, tested separately on inert fixtures.
Line-based (v11 / verify_model): G22-07's strict() convention, imported unchanged.
v4 fast JSON (verify_certificate_v4_fast.py, read from its main()): stdout is one JSON record per certificate
  {"certificate", "verified", "reason", "cpu"} followed by one summary {"total", "failed"}; exit 0 iff failed == 0 and
  at least one certificate, else 1; it writes nothing to stderr. Supported outcomes (json_strict(), defined here):
  accepted            exit 0, every stdout line parses, exactly the records then the summary, every record verified true
                      with reason null, summary total = #records, failed = 0, stderr empty
  semantic rejection  exit 1, every line parses, same shape, >= 1 record verified false with a reason string, summary
                      failed = #false records, total = #records, stderr empty
  accepted (summary only)  the recorded capture kept only the last line (G22-02's clone log): exit 0 and the summary
                      {"total": n >= 1, "failed": 0}; the per-certificate records were not retained (flagged)
  checker crash / signal / timeout / invalid invocation   as G22-07
  process failure     exit 1 with a failed record whose reason starts 'error: ' -- v4 fast catches every exception
                      (a missing cnf, an unreadable file) and reports it as verified false, so it is not a rejection
  indeterminate       every other combination: malformed JSON, extra diagnostics (non-JSON stdout lines or any stderr),
                      contradictory status (record vs summary vs exit code), nonzero exit with a clean acceptance, empty
                      output, an acceptance line of the other protocol
Fixtures (inert children: python -c printing fixed text, exiting or signalling) are classified by both conventions and
by F21-02's check_once (unchanged, exit-code based); real
controls: v4 fast on a COPY of G22-02's 02894 certificate, a copy with a flipped cnf_sha256 and a copy without its cnf. The ten recorded
G22-02 v4 fast / v11 responses (clone.json) are classified as recorded.
Output: experiments/results/h22-07-v4fast-protocol/run.json.
Run from the repository root: python3 -m experiments.claude_h22_07_v4fast_protocol
Written by Opus (Claude Opus 5.5) for todo.md task H22-07.
"""
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile

import experiments.claude_g22_07_diagnostic_boundaries as G07

R = Path('experiments/results')
OUT = R / 'h22-07-v4fast-protocol'
PY = sys.executable
REC = ('certificate', 'verified', 'reason', 'cpu')


def json_strict(c):
    if 'launch_error' in c:
        return 'invalid invocation', c['launch_error']
    if c.get('killed'):
        return 'timeout', 'killed at the deadline'
    if c.get('status') is not None and os.WIFSIGNALED(c['status']):
        return 'signal', f'signal {os.WTERMSIG(c["status"])}'
    if G07.TB.search(c['err']):
        return 'checker crash', (c['err'].strip().splitlines() or [''])[-1][:120]
    if c['exit'] == 2 and not c['out'].strip():
        return 'invalid invocation', c['err'].strip()[:120]
    if c['err'].strip():
        return 'indeterminate', 'stderr is not part of the protocol: ' + c['err'].strip()[:80]
    lines = c['out'].splitlines()
    if not lines:
        return 'indeterminate', f'empty output, exit {c["exit"]}'
    try:
        objs = [json.loads(l) for l in lines]
    except ValueError:
        return 'indeterminate', 'a stdout line is not JSON'
    if not all(isinstance(o, dict) for o in objs):
        return 'indeterminate', 'a stdout line is not a JSON object'
    *recs, summ = objs
    if set(summ) != {'total', 'failed'} or any(set(r) != set(REC) for r in recs):
        return 'indeterminate', 'records / summary do not have the protocol keys'
    if not recs:
        if c.get('truncated') and c['exit'] == 0 and summ['failed'] == 0 and summ['total'] >= 1:
            return 'accepted (summary only)', 'per-certificate records not retained in the recorded capture'
        return 'indeterminate', 'summary without per-certificate records'
    bad = [r for r in recs if r['verified'] is not True]
    if summ['total'] != len(recs) or summ['failed'] != len(bad):
        return 'indeterminate', f'summary {summ} contradicts the records ({len(recs)} records, {len(bad)} not verified)'
    if any(r['verified'] is True and r['reason'] is not None for r in recs) or any(r['verified'] is False and not isinstance(r['reason'], str) for r in recs) \
            or any(not isinstance(r['verified'], bool) for r in recs):
        return 'indeterminate', 'a record contradicts itself (verified vs reason)'
    if not bad and c['exit'] == 0:
        return 'accepted', f'{len(recs)} record(s) verified'
    if bad and c['exit'] == 1:
        if any(r['reason'].startswith('error: ') for r in bad):
            return 'process failure', 'exception inside the checker reported as a failed record: ' + next(r['reason'] for r in bad if r['reason'].startswith('error: '))[:100]
        return 'semantic rejection', bad[0]['reason'][:120]
    return 'indeterminate', f'exit {c["exit"]} contradicts {len(bad)} failed record(s)'


def child(out='', err='', code=0, sig=None):
    body = f'import sys, os, signal; sys.stdout.write({out!r}); sys.stdout.flush(); sys.stderr.write({err!r}); sys.stderr.flush(); '
    body += f'os.kill(os.getpid(), signal.{sig})' if sig else f'sys.exit({code})'
    return [PY, '-c', body]


def fixtures():
    ok = json.dumps(dict(certificate='a.cert.json', verified=True, reason=None, cpu=0.1))
    no = json.dumps(dict(certificate='a.cert.json', verified=False, reason='clause 3 is not RUP', cpu=0.1))
    s0, s1 = json.dumps(dict(total=1, failed=0)), json.dumps(dict(total=1, failed=1))
    L = lambda *x: '\n'.join(x) + '\n'
    return [  # name, command, intended json_strict outcome
        ('clean acceptance', child(L(ok, s0), code=0), 'accepted'),
        ('clean rejection', child(L(no, s1), code=1), 'semantic rejection'),
        ('malformed JSON record', child(L('{"certificate": "a.cert.json", "verified": tru', s0), code=0), 'indeterminate'),
        ('malformed summary (truncated)', child(L(ok, '{"total": 1, "fai'), code=0), 'indeterminate'),
        ('extra diagnostic line on stdout', child(L(ok, 'warning: slow path', s0), code=0), 'indeterminate'),
        ('extra diagnostics on stderr', child(L(ok, s0), err='DeprecationWarning: x\n', code=0), 'indeterminate'),
        ('contradictory: record verified, summary failed 1', child(L(ok, s1), code=1), 'indeterminate'),
        ('contradictory: record failed, summary failed 0, exit 0', child(L(no, s0), code=0), 'indeterminate'),
        ('contradictory: verified true with a reason', child(L(json.dumps(dict(certificate='a', verified=True, reason='x', cpu=0)), s0), code=0), 'indeterminate'),
        ('nonzero exit with clean acceptance', child(L(ok, s0), code=1), 'indeterminate'),
        ('exit 0 with a clean rejection', child(L(no, s1), code=0), 'indeterminate'),
        ('unconventional exit 3', child(L(ok, s0), code=3), 'indeterminate'),
        ('signal after clean acceptance', child(L(ok, s0), sig='SIGKILL'), 'signal'),
        ('empty output, exit 0', child('', code=0), 'indeterminate'),
        ('empty output, exit 1', child('', code=1), 'indeterminate'),
        ('summary only, no record (live)', child(L(s0), code=0), 'indeterminate'),
        ('line protocol ACCEPT given to the JSON protocol', child(L('ACCEPT'), code=0), 'indeterminate'),
        ('traceback', child('', err='Traceback (most recent call last):\n  File "x"\nValueError: y\n', code=1), 'checker crash'),
        ('invalid invocation (exit 2, usage on stderr)', child('', err='usage: ...\n', code=2), 'invalid invocation'),
        ('missing script', [PY, '/nonexistent/h22-07/verify.py', 'x'], 'invalid invocation'),
    ]


def real_controls(tmp):
    man = {c['call']: c for c in json.loads((R / 'g22-02-unlinked-successes/manifest.json').read_text())['calls']}
    c = man['02894__v7k23']
    with tarfile.open(R / 'g22-02-unlinked-successes/successes.tar.gz') as tf:
        data = {m.name: tf.extractfile(m).read() for m in tf.getmembers()}
    d = Path(tmp)
    for k, f in c['files'].items():
        (d / f['name']).write_bytes(data[f['sha256']])
    cert = d / c['files']['cert.json']['name']
    j = json.loads(cert.read_bytes())
    cases = {'valid certificate copy': cert}
    for case, mutate in (('copy with flipped cnf_sha256', 'hash'), ('copy without its cnf', 'nocnf')):
        sub = d / mutate
        sub.mkdir()
        for k, f in c['files'].items():
            if not (mutate == 'nocnf' and k == 'cnf'):
                (sub / f['name']).write_bytes(data[f['sha256']])
        if mutate == 'hash':
            j2 = dict(j, cnf_sha256=('0' if j['cnf_sha256'][0] != '0' else '1') + j['cnf_sha256'][1:])
            (sub / cert.name).write_text(json.dumps(j2))
        cases[case] = sub / cert.name
    out = {}
    for name, p in cases.items():
        cap = G07.capture([PY, 'verifier/verify_certificate_v4_fast.py', str(p)], 120)
        out[name] = dict(exit=cap.get('exit'), out=cap.get('out', '')[-300:], err=cap.get('err', '')[-200:],
                         json_strict=json_strict(cap), line_strict=G07.strict(cap, 'v11'))
    return out


def main():
    import experiments.claude_f21_02_single_launch as F02
    rows = []
    for name, cmd, want in fixtures():
        cap = G07.capture(cmd, 20)
        got = json_strict(cap)
        try:
            f02 = F02.check_once(cmd, 20)[0]
        except Exception as e:
            f02 = 'exception escaped check_once: ' + type(e).__name__
        rows.append(dict(fixture=name, exit=cap.get('exit'), out=cap.get('out', '')[:200], err=cap.get('err', '')[:120],
                         json_strict=got, intended=want, ok=got[0] == want, line_strict=G07.strict(cap, 'v11'), f21_02=f02,
                         f21_02_decisive_but_indeterminate=want == 'indeterminate' and f02 in ('accepted', 'checker rejection')))
    rec = []
    for call, v in json.loads((R / 'g22-02-unlinked-successes/clone.json').read_text())['calls'].items():
        for prot, r in v.items():
            if not prot.startswith('verify'):
                continue
            cap = dict(exit=r['rc'], status=None, out=r['out'] + '\n', err='', killed=False, truncated=True)
            got = json_strict(cap) if prot.endswith('v4_fast') else G07.strict(dict(cap, status=0), 'v11')
            rec.append(dict(call=call, verifier=prot, rc=r['rc'], out=r['out'], classified=got))
    with tempfile.TemporaryDirectory() as tmp:
        real = real_controls(tmp)
    summ = dict(fixtures=len(rows), fixtures_as_intended=sum(r['ok'] for r in rows),
                json_outcomes={k: sum(r['json_strict'][0] == k for r in rows) for k in sorted({r['json_strict'][0] for r in rows})},
                line_protocol_on_same_fixtures={k: sum(r['line_strict'][0] == k for r in rows) for k in sorted({r['line_strict'][0] for r in rows})},
                f21_02_on_same_fixtures={k: sum(r['f21_02'] == k for r in rows) for k in sorted({r['f21_02'] for r in rows})},
                f21_02_decisive_on_indeterminate=[(r['fixture'], r['f21_02']) for r in rows if r['f21_02_decisive_but_indeterminate']],
                recorded_g22_02={f"{r['verifier']}: {r['classified'][0]}": sum(1 for x in rec if x['verifier'] == r['verifier'] and x['classified'][0] == r['classified'][0]) for r in rec},
                real_controls={k: v['json_strict'][0] for k, v in real.items()},
                real_controls_ok=real['valid certificate copy']['json_strict'][0] == 'accepted' and real['copy with flipped cnf_sha256']['json_strict'][0] == 'semantic rejection'
                and real['copy without its cnf']['json_strict'][0] == 'process failure')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, fixtures=rows, recorded_g22_02=rec, real_controls=real), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for r in rows:
        print(f"{r['fixture'][:50]:50s} json={r['json_strict'][0]:24s} line={r['line_strict'][0]:18s} f21_02={r['f21_02']:18s} {'ok' if r['ok'] else 'MISMATCH'}")


if __name__ == '__main__':
    main()
