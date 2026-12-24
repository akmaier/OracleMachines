"""T24-04: the scope of the W6 file statements for the 199 timed K20-22 originals.
Inputs (read only): K20-22's driver at its freeze commit 0643d399d (asserted unchanged at the result commit e990a4ff9),
AE6.call and two worker emitters at the same commit (snippets asserted); K20-22's log; T24-02's table (pinned); W6's
id table; Y20-18's id list; E21-01's index and k20-22-y2018 bundle (members read in memory, every digest recomputed).
Four statements are kept apart, per call:
  intended path      the driver picks SCRATCH/w6/src/<id>.cnf from the id alone;
  hash before launch whether the driver compares the file to a digest before it launches the worker;
  worker digest      the worker hashes the bytes it reads and writes that digest (cnf_sha256) into the witness, next to
                     a copy of those bytes (<id>.cnf); measured here from the deposited witness;
  parent digest      whether the driver's row keeps any digest;
  later measurement  E21-01's hashing of the files the run left (Dec 21), with its own bindings.
One SAT and one UNSAT example are given in full. No worker or checker is run.
Output: experiments/results/t24-04-w6-scope/scope.json
Run from the repository root: python3 -m experiments.claude_t24_04_w6_scope
Written by Opus (Claude Opus 5.5) for todo.md task T24-04.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 't24-04-w6-scope'
FREEZE, RESULT = '0643d399d', 'e990a4ff9'
DRIVER = 'experiments/claude_k20_22_replay_cpu.py'
PINS = {'t24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'k20-22-replay-cpu/run.json': '1f15d813ab2eaa727188e4b7a28c6360fe31659811fd903afad96730d4d7d886'}
CODE = {
    DRIVER: ["ids = [r['id'] for r in json.loads(Path('experiments/results/y20-18-c7-union/run.json').read_text())['rows']]",
             "r = call('experiments.claude_x257_cdcl_first', S / 'w6' / 'src' / f'{i}.cnf', certs, i)",
             "certs = work / 'y2018'", 'r = AE6.call(mod, src, certs, tag)',
             "r['replay'], r['checker_cpu'], r['checker_out'] = replay(certs, tag)",
             "sha = hashlib.sha256(src.read_bytes()).hexdigest()"],
    'experiments/claude_ae6_v7k25a.py': [
        "for q in Path(d).glob(f'{name}.*'):",
        "pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True)",
        "return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), pre_cpu=pre)"],
    'experiments/claude_x1_one_clock.py': [
        'raw_bytes = Path(cnf_path).read_bytes()', 'h = hashlib.sha256(raw_bytes).hexdigest()',
        'cnf = [tuple(c) for c in VM.read_dimacs(raw_bytes)]',
        "p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))",
        "(out / f'{name}.cnf').write_bytes(raw_bytes)"],
    'experiments/claude_x125_policy_v7i.py': [
        'raw = Path(cnf_path).read_bytes()', 'h = hashlib.sha256(raw).hexdigest()', 'parsed = VM.read_dimacs(raw)',
        "p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))",
        "(out / f'{name}.cnf').write_bytes(raw)"],
}
HEX = re.compile(r'\b[0-9a-f]{64}\b')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def read(p):
    b = (R / p).read_bytes()
    if p in PINS:
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def main():
    for path, snippets in CODE.items():
        code = git('show', f'{FREEZE}:{path}')
        assert all(s in code for s in snippets), path
        assert git('show', f'{RESULT}:{path}') == code, path
    driver = git('show', f'{FREEZE}:{DRIVER}')
    y2018 = driver[driver.index("    if 'y2018' in stages:"):driver.index("if __name__ == '__main__':")]
    r1901 = driver[driver.index("    if 'r1901' in stages:"):driver.index("    if 'y2018' in stages:")]
    hash_before = dict(y2018_stage='sha256' in y2018 or 'hashlib' in y2018,
                       r1901_stage_for_contrast='hashlib.sha256(src.read_bytes())' in r1901)
    assert hash_before == dict(y2018_stage=False, r1901_stage_for_contrast=True)
    call_fn = driver[driver.index('def call('):driver.index('def summary(')]
    assert 'sha' not in call_fn

    table = [r for r in read('t24-02-positions-table/positions.json')['table'] if r['batch'] == 'K20-22']
    assert len(table) == 199
    rows = read('k20-22-replay-cpu/run.json')['y2018']['rows']
    w6 = {r['id']: r for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    ids = [r['id'] for r in json.loads((R / 'y20-18-c7-union/run.json').read_text())['rows']]
    assert [r['id'] for r in rows] == ids
    e21 = {r['id']: r for r in read('e21-01-timer-deposit/index.json')['k20_22_y2018']}
    with tarfile.open(R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz') as tf:
        members = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    bundle_commit = git('log', '--diff-filter=A', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M', '--',
                        str(R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz')).split('\n')[-2]

    per = []
    counts = Counter()
    for t in table:
        i = int(t['position'].split('[')[1][:-1])
        row = rows[i]
        wid = row['id']
        orig = w6[wid]['bytes_sha256']
        assert orig == t['source'] and wid == t['producer_tag']
        role = 'model.json' if t['verdict'] == 'SAT' else 'cert.json'
        parent = sorted(set(HEX.findall(json.dumps(row))))
        dep = e21[wid]
        cnf_b, wit_b = members[dep['files']['cnf']['sha256']], members[dep['files'][role]['sha256']]
        assert sha256(cnf_b).hexdigest() == dep['files']['cnf']['sha256'] == orig
        assert sha256(wit_b).hexdigest() == dep['files'][role]['sha256'] == t['roles'][role]
        wit = json.loads(wit_b)
        worker_digest = wit.get('cnf_sha256')
        rec = dict(position=t['position'], id=wid, verdict=t['verdict'], route=row['route'],
                   intended_path=f'SCRATCH/w6/src/{wid}.cnf', hash_before_launch=False,
                   parent_digests=parent, worker_digest=worker_digest, worker_digest_is_w6=worker_digest == orig,
                   witness_format=wit.get('format'),
                   later=dict(by='E21-01', commit=bundle_commit, cnf=dep['files']['cnf']['sha256'],
                              cnf_binding=dep['files']['cnf']['binding'], witness=dep['files'][role]['sha256'],
                              witness_binding=dep['files'][role]['binding'],
                              mtime_before_results_commit=dep['files'][role]['mtime_before_results_commit']))
        per.append(rec)
        counts['intended path by id'] += 1
        counts['hash compared before launch'] += rec['hash_before_launch']
        counts['parent row keeps a digest'] += bool(parent)
        counts['worker digest in witness'] += worker_digest is not None
        counts['worker digest equals W6'] += rec['worker_digest_is_w6']
        counts['cnf copy equals W6 (E21-01)'] += dep['files']['cnf']['sha256'] == orig
        counts['witness mtime before results commit'] += rec['later']['mtime_before_results_commit']
    assert counts['parent row keeps a digest'] == 0 and counts['worker digest equals W6'] == 199

    examples = {}
    for v, wid in (('SAT', '02156'), ('UNSAT', '02780')):
        rec = next(r for r in per if r['id'] == wid)
        assert rec['verdict'] == v
        row = rows[int(rec['position'].split('[')[1][:-1])]
        examples[v] = dict(rec, row={k: row[k] for k in sorted(row)}, w6=dict(bytes_sha256=w6[wid]['bytes_sha256'],
                                                                                 truth=w6[wid]['truth']))
    summary = dict(calls=len(per), verdicts=Counter(r['verdict'] for r in per), counts=dict(counts),
                   routes=Counter(r['route'] for r in per), witness_formats=Counter(r['witness_format'] for r in per),
                   bindings=Counter(f"{r['later']['cnf_binding']} | {r['later']['witness_binding']}" for r in per),
                   hash_before_launch=hash_before, code_commit=FREEZE, result_commit=RESULT)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summary, examples=examples, calls=per), indent=1,
                                               sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
