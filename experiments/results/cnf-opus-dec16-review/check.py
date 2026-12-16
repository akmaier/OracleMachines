"""Run from repo root: PYTHONPATH=. python3 experiments/results/cnf-opus-dec16-review/check.py SCRATCH"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import random
import sys

from experiments import claude_ab1_guarded_recognizer as table
from experiments import claude_ab2_adder_recognizer_audit as adder
from experiments import claude_x125_policy_v7i as runner
from experiments import claude_x154_blind_adder as signed
from experiments import claude_x207_replay_v8 as checker
from experiments import claude_x253_heldout13 as panel

def audit_panel():
    data = panel.PROTOCOL.parent / 'j3'
    rows = [json.loads(line) for line in (data / 'run.jsonl').read_text().splitlines()]
    hashes = {r['sha256'] for r in rows}
    assert len(rows) == len(hashes) == len({r['id'] for r in rows}) == 208
    protocol = json.loads(panel.PROTOCOL.read_text())
    for path, digest in protocol['files'].items():
        assert sha256(Path(path).read_bytes()).hexdigest() == digest, path
    cells = Counter()
    families = Counter()
    truths = Counter()
    for row in rows:
        decisions = []
        for arm in panel.ARMS:
            trial = row[arm]
            decided = trial['result'] == 'certified'
            decisions.append(decided)
            if decided:
                assert trial['replay'] in ('cert:ok', 'model:ok')
                if row['truth'] is not None:
                    assert row['truth'] == (trial['replay'] == 'model:ok')
        cell = {(True, True): 'both', (True, False): 'candidate_only',
                (False, True): 'comparator_only', (False, False): 'neither'}[tuple(decisions)]
        cells[cell] += 1
        if cell == 'neither':
            truths[str(row['truth'])] += 1
        if cell == 'candidate_only':
            families[row['family']] += 1
    assert dict(cells) == {'both': 122, 'candidate_only': 58, 'neither': 28}
    return rows, dict(archived_cells=dict(cells), archived_gains=families, residual_labels=truths,
                      distinct_bytes=len(hashes), frozen_files=len(protocol['files']))

def check_guards():
    cases = {}
    for width in (12, 64, 4096):
        cnf = [(-i,) for i in range(1, width + 1)] + [(2 * width + 1,)]
        runs = table.run_both(cnf, old=width == 12)
        assert runs['new']['result'] == 'reject' and runs['new']['rebuilt_clauses'] == 0
        cases[str(width)] = runs
    assert cases['12']['old']['rebuilt_clauses'] == 98365
    cases['sparse_adder'] = adder.run(adder.recognize_guarded, [(-1,), (10**12,)])
    assert cases['sparse_adder']['rebuilt_clauses'] == 0 and cases['sparse_adder']['result'] == 'reject'
    rng = random.Random('independent-dec16')
    members = 0
    for module, build in [(table, table._BUILD), (adder, adder._ADDER)]:
        for s in (2, 3, 4, 5):
            for t in (1, 3, 7):
                for size in (0, 1, 2**s):
                    ends = sorted(rng.sample(range(2**s), size))
                    formula = [list(clause) for clause in build(s, t, ends)[0]]
                    rng.shuffle(formula)
                    for clause in formula:
                        rng.shuffle(clause)
                    assert module.recognize_guarded(formula) == (s, t, ends)
                    assert module.recognize_guarded(formula + [formula[0]]) is None
                    members += 1
        assert module.recognize_guarded([]) is None
        assert module.recognize_guarded([()]) is None
    return dict(rejections=cases, reordered_members=members, duplicate_controls=members)

def replay_ripple(rows, work):
    # All four width-10 ripple inputs, both truth values and both presentations.
    s, t = 10, 120
    reachable = list(range(t, 2*t+1))
    outside = sorted(set(range(2**s)) - set(reachable))
    rng = random.Random(f'x253:adder:{s}')
    output = []
    for i, presentation in enumerate(('plain', 'renamed')):
        forbidden = sorted(reachable + rng.sample(outside, 3))
        missing = reachable[rng.randrange(len(reachable))]
        for label, ends in [('unsat',forbidden), ('sat',[x for x in forbidden if x != missing])]:
            sid = f'adder_chain__ripple_10_{label}_{presentation}'
            archive = next(r for r in rows if r['id'] == sid)
            formula = adder._ADDER(s, t, ends)[0]
            if i:
                formula = signed.rename(formula, f'x253:adder:ripple:{s}:{label}:{i}')
            raw = panel.dimacs(formula)
            digest = sha256(raw).hexdigest()
            assert digest == archive['sha256']
            path = work / f'{digest}.cnf'
            path.write_bytes(raw)
            result = dict(id=sid, sha256=digest, arms={})
            arms = list(panel.ARMS)
            if len(output) % 2:
                arms.reverse()
            for arm in arms:
                name = digest + arm
                trial = runner.call_full(panel.ARMS[arm], path, 'None', work, name)
                result['arms'][arm] = dict(result=trial['result'], cpu=trial['cpu'], route=trial['route'])
                assert trial['result'] not in ('rejected','error','wrong'), trial
                if trial['result'] == 'certified':
                    replay = checker.replay(work, name, verifier='verifier/verify_certificate_v11.py')
                    assert replay == ('cert:ok' if label == 'unsat' else 'model:ok')
                    artifact = work / (name + ('.cert.json' if label == 'unsat' else '.model.json'))
                    evidence = json.loads(artifact.read_bytes())
                    assert (work / (name + '.cnf')).read_bytes() == raw
                    assert evidence['cnf_sha256'] == digest
                    if label == 'sat':
                        true = set(evidence['true'])
                        assert all(any((abs(lit) in true) == (lit > 0) for lit in clause) for clause in formula)
                    result['arms'][arm].update(replay=replay, artifact_sha256=sha256(artifact.read_bytes()).hexdigest())
            output.append(result)
    return output

if __name__ == '__main__':
    scratch = Path(sys.argv[1])
    scratch.mkdir(exist_ok=True, parents=True)
    rows, audit = audit_panel()
    audit['guards'] = check_guards()
    audit['cold_runs'] = replay_ripple(rows, scratch)
    print(json.dumps(audit, indent=2, sort_keys=True))
