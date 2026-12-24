"""Q24-02: check the AS9 files found by Q24-01 with the existing checkers only.
Inputs (read only): Q24-01's trace.json (pinned); the retained scratch witness files it lists (re-hashed, must be
unchanged); one intact archived model bundle and one intact v11 certificate bundle from the deposits (the examples P24-05
used, located the same way); the unchanged checkers verifier/verify_model.py and verifier/verify_certificate_v11.py.
  available  per input digest: which original and witness files exist (input .cnf, models, certificates, named proofs),
             and the first missing role in the order a checker needs them: cnf, witness, proof named by the certificate;
  classify   a missing-file classification made before any checker runs (file presence, in that order), validated on
             copies of the intact examples in temporary directories: complete, cnf removed, witness removed, proof
             removed. Each copy is also run through its checker (on the witness path even when it is absent), so the checker's own exit status and output are recorded
             next to the classification (P24-05: exit 1 for rejection and for missing files alike);
  run        each retained AS9 witness, copied under its original tag into its own temporary directory, run once through
             the checker for its format (verify_model for oracle-model-1, verify_certificate_v11 for oracle-cert-1, as
             T19-15's replay used); the output is compared with the intact example's matching missing-file copy;
  answers    an independently checked answer (a checker accepting the original input and the witness now) is kept apart
             from the replay recorded in the T19-15 log for the timed call.
No solver or producer is run; no input or proof is regenerated. Checkers are run serially.
Output: experiments/results/q24-02-as9-files/files.json
Run from the repository root: python3 -m experiments.claude_q24_02_as9_files [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task Q24-02.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_o23_01_proof_binding import ROOT

R = Path('experiments/results')
OUT = Path('experiments/results/q24-02-as9-files')
Q1 = ('q24-01-as9-trace/trace.json', 'f5f4b5aa8c1487991d6b95f6d1b04fc292e59a9078a16ffbbd1e44066466d369')
SCRATCH = Path('/private/tmp/claude-501/-Users-maier-Documents-code/d6e9f62c-1863-48a0-8d53-b7c9d8b37a0d/scratchpad')
UNCHANGED_SINCE = {'verifier/verify_model.py': '9f423f20c', 'verifier/verify_certificate_v11.py': '0fed5eab2'}
KEYS = ('exit', 'stdout', 'stdout_first', 'stderr', 'error_type')
CHECKER = {'oracle-model-1': 'verify_model.py', 'oracle-cert-1': 'verify_certificate_v11.py'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def first_missing(d, stem):
    """classification by presence, before any checker runs"""
    if not (d / f'{stem}.cnf').is_file():
        return 'cnf'
    w = next((d / f'{stem}.{s}' for s in ('model.json', 'cert.json') if (d / f'{stem}.{s}').is_file()), None)
    if w is None:
        return 'witness'
    proof = json.loads(w.read_bytes()).get('proof')
    if proof and not (d / proof).is_file():
        return 'proof'
    return None


def check(d, stem, role):
    w = f'{stem}.{role}'
    fmt = 'oracle-model-1' if role == 'model.json' else 'oracle-cert-1'
    p = subprocess.run([sys.executable, '-I', str(ROOT / 'verifier' / CHECKER[fmt]), w], cwd=d, capture_output=True,
                       text=True, timeout=600)
    norm = lambda s: re.sub(r'"cpu": [0-9.e-]+', '"cpu": <cpu>', (s.strip().splitlines() or [''])[-1]).replace(str(d), '<tmp>').replace(stem, '<stem>')[:200]
    tb = 'Traceback (most recent call last)' in p.stderr
    err = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ''
    first = (p.stdout.strip().splitlines() or [''])[0].replace(str(d), '<tmp>').replace(stem, '<stem>')[:200]
    return dict(ran=True, checker=CHECKER[fmt], exit=p.returncode, stdout=norm(p.stdout), stdout_first=first,
                stderr=norm(err), traceback=tb,
                error_type=err.split(':')[0] if tb else None)


def main(scratch=SCRATCH):
    scratch = Path(scratch)
    b = (R / Q1[0]).read_bytes()
    assert sha256(b).hexdigest() == Q1[1]
    q1 = json.loads(b)
    for path, c in UNCHANGED_SINCE.items():
        assert git('log', '-1', '--format=%h', '--', path).strip() == c, path
    # 1. intact archived examples (as P24-05 located them)
    store = valid.Store()
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    by_roles = {}
    for r in i05:
        for x in r['refs']:
            by_roles.setdefault(tuple(sorted(x['roles'].items())), (r['source'], x))
    o1 = json.loads((R / 'o23-01-proof-binding/binding.json').read_bytes())
    v11 = next(b for b in o1['bundles'] if b['kind'] != 'bare' and b['checker'] == 'v11')
    ledger = json.loads((R / 'cnf-opus-dec23-evening-review/audit.json').read_bytes())['verified']
    mref = next(e for e in ledger if 'model.json' in e['hashes'])
    examples = {'model': by_roles[tuple(sorted(mref['hashes'].items()))],
                'v11 certificate': by_roles[tuple(sorted(v11['digests'].items()))]}
    validation = {}
    for kind, (src, x) in examples.items():
        bodies = {role: store.get(x['deposits'][role][-1]) for role in x['roles']}
        assert all(sha256(v).hexdigest() == x['roles'][k] for k, v in bodies.items()) and sha256(bodies['cnf']).hexdigest() == src
        wrole = 'model.json' if 'model.json' in bodies else 'cert.json'
        proof = json.loads(bodies[wrole]).get('proof')
        stem = 'ex'
        files = {f'{stem}.cnf': bodies['cnf'], f'{stem}.{wrole}': bodies[wrole]}
        if proof:
            files[proof] = bodies['rup']
            # the certificate names its own proof file; keep that name
        cases = {'complete': {}, 'cnf removed': {f'{stem}.cnf': None}, 'witness removed': {f'{stem}.{wrole}': None}}
        if proof:
            cases['proof removed'] = {proof: None}
        res = {}
        for case, change in cases.items():
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                for n, body in {**files, **change}.items():
                    if body is not None:
                        (d / n).write_bytes(body)
                res[case] = dict(classified=first_missing(d, stem), checker=check(d, stem, wrole))
        expect = {'complete': None, 'cnf removed': 'cnf', 'witness removed': 'witness', 'proof removed': 'proof'}
        assert all(res[c]['classified'] == expect[c] for c in res), res
        assert res['complete']['checker']['exit'] == 0
        validation[kind] = dict(source=src, roles=x['roles'], location=x['deposits'][wrole][-1], cases=res)
    # 2. the retained AS9 files
    inputs = []
    runs = Counter()
    for e in q1['entries']:
        files = []
        for c in e['scratch']['t19_15_calls']:
            for role, f in c['present'].items():
                files.append((f"t1915/certs/{c['tag']}.{role}", c['tag'], role, f, c['at']))
        for role, f in e['scratch']['as9_witness'].items():
            files.append((f"as9/certs/{e['name']}.{role}", e['name'], role, f, 'AS9 eval (tag = name)'))
        checked = []
        for rel, tag, role, f, at in sorted(files):
            body = (scratch / rel).read_bytes()
            assert sha256(body).hexdigest() == f['sha256'], rel            # unchanged since Q24-01
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                (d / f'{tag}.{role}').write_bytes(body)
                cls = first_missing(d, tag)
                out = check(d, tag, role)
            ref = validation['model' if role == 'model.json' else 'v11 certificate']['cases']['cnf removed']['checker']
            same = {k: out[k] for k in KEYS} == {k: ref[k] for k in KEYS}
            runs[(role, cls, out['exit'], same)] += 1
            checked.append(dict(file=rel, call=at, role=role, sha256=f['sha256'], witness_cnf_sha256=f['witness_cnf_sha256'],
                                classified=cls, checker=out, same_as_intact_example_with_cnf_removed=same))
        avail = dict(cnf=e['scratch']['input'] is not None,
                     witnesses=dict(Counter(x['role'] for x in checked)),
                     named_proofs=sum(1 for c in e['scratch']['t19_15_calls'] for r in c['present'] if r.startswith('named proof')))
        order = ['cnf', 'witness'] + (['proof'] if e['truth'] is False else [])
        first = next((r for r in order if (r == 'cnf' and not avail['cnf']) or (r == 'witness' and not checked)
                      or (r == 'proof' and avail['named_proofs'] == 0)), None)
        log_replays = Counter(c['replay'] for c in e['scratch']['t19_15_calls'] if c['replay'])
        inputs.append(dict(digest=e['full_digest'], name=e['name'], truth=e['truth'], t19_15=e['t19_15'],
                           available=avail, first_missing_role=first,
                           missing_roles=[r for r in order if (r == 'cnf' and not avail['cnf']) or
                                          (r == 'witness' and not checked) or (r == 'proof' and avail['named_proofs'] == 0)],
                           independently_checked_answer=False,
                           log_replays_of_timed_calls=dict(log_replays), files=checked))
    summary = dict(
        q24_01=Q1[1][:8], inputs=len(inputs),
        first_missing_role=dict(Counter(i['first_missing_role'] for i in inputs)),
        missing_roles=dict(Counter(' + '.join(i['missing_roles']) + (' (SAT)' if i['truth'] else ' (UNSAT)') for i in inputs)),
        retained_files_run=sum(runs.values()),
        runs={f'{r} classified {c} exit {x} same as intact cnf-removed {s}': n for (r, c, x, s), n in sorted(runs.items())},
        independently_checked_answers=sum(i['independently_checked_answer'] for i in inputs),
        log_replays_of_timed_calls=dict(sum((Counter(i['log_replays_of_timed_calls']) for i in inputs), Counter())),
        validation={k: {c: dict(classified=v['classified'], exit=v['checker']['exit'], stdout_first=v['checker']['stdout_first'],
                                stderr=v['checker']['stderr'])
                        for c, v in ex['cases'].items()} for k, ex in validation.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'files.json').write_text(json.dumps(dict(summary=summary, validation=validation, inputs=inputs), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*sys.argv[1:])
