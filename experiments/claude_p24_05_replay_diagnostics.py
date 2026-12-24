"""P24-05: do replay diagnostics survive summaries?
Inputs (read only): O23-01's 300 bundle outcomes (binding.json; original, substituted, missing); one existing example of
each checker type from the deposits (a model for verify_model, a v11 and a v13 certificate with a rup sidecar, a bare rup
for check_rup as O23-01 calls it), copied into temporary directories; the unchanged checkers; and the unchanged
summarizers that turn a checker run into a record: K20-22's replay() and X207's replay() (both imported and called on
the temporary copies), O23-01's outcome() and summarize(), the producers' fit rule and N23-09's label rule.
  outcomes   O23-01's three outcomes per bundle traced through its own summary: which diagnostics are kept;
  checkers   per checker type, in a temporary directory: original, rejected (another input's proof, or a falsified
             model), missing proof or witness file, missing statement file, malformed witness, and a harness timeout
             (subprocess timeout before the checker can finish); for each, the exit status, stdout (last line), stderr
             (last line) and whether a traceback was printed;
  summaries  each case through each summarizer; the point where a rejection and a missing-file error become equal is
             listed per summarizer.
No checker is modified, no record or deposit is changed, no solver is run.
Output: experiments/results/p24-05-replay-diagnostics/diagnostics.json
Run from the repository root: python3 -m experiments.claude_p24_05_replay_diagnostics     (serial)
Written by Opus (Claude Opus 5.5) for todo.md task P24-05.
"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_o23_01_proof_binding import RUP, ROOT, outcome as o23_outcome

R = Path('experiments/results')
OUT = Path('experiments/results/p24-05-replay-diagnostics')
CODE = [
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "return f\"{kind}:{'ok' if pr.returncode == 0 else 'FAIL'}\", cpu, (pr.stdout.strip().splitlines() or [''])[-1][:120]"),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "return 'missing', None, None"),
    ('e98aae10d', 'experiments/claude_x207_replay_v8.py', "return 'cert:' + ('ok' if pr.returncode == 0 else 'FAIL ' + pr.stdout.strip()[:80])"),
    ('e98aae10d', 'experiments/claude_x207_replay_v8.py', "return 'missing'"),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "r['fits_10s'] = r['total'] <= 10.0 and r['replay'].endswith('ok')"),
]
UNCHANGED_SINCE = {'experiments/claude_k20_22_replay_cpu.py': '0643d399d', 'experiments/claude_x207_replay_v8.py': '8467ce971',
                   'verifier/verify_model.py': '9f423f20c', 'verifier/verify_certificate_v11.py': '0fed5eab2',
                   'verifier/verify_certificate_v13.py': '6a1f0c594', 'verifier/verify_certificate.py': None}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def last(s):
    return (s.strip().splitlines() or [''])[-1][:160]


def run(cmd, cwd, timeout=600):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    return p


def describe(p, tmp):
    if p is None:
        return dict(exit=None, stdout_first='', stdout='', stderr='', traceback=False, category='harness timeout (no exit status)',
                    o23_01=None)
    tb = 'Traceback (most recent call last)' in p.stderr
    out = last(p.stdout).replace(tmp, '<tmp>')
    first = re.sub(r'"cpu": [0-9.e-]+', '"cpu": <cpu>', (p.stdout.strip().splitlines() or [''])[0])[:160].replace(tmp, '<tmp>')
    err = last(p.stderr).replace(tmp, '<tmp>')
    cat = ('accept' if p.returncode == 0 else
           'exception (traceback on stderr)' if tb else
           'rejection or error reported on stdout' if p.stdout.strip() else 'failure without output')
    return dict(exit=p.returncode, stdout_first=first, stdout=out, stderr=err, traceback=tb, category=cat,
                o23_01=o23_outcome(p).replace(tmp, '<tmp>'))


def layout(base, kind, files):
    for name, body in files.items():
        if body is not None:
            (base / name).write_bytes(body)


def cases_for(kind, bodies, donor):
    """file layouts named as the producers' replays expect them: NAME.cert.json / NAME.model.json next to NAME.cnf"""
    cnf = bodies['cnf']
    if kind == 'model':
        m = json.loads(bodies['model.json'])
        nvars = max(abs(l) for line in cnf.decode().splitlines() if line and line[0] not in 'cp%'
                    for l in map(int, line.split()) if l)
        bad = dict(m, true=sorted(set(range(1, nvars + 1)) - set(m['true'])))
        f = lambda **kw: {'w.cnf': cnf, 'w.model.json': bodies['model.json'], **kw}
        return {'original': f(), 'rejected (complemented assignment)': f(**{'w.model.json': json.dumps(bad).encode()}),
                'missing witness file': f(**{'w.model.json': None}), 'missing statement file': f(**{'w.cnf': None}),
                'malformed witness': f(**{'w.model.json': bodies['model.json'][:len(bodies['model.json']) // 2]})}
    if kind in ('v11', 'v13'):
        proof = json.loads(bodies['cert.json'])['proof']
        f = lambda **kw: {'w.cnf': cnf, 'w.cert.json': bodies['cert.json'], proof: bodies['rup'], **kw}
        return {'original': f(), "rejected (another input's proof)": f(**{proof: donor}),
                'missing proof file': f(**{proof: None}), 'missing statement file': f(**{'w.cnf': None}),
                'malformed witness': f(**{'w.cert.json': bodies['cert.json'][:len(bodies['cert.json']) // 2]})}
    f = lambda **kw: {'w.cnf': cnf, 'w.rup': bodies['rup'], **kw}
    return {'original': f(), "rejected (another input's proof)": f(**{'w.rup': donor}),
            'missing proof file': f(**{'w.rup': None}), 'missing statement file': f(**{'w.cnf': None}),
            'malformed witness': f(**{'w.rup': b'1 2 x\n'})}


def command(kind):
    if kind == 'model':
        return [sys.executable, '-I', str(ROOT / 'verifier' / 'verify_model.py'), 'w.model.json']
    if kind in ('v11', 'v13'):
        return [sys.executable, '-I', str(ROOT / 'verifier' / f'verify_certificate_{kind}.py'), 'w.cert.json']
    return [sys.executable, '-I', '-c', RUP, str(ROOT), 'w.cnf', 'w.rup']


def main():
    for commit, path, snippet in CODE:
        assert snippet in git('show', f'{commit}:{path}'), (commit, path)
    for path, c in UNCHANGED_SINCE.items():
        if c:
            assert git('log', '-1', '--format=%h', '--', path).strip() == c, path
    import experiments.claude_k20_22_replay_cpu as K22
    import experiments.claude_x207_replay_v8 as X207
    sys.path.insert(0, 'verifier')
    store = valid.Store()
    o1 = json.loads((R / 'o23-01-proof-binding/binding.json').read_bytes())
    # 1. O23-01's outcomes through its own summary
    kept = Counter()
    for b in o1['bundles']:
        for case in ('original', 'substituted', 'missing'):
            full = b[case]['checked']
            kept[f"{b['kind']} {case}: {full.split(':')[0]}"] += 1
    o1_summary_keys = {k: sorted(v['missing']['checked']) + sorted(v['substituted']['checked']) for k, v in o1['summary'].items()}
    # 2. one example per checker type
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    by_digest = {}
    for r in i05:
        for x in r['refs']:
            by_digest.setdefault(tuple(sorted(x['roles'].items())), x)
    picks = {}
    for b in o1['bundles']:
        k = 'bare' if b['kind'] == 'bare' else b['checker']
        if k not in picks:
            picks[k] = b
    ledger = json.loads((R / 'cnf-opus-dec23-evening-review/audit.json').read_bytes())['verified']
    model_ref = next(e for e in ledger if 'model.json' in e['hashes'])
    assert set(picks) == {'v11', 'v13', 'bare'}
    examples = {}
    for kind in ('model', 'v11', 'v13', 'bare'):
        if kind == 'model':
            x = by_digest[tuple(sorted(model_ref['hashes'].items()))]
            ident = dict(source=model_ref['hashes']['cnf'], ref=f"{model_ref['run']} {model_ref['call']}")
            donor = None
        else:
            b = picks[kind]
            x = by_digest[tuple(sorted(b['digests'].items()))]
            ident = dict(source=b['source'], ref=b['refs'][0], donor_rup=b['substituted']['donor_rup'])
            dref = next(y for r in i05 for y in r['refs'] if y['roles'].get('rup') == b['substituted']['donor_rup'])
            donor = store.get(dref['deposits']['rup'][-1])
        bodies = {role: store.get(x['deposits'][role][-1]) for role in x['roles']}
        res = {}
        for case, files in cases_for(kind, bodies, donor).items():
            with tempfile.TemporaryDirectory() as tmp:
                layout(Path(tmp), kind, files)
                d = describe(run(command(kind), tmp), tmp)
                # the producers' summarizers on the same files (they choose cert / model by file presence)
                k22_label, _, k22_out = K22.replay(tmp, 'w', verifier=f'verifier/verify_certificate_{kind}.py' if kind in ('v11', 'v13') else 'verifier/verify_certificate_v11.py')
                x207 = X207.replay(tmp, 'w', verifier=f'verifier/verify_certificate_{kind}.py' if kind in ('v11', 'v13') else 'verifier/verify_certificate_v11.py')
                d.update(k20_22_label=k22_label, k20_22_checker_out=(k22_out or '').replace(tmp, '<tmp>'),
                         x207_label=x207.replace(tmp, '<tmp>'),
                         label_rule_ok=k22_label.endswith('ok'))
            res[case] = d
        with tempfile.TemporaryDirectory() as tmp:
            layout(Path(tmp), kind, cases_for(kind, bodies, donor)['original'])
            res['harness timeout'] = describe(run(command(kind), tmp, timeout=1e-6), tmp)
        examples[kind] = dict(**ident, cases=res)
    assert all(e['cases']['original']['category'] == 'accept' for e in examples.values())
    # 3. per summarizer, the failure cases it can no longer tell apart (groups of equal outputs)
    views = {
        'exit status': lambda v: v['exit'],
        'stdout first line': lambda v: v['stdout_first'],
        'stdout last line': lambda v: v['stdout'],
        'stderr present': lambda v: bool(v['stderr']),
        'O23-01 outcome()': lambda v: v['o23_01'],
        'O23-01 summarize() key': lambda v: v['o23_01'].split(':')[0],
        'K20-22 replay label': lambda v: v['k20_22_label'],
        'K20-22 checker_out': lambda v: v['k20_22_checker_out'],
        'X207 replay label': lambda v: v['x207_label'],
        "fit rule (endswith 'ok')": lambda v: v['label_rule_ok'],
    }
    collapse = {}
    for kind, e in examples.items():
        fails = {c: v for c, v in e['cases'].items() if c not in ('original', 'harness timeout')}
        collapse[kind] = {}
        for name, f in views.items():
            groups = {}
            for c, v in fails.items():
                groups.setdefault(json.dumps(f(v)), []).append(c)
            rej = next(c for c in fails if c.startswith('rejected'))
            collapse[kind][name] = dict(distinct=len(groups),
                                        rejection_equal_to=sorted(c for g in groups.values() if rej in g for c in g if c != rej))
    summary = dict(
        o23_01_outcomes=dict(sorted(kept.items())), o23_01_summary_keys=o1_summary_keys,
        categories={k: {c: v['category'] for c, v in e['cases'].items()} for k, e in examples.items()},
        exits={k: {c: v['exit'] for c, v in e['cases'].items()} for k, e in examples.items()},
        k20_22_labels={k: {c: v.get('k20_22_label') for c, v in e['cases'].items() if 'k20_22_label' in v} for k, e in examples.items()},
        x207_labels={k: {c: v.get('x207_label', '')[:40] for c, v in e['cases'].items() if 'x207_label' in v} for k, e in examples.items()},
        rejection_equal_to=collapse)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'diagnostics.json').write_text(json.dumps(dict(summary=summary, code=CODE, examples=examples), indent=1,
                                                     sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
