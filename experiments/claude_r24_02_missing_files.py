"""R24-02: separate missing files from checker failures, without the AS9 scratch directory.
Inputs (read only): Q24-02's historical files.json (pinned; never rewritten); the two intact archived bundles Q24-02 used
(a model and a v11 certificate, located the same way, read through N23-01's Store); the unchanged checkers
verifier/verify_model.py and verifier/verify_certificate_v11.py. Q24-02's classifier and checker wrapper are imported
unchanged. No scratch path is opened.
  controls   the seven archived controls of Q24-02 (model: complete, cnf removed, witness removed; v11: those three
             and proof removed), rebuilt from the deposits in temporary directories and compared field by field with
             the historical validation;
  rejection  genuine rejections with every file present (cnf of the other bundle; model with an emptied assignment;
             certificate with an emptied proof), to show the checker's exit status alone does not separate a rejection
             from a missing file;
  outcome    a decision rule that consults file presence first: a missing role gives 'unavailable: <role> missing' and
             the checker's verdict is not used; only a complete set can be 'accepted' or 'rejected';
  absent     the twelve AS9 inputs with no file at all: each run through the rule in an empty directory (and its checker
             on the absent witness path), asserting zero are counted as verifier rejections;
  historical the 70 file observations of Q24-02, kept as a separate historical record; their host checks are reported
             as not run here.
No solver or producer is run; nothing is regenerated. Checkers are run serially.
Output: experiments/results/r24-02-missing-files/missing.json
Run from the repository root: python3 -m experiments.claude_r24_02_missing_files
Written by Opus (Claude Opus 5.5) for todo.md task R24-02.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_q24_02_as9_files import KEYS, UNCHANGED_SINCE, check, first_missing, git

R = Path('experiments/results')
OUT = Path('experiments/results/r24-02-missing-files')
Q2 = ('q24-02-as9-files/files.json', '9116876a989c44628036e3d5e5c9b558c82311ab7a3b56b40c33a496ec38656a')
Q1 = ('q24-01-as9-trace/trace.json', 'f5f4b5aa8c1487991d6b95f6d1b04fc292e59a9078a16ffbbd1e44066466d369')
EXPECT = {'complete': None, 'cnf removed': 'cnf', 'witness removed': 'witness', 'proof removed': 'proof'}


def pinned(p, h):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == h, p
    return json.loads(b)


def examples():
    """The two intact bundles, located exactly as Q24-02 located them."""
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
    out = {}
    for kind, (src, x) in {'model': by_roles[tuple(sorted(mref['hashes'].items()))],
                           'v11 certificate': by_roles[tuple(sorted(v11['digests'].items()))]}.items():
        bodies = {role: store.get(x['deposits'][role][-1]) for role in x['roles']}
        assert all(sha256(v).hexdigest() == x['roles'][k] for k, v in bodies.items())
        assert sha256(bodies['cnf']).hexdigest() == src
        wrole = 'model.json' if 'model.json' in bodies else 'cert.json'
        out[kind] = dict(source=src, x=x, bodies=bodies, wrole=wrole, proof=json.loads(bodies[wrole]).get('proof'))
    return out


def files_of(ex, stem='ex'):
    f = {f'{stem}.cnf': ex['bodies']['cnf'], f"{stem}.{ex['wrole']}": ex['bodies'][ex['wrole']]}
    if ex['proof']:
        f[ex['proof']] = ex['bodies']['rup']
    return f


def outcome(d, stem, role):
    """Presence first; the checker's verdict counts only for a complete file set."""
    cls = first_missing(d, stem)
    out = check(d, stem, role)
    if cls is not None:
        return dict(outcome=f'unavailable: {cls} missing', classified=cls, checker=out)
    return dict(outcome='accepted' if out['exit'] == 0 else 'rejected', classified=None, checker=out)


def run(files, stem, role):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for n, body in files.items():
            if body is not None:
                (d / n).write_bytes(body)
        return outcome(d, stem, role)


def main():
    q2 = pinned(*Q2)
    q1 = pinned(*Q1)
    for path, c in UNCHANGED_SINCE.items():
        assert git('log', '-1', '--format=%h', '--', path).strip() == c, path
    ex = examples()
    # 1. the seven archived controls
    controls, compared = {}, Counter()
    for kind, e in ex.items():
        files = files_of(e)
        cases = {'complete': {}, 'cnf removed': {'ex.cnf': None}, 'witness removed': {f"ex.{e['wrole']}": None}}
        if e['proof']:
            cases['proof removed'] = {e['proof']: None}
        res = {}
        for case, change in cases.items():
            r = run({**files, **change}, 'ex', e['wrole'])
            assert r['classified'] == EXPECT[case]
            hist = q2['validation'][kind]['cases'][case]
            same = r['classified'] == hist['classified'] and r['checker'] == hist['checker']
            compared['equal' if same else 'different'] += 1
            res[case] = dict(r, historical_equal=same)
        assert e['source'] == q2['validation'][kind]['source'] and e['x']['roles'] == q2['validation'][kind]['roles']
        controls[kind] = dict(source=e['source'], roles=e['x']['roles'], cases=res)
    assert compared == {'equal': 7}
    # 2. genuine rejections with every file present
    m, c = ex['model'], ex['v11 certificate']
    empty_model = json.dumps(dict(json.loads(m['bodies']['model.json']), true=[])).encode()
    rejections = {
        'model with the other bundle\'s cnf': run({**files_of(m), 'ex.cnf': c['bodies']['cnf']}, 'ex', 'model.json'),
        'model with an emptied assignment': run({**files_of(m), 'ex.model.json': empty_model}, 'ex', 'model.json'),
        'certificate with the other bundle\'s cnf': run({**files_of(c), 'ex.cnf': m['bodies']['cnf']}, 'ex', 'cert.json'),
        'certificate with an emptied proof': run({**files_of(c), c['proof']: b''}, 'ex', 'cert.json'),
    }
    assert all(r['outcome'] == 'rejected' for r in rejections.values()), rejections
    missing_exits = {r['checker']['exit'] for k in controls for case, r in controls[k]['cases'].items() if case != 'complete'}
    reject_exits = {r['checker']['exit'] for r in rejections.values()}
    # 3. the twelve AS9 inputs with no file at all
    absent = []
    for e in q1['entries']:
        role = 'model.json' if e['truth'] else 'cert.json'
        with tempfile.TemporaryDirectory() as tmp:
            assert not any(Path(tmp).iterdir())
            r = outcome(Path(tmp), e['name'], role)
        absent.append(dict(digest=e['full_digest'], name=e['name'], truth=e['truth'], role=role, outcome=r['outcome'],
                           checker_exit=r['checker']['exit'], checker_stdout_first=r['checker']['stdout_first'],
                           checker_stderr=r['checker']['stderr']))
    assert all(a['outcome'] == 'unavailable: cnf missing' for a in absent)
    rejected_absent = sum(a['outcome'] == 'rejected' for a in absent)
    assert rejected_absent == 0
    # a naive exit-status rule would have counted every absent input as rejected
    naive = sum(a['checker_exit'] != 0 for a in absent)
    # 4. the 70 historical observations, kept apart
    historical = [dict(digest=i['digest'], file=f['file'], call=f['call'], role=f['role'], sha256=f['sha256'],
                       witness_cnf_sha256=f['witness_cnf_sha256'], historical_classified=f['classified'],
                       historical_exit=f['checker']['exit'],
                       historical_same_as_cnf_removed=f['same_as_intact_example_with_cnf_removed'],
                       check_now='not run: host file not opened by this pass')
                  for i in q2['inputs'] for f in i['files']]
    assert len(historical) == 70
    summary = dict(
        q24_02=Q2[1][:8], controls_equal_to_historical=f"{compared['equal']}/7",
        checker_exit_on_missing_file=sorted(missing_exits), checker_exit_on_rejection=sorted(reject_exits),
        exit_status_separates_missing_from_rejection=not (missing_exits & reject_exits),
        rejections={k: dict(outcome=r['outcome'], exit=r['checker']['exit'], stdout_first=r['checker']['stdout_first'],
                            stderr=r['checker']['stderr']) for k, r in rejections.items()},
        absent_inputs=len(absent), absent_by_outcome=dict(Counter(a['outcome'] for a in absent)),
        absent_counted_as_rejection=rejected_absent, absent_nonzero_checker_exit=naive,
        historical_observations=len(historical),
        historical_by_classification={f'{c} missing, exit {x}': n for (c, x), n in Counter(
            (h['historical_classified'], h['historical_exit']) for h in historical).items()},
        historical_checks_now='not run (host files unavailable to this pass): 70',
        independently_checked_answers=0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'missing.json').write_text(json.dumps(dict(summary=summary, controls=controls, rejections=rejections,
                                                      absent=absent, historical=historical),
                                                 indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
