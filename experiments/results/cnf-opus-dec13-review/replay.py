"""Run from the repository root with PYTHONPATH=. python3 replay.py x4|x127|audit WORK."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from experiments import claude_x4_role_correspondence as x4
from experiments import claude_x105_policy_v7 as v7
from experiments import claude_x127_third_holdout as holdout

work = Path(sys.argv[2]).resolve()
work.mkdir(parents=True, exist_ok=True)


def ledger(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def digest(data):
    return sha256(data).hexdigest()


def check_output(source, src, folder, prefix, answer):
    # Use a fresh checker process and bind its input to the original bytes.
    raw = src.read_bytes()
    assert digest(raw) == source['sha256']
    suffix = '.model.json' if answer else '.cert.json'
    found = list(folder.glob(prefix + '*' + suffix))
    for path in sorted(found):
        stem = path.name.removesuffix(suffix)
        data = json.loads(path.read_bytes())
        assert data['cnf_sha256'] == source['sha256'] and (folder / (stem + '.cnf')).read_bytes() == raw
        if answer:
            checker = 'verify_model'
            true = set(data['true'])
            for line in raw.splitlines():
                if line[:1] not in (b'p', b'c') and line.strip():
                    lits = list(map(int, line.split()))
                    assert lits[-1] == 0 and any((abs(lit) in true) == (lit > 0) for lit in lits[:-1])
        else:
            checker = {'oracle-cert-4': 'verify_certificate_v4', 'oracle-cert-1': 'verify_certificate'}[data['format']]
        run = subprocess.run([sys.executable, 'verifier/' + checker + '.py', str(path)], capture_output=True, text=True)
        if run.returncode == 0 and json.loads(run.stdout.splitlines()[0])['verified']:
            return dict(kind=data.get('kind', 'model'), witness_sha256=digest(path.read_bytes()))
    raise AssertionError((prefix, answer, found))


def run_x4():
    panel = work / 'x4'
    sources = x4.build(panel)
    saved = {r['id']: r for r in ledger(x4.OUT / 'run.jsonl')}
    assert len(sources) == len(saved) == 54
    for name, hashed in json.loads(v7.MANIFEST.read_bytes())['files'].items():
        assert digest(Path(name).read_bytes()) == hashed
    blind_dir = panel / 'blind'
    blind_dir.mkdir(exist_ok=True)

    def one(source):
        sid = source['id']
        src = panel / 'src' / (sid + '.cnf')
        raw = src.read_bytes()
        assert digest(raw) == saved[sid]['sha256'] == source['sha256']
        original, _, _ = x4.base(source['k'], source['n'], source['p'], source['truth'])
        mp = {int(v): (i, sign) for v, (i, sign) in json.loads((panel/'maps'/(sid+'.json')).read_bytes())['map'].items()}
        assert set(mp) == {abs(x) for c in original for x in c}
        assert len({i for i, sign in mp.values()}) == len(mp) and all(i > 0 and sign in (-1, 1) for i, sign in mp.values())
        def mapped(lit):
            var, sign = mp[abs(lit)]
            return var * sign * (1 if lit > 0 else -1)
        image = Counter(tuple(sorted(mapped(lit) for lit in c)) for c in original)
        observed = Counter(tuple(sorted(map(int, l.split()[:-1]))) for l in raw.splitlines() if l and l[:1] not in (b'c', b'p'))
        assert image == observed
        # Neither worker receives the map, generator parameters or truth.
        blind = x4.call('blind', src, blind_dir)
        candidate = holdout.call_policy('experiments.claude_x105_policy_v7', 'v7', panel, sid)
        row = dict(id=sid, sha256=source['sha256'], truth=source['truth'], map_checked=True,
                   blind=blind['result'], v7=candidate)
        if blind['result'] == 'certified':
            assert not source['truth']
            row['blind_check'] = check_output(source, src, blind_dir, sid+'__x4blind', False)
        if candidate['result'] == 'certified':
            assert candidate['answer'] is source['truth']
            row['v7_check'] = check_output(source, src, panel/'certs_v7', sid+'__v7', candidate['answer'])
        return row

    with ThreadPoolExecutor(3) as pool, (work/'x4.jsonl').open('w') as out:
        for row in pool.map(one, sources):
            print(json.dumps(row), file=out, flush=True)


def audit():
    panel = work/'x127'
    original = {r['id']: r for r in ledger(holdout.OUT/'run.jsonl')}
    fresh = ledger(work/'outputs127'/'run.jsonl')
    assert len(original) == len(fresh) == len({r['id'] for r in fresh}) == 164
    reviewed = []
    for r in fresh:
        sid = r['id']
        src = panel/'src'/(sid+'.cnf')
        assert original[sid]['sha256'] == r['sha256'] == digest(src.read_bytes())
        for arm in ('v7', 'v7j'):
            ev = r[arm]
            assert ev['result'] in ('timeout', 'open', 'certified'), (sid, ev)
            if ev['result'] == 'certified':
                assert type(ev['answer']) is bool and (r['truth'] is None or ev['answer'] == r['truth'])
                ev['checked'] = check_output(r, src, panel/('certs_'+arm), sid+'__'+arm, ev['answer'])
        reviewed.append(r)
    write(work/'x127-checked.json', reviewed)
    x = ledger(work/'x4.jsonl')
    assert len(x) == len({r['id'] for r in x}) == 54
    s = json.loads((work/'outputs127'/'run.json').read_bytes())['summary']
    keep = ['n', 'bases', 'v7j', 'v7', 'v7j_only', 'v7_only', 'first_presentation', 'all_presentations', 'by_truth', 'residual', 'timeouts']
    summary = dict(x127={k:s[k] for k in keep},
        differences_from_archive={a:[r['id'] for r in reviewed if original[r['id']][a]['result'] != r[a]['result']] for a in ('v7', 'v7j')},
        x4=dict(inputs=len(x), map_checks=sum(r['map_checked'] for r in x), blind_proofs=sum('blind_check' in r for r in x),
                v7_by_truth=dict(Counter(str(r['truth']) for r in x if 'v7_check' in r)),
                blind_by_outcome=dict(Counter(r['blind'] for r in x))),
        x127_artifacts={a:dict(Counter(r[a]['checked']['kind'] for r in reviewed if 'checked' in r[a])) for a in ('v7','v7j')})
    write(work/'summary.json', summary)


if sys.argv[1] == 'x4':
    run_x4()
elif sys.argv[1] == 'x127':
    holdout.OUT = work/'outputs127'
    holdout.run(work/'x127')
elif sys.argv[1] == 'audit':
    audit()
else:
    raise SystemExit('expected x4, x127 or audit')
