"""Replay selected, already-frozen experiments. Run from the repository root."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments import claude_ac17_lineages as ac17
from experiments import claude_ae6_v7k25a as ae6
from experiments import claude_ag1_complement_ledger as ag1
from experiments import claude_v72_heldout_encodings as v72
from experiments import claude_w6_cold_union as w6
from experiments import claude_x207_replay_v8 as verifier

RESULTS = ROOT / 'experiments/results'
FROZEN = 'experiments.claude_x257_cdcl_first'
ARMS = {'v7k23': FROZEN, 'v7j': 'experiments.claude_x125_policy_v7i',
        'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': ag1.PORTFOLIO['v7k25']}


def read_rows(name):
    return [json.loads(line) for line in (RESULTS / name).read_text().splitlines()]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run_case(work, row, source, arms):
    data = source.read_bytes()
    assert digest(data) == row['sha256']
    label = row['sha256'][:16]
    neutral = work / (label + '.cnf')
    neutral.write_bytes(data)
    for arm in arms:
        tag = f'{label}_{arm}'
        outcome = ae6.call(ARMS[arm], neutral, work, tag)
        outcome.pop('pre_cpu', None)
        if outcome['result'] == 'certified':
            assert outcome['answer'] is row['truth']
            assert (work / (tag + '.cnf')).read_bytes() == data
            result = verifier.replay(work, tag, 'verifier/verify_certificate_v11.py')
            assert result in ('cert:ok', 'model:ok'), result
            outcome['replay'] = result
            if outcome['answer']:
                model = json.loads((work / (tag + '.model.json')).read_bytes())
                assert model['cnf_sha256'] == row['sha256']
                true = set(model['true'])
                clauses = [list(map(int, line.split()))[:-1] for line in data.splitlines()
                           if line.strip() and not line.startswith((b'p', b'c'))]
                assert all(any((abs(lit) in true) == (lit > 0) for lit in clause) for clause in clauses)
                assert any(all(lit > 0 for lit in clause) for clause in clauses)
                outcome['clauses_checked'] = len(clauses)
                outcome['all_false_control'] = 'rejected'
        print(json.dumps(dict(source=row.get('id', label), sha256=row['sha256'], truth=row['truth'],
                              arm=arm, load1=os.getloadavg()[0], **outcome)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', choices=['ag1', 'ag1-losses', 'ac17'])
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    work = args.work
    work.mkdir(exist_ok=True, parents=True)
    if args.panel == 'ag1':
        rows = {r['id']: r for r in read_rows('ag1-complement-ledger/ledger.jsonl')}
        for idx, (sid, enc) in enumerate([('02807','bubble'), ('02903','adder')]):
            row = rows[sid]
            src = work / (sid + '.cnf')
            src.write_bytes(w6.dimacs(v72.wphp(4, 64, True, enc)).encode())
            order = ['v7k23', 'v7k25']
            run_case(work, row, src, order if idx == 0 else reversed(order))
    elif args.panel == 'ag1-losses':
        from experiments import claude_v54_shaped_hall as v54
        rows = {r['id']: r for r in read_rows('ag1-complement-ledger/ledger.jsonl')}
        hall = next(raw for f, n, rate, seed, raw, _ in v54.instances()
                    if f'{f}_{n}_{rate}_{seed}' == rows['02401']['name'])
        for sid, clauses, order in [('02401', hall, ['v7k25', 'v7k23']),
                                    ('02870', v72.wphp(4,64,False,'order'), ['v7k23', 'v7k25'])]:
            src = work / (sid + '.cnf')
            src.write_bytes(w6.dimacs(clauses).encode())
            run_case(work, rows[sid], src, order)
    else:
        ac17.OUT = work
        from contextlib import redirect_stdout
        with redirect_stdout(sys.stderr):
            ac17.generate(work)
        original = RESULTS / 'ac17-lineages/manifest.json'
        assert (work / 'manifest.json').read_bytes() == original.read_bytes()
        cases = [r for r in json.loads(original.read_bytes()) if r['family']=='pebbling'
                 and (r['size'] in (48,64) or (r['size']==32 and not r['truth']))]
        assert len(cases) == 5
        for i, row in enumerate(cases):
            arms = ['v7k23', 'v7j', 'v7k23t']
            run_case(work, row, work / 'src' / (row['name'] + '.cnf'), arms[i%3:] + arms[:i%3])


if __name__ == '__main__':
    main()
