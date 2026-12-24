"""Q24-07: the 24 X251 misses without completed evidence (22 unavailable, 2 with files only after timeouts; D21-10's list).
Inputs (read only): D21-10's misses and P24-08's categories (pinned); the time logs that name these inputs: W6
(x251-php-table/w6/run.jsonl), the AG1 complement ledger, AJ11's quiet remainder, and the logs H22-03 read per call
(D17-01, D17-02, S19-02, R19-02, S19-07, T19-24's S19-07) together with the other four of P24-03's eight logs; K22-04's
December 14 trials; I22-05's refs and the G22-02 leftovers bundle; each producer's timing code at its result commit
(snippets asserted); the producers' scratch paths on this host by exact <id>__<arm>.* names (AJ11 WORK, W6 certs).
  records    every record of each input in those logs, matched by W6 id and full digest;
  fields     per numeric field, what it is (asserted from the producer code):
               final-event CPU      process_time printed by the worker with its final event (per process);
               placeholder 10.0     written by AE6.call / W6 when the call was killed (`cpu=10.0 if to`);
               child_cpu            RUSAGE_CHILDREN delta taken in a thread of a 3-thread pool: includes siblings' children
                                    (AG1), so not a reading of that call;
               wall                 wall-clock seconds of the offline z3 check (not CPU);
               waited / load        AJ11's wait for load < 4 and the 1-minute load (not CPU);
             and per record whether it marks an interruption (timeout / unknown at a cap / error) or a completion;
  answers    every historical answer per input, with its file: checked models written only to tempfile.mkdtemp() (AG1
             offline z3 and the isolated matching route; never retained), z3's unchecked UNSAT verdicts (no file), and the
             timeout leftovers deposited by G22-02 (in the index, no credit), compared with the AJ11 work files.
No file is generated, no producer, solver or checker is run.
Output: experiments/results/q24-07-x251-unverified/unverified.json
Run from the repository root: python3 -m experiments.claude_q24_07_x251_unverified [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task Q24-07.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
OUT = Path('experiments/results/q24-07-x251-unverified')
P8 = ('p24-08-unknowns/unknowns.json', '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b')
SCRATCH = Path('/private/tmp/claude-501/-Users-maier-Documents-code/d6e9f62c-1863-48a0-8d53-b7c9d8b37a0d/scratchpad')
CODE = [
    ('e2102674d', 'experiments/claude_x238_w6.py', "cpu=10.0 if to else None"),
    ('e2102674d', 'experiments/claude_x238_w6.py', "with ThreadPoolExecutor(3) as ex"),
    ('7efa77aa1', 'experiments/claude_ag1_complement_ledger.py', "r0 = resource.getrusage(resource.RUSAGE_CHILDREN)"),
    ('7efa77aa1', 'experiments/claude_ag1_complement_ledger.py', "with ThreadPoolExecutor(3) as ex:"),
    ('7efa77aa1', 'experiments/claude_ag1_complement_ledger.py', "wall = round(time.time() - t0, 1)"),
    ('7efa77aa1', 'experiments/claude_ag1_complement_ledger.py', "td = Path(tempfile.mkdtemp())"),
    ('7efa77aa1', 'experiments/claude_ag1_complement_ledger.py', "print(json.dumps(dict(result='UNSAT (z3, unchecked)', checked=False, wall=wall)))"),
    ('7efa77aa1', 'experiments/claude_ag1_complement_ledger.py', "out = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)"),
    ('21c4b873f', 'experiments/claude_aj11_quiet_remainder.py', "x.update(load=l0, load_ge_4=l0 >= 4, waited=round(time.time() - t0, 1))"),
    ('6b6bdf068', 'experiments/claude_ae6_v7k25a.py', "cpu=10.0 if to else None"),
]
LOGS = ['x251-php-table/w6/run.jsonl', 'ag1-complement-ledger/ledger.jsonl', 'aj11-quiet-remainder/run.json',
        'd17-01-ag1-repeats/runs.jsonl', 'd17-02-budget/runs.jsonl', 's19-02-quiet/runs.jsonl', 'r19-02-low-load/runs.jsonl',
        's19-07-wphp-sat/run.json', 't19-24-quiet/s19-07/run.json', 'k20-20-exit-records/runs.jsonl',
        'k20-21-r1908-fresh/run.json', 'k20-22-replay-cpu/run.json', 't19-15-23/run.json']
CLASS = {  # (log, field) -> what the field is
    'cpu@final': 'final-event CPU (worker process)', 'cpu@timeout': 'placeholder 10.0 (killed call)',
    'child_cpu': 'RUSAGE_CHILDREN delta in a 3-thread pool (includes siblings; not this call)',
    'wall': 'wall-clock seconds (z3 offline check)', 'waited': 'wall-clock wait for load < 4 (not CPU)',
    'load': '1-minute load average (not CPU)'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines()] if p.endswith('.jsonl') else json.loads(b)


def records(o, ids, shas, path='$'):
    """every dict that names one of the inputs by its own id / w6_id / sha256 field"""
    if isinstance(o, dict):
        k = o.get('id') or o.get('w6_id')
        s = o.get('sha256') or o.get('bytes_sha256') or o.get('source')
        if (isinstance(k, str) and k in ids) or (isinstance(s, str) and s in shas):
            yield path, o
            return
        for kk, v in o.items():
            yield from records(v, ids, shas, f'{path}.{kk}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from records(v, ids, shas, f'{path}[{i}]')


def leaves(o, p=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, f'{p}.{k}' if p else k)
    else:
        yield p, o


def classify(rec):
    """(numeric field classes, interruption markers, completions) of one record"""
    nums, marks, done = Counter(), Counter(), Counter()
    for p, v in leaves(rec):
        last = p.split('.')[-1]
        parent = p.rsplit('.', 1)[0] if '.' in p else ''
        res = None
        if parent:
            node = rec
            for q in parent.split('.'):
                node = node.get(q, {}) if isinstance(node, dict) else {}
            res = node.get('result') if isinstance(node, dict) else None
        else:
            res = rec.get('result')
        if last == 'result' and isinstance(v, str):
            if v in ('timeout',) or v.startswith(('unknown', 'error')):
                marks[v if not v.startswith('error') else 'error'] += 1
            elif v in ('certified', 'SAT') or v.startswith(('UNSAT', 'matching:model', 'matching complete')):
                done[v[:30]] += 1
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            continue
        if last == 'cpu':
            nums[CLASS['cpu@timeout'] if res == 'timeout' and v == 10.0 else CLASS['cpu@final']] += 1
        elif last in CLASS:
            nums[CLASS[last]] += 1
        elif last.endswith('_cpu') or last == 'checker_cpu':
            nums[f'{last} (numeric)'] += 1
    return nums, marks, done


def main(scratch=SCRATCH):
    scratch = Path(scratch)
    b = (R / P8[0]).read_bytes()
    assert sha256(b).hexdigest() == P8[1]
    p8 = json.loads(b)
    for c, m, s in CODE:
        assert s in git('show', f'{c}:{m}'), (c, m, s)
    miss = [m for m in p8['misses'] if m['category'] in ('unavailable (no checked file)', 'files only after timeouts')]
    assert len(miss) == 24 and Counter(m['category'] for m in miss) == {'unavailable (no checked file)': 22, 'files only after timeouts': 2}
    d10 = {r['hash']: r for r in load('d21-10-x251-misses/run.json')['rows']}
    assert all(m['source'] in d10 for m in miss)
    ids = {m['id'] for m in miss}
    shas = {m['source'] for m in miss}
    by = {m['id']: dict(id=m['id'], source=m['source'], truth=m['truth'], category=m['category'], records=[]) for m in miss}
    sha_to_id = {m['source']: m['id'] for m in miss}
    log_hits = {}
    for lg in LOGS:
        n = 0
        for path, rec in records(load(lg), ids, shas):
            i = rec.get('id') or rec.get('w6_id')
            i = i if i in ids else sha_to_id.get(rec.get('sha256') or rec.get('bytes_sha256') or rec.get('source'))
            nums, marks, done = classify(rec)
            by[i]['records'].append(dict(log=lg, at=path, numeric_fields=dict(nums), interruptions=dict(marks),
                                         completions=dict(done)))
            n += 1
        log_hits[lg] = n
    trials = [t for t in load('k22-04-dec14-index/index.json')['trials'] if t['original_sha256'] in shas]
    # answers and files
    i05 = {r['source']: r for r in load('i22-05-aggregate-index/index.json')['rows'] if r['source'] in shas}
    ag1 = {r['id']: r for r in load('ag1-complement-ledger/ledger.jsonl') if r['id'] in ids}
    aj11 = scratch / 'aj11'
    for i, e in by.items():
        a = ag1[i]
        answers = []
        if a['offline']['result'] == 'SAT':
            answers.append(dict(kind='checked model (z3 offline, verify_model at the time)', file='tempfile.mkdtemp()/z.model.json, not retained',
                                checked=a['offline']['checked']))
        elif a['offline']['result'].startswith('UNSAT'):
            answers.append(dict(kind="z3 verdict 'UNSAT (z3, unchecked)'", file='none written', checked=False))
        for route, v in a['isolated'].items():
            if v['result'] == 'SAT':
                answers.append(dict(kind=f'checked model (isolated route {route})', file='tempfile.mkdtemp()/m.model.json, not retained',
                                    checked=v.get('checked')))
            elif v['result'].startswith('matching:model'):
                answers.append(dict(kind=f'model via matching (isolated route {route})', file='temporary, not retained', checked=v.get('checked')))
            elif v['result'].startswith('matching complete'):
                answers.append(dict(kind=f'{v["result"][:40]} (route {route}; not a verdict)', file='none', checked=v.get('checked')))
        refs = i05.get(e['source'], {}).get('refs', [])
        for x in refs:
            answers.append(dict(kind=f"{x['status']} ({x['run']} {x['call']})", file='; '.join(sorted({l for ls in x['deposits'].values() for l in ls})),
                                roles={k: v[:16] for k, v in x['roles'].items()}, checked=x['result'][:60], timeout=x['timeout']))
        work = []
        for f in sorted(aj11.glob(f'{i}__*')) if aj11.is_dir() else []:
            body = f.read_bytes()
            d = sha256(body).hexdigest()
            work.append(dict(file=f'SCRATCH/aj11/{f.name}', size=len(body), sha256=d,
                             in_index=any(d in x['roles'].values() for x in refs)))
        w6certs = sorted(str(p.relative_to(scratch)) for p in (scratch / 'w6').glob(f'certs*/{i}*')) if (scratch / 'w6').is_dir() else []
        e.update(answers=answers, aj11_work_files=work, w6_cert_files=w6certs,
                 dec14_trials=[dict(arm=t.get('arm'), completed=t['completed']) for t in trials if t['original_sha256'] == e['source']],
                 offline=dict(result=a['offline']['result'], wall=a['offline']['wall'], child_cpu=a['offline']['child_cpu']))
    rows = [by[i] for i in sorted(by)]
    field_totals = Counter()
    for e in rows:
        for r in e['records']:
            for k, v in r['numeric_fields'].items():
                field_totals[f"{r['log']} · {k}"] += v
    summary = dict(
        inputs=len(rows), by_category=dict(Counter(e['category'] for e in rows)),
        by_truth=dict(Counter(e['truth'] for e in rows)),
        records_per_log=log_hits,
        records_per_input=dict(Counter(len(e['records']) for e in rows)),
        records_without_any_completion=sum(1 for e in rows for r in e['records'] if not r['completions']),
        completions_inside_records=dict(sum((Counter({f"{r['log']} · {k}": v for k, v in r['completions'].items()}) for e in rows for r in e['records']), Counter())),
        fields=dict(sorted(field_totals.items())),
        interruptions=dict(sum((Counter(r['interruptions']) for e in rows for r in e['records']), Counter())),
        dec14_trials=len(trials),
        answers=dict(Counter(a['kind'].split(' (')[0] for e in rows for a in e['answers'])),
        inputs_with_a_historical_checked_model_not_retained=sorted(e['id'] for e in rows if any(a['kind'].startswith('checked model') for a in e['answers'])),
        inputs_with_unchecked_z3_unsat=sorted(e['id'] for e in rows if any(a['kind'].startswith("z3 verdict") for a in e['answers'])),
        inputs_with_indexed_timeout_leftovers=sorted(e['id'] for e in rows if any(a.get('timeout') for a in e['answers'])),
        aj11_work_files=sum(len(e['aj11_work_files']) for e in rows),
        aj11_work_files_in_index=sum(w['in_index'] for e in rows for w in e['aj11_work_files']),
        w6_cert_files=sum(len(e['w6_cert_files']) for e in rows),
        code=[f'{m} @ {c}: {s}' for c, m, s in CODE])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'unverified.json').write_text(json.dumps(dict(summary=summary, inputs=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*sys.argv[1:])
