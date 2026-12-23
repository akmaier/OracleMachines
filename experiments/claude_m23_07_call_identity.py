"""M23-07: call identity for the twelve X251 fitting inputs (02401, 02583 and ten more) across the historical logs and
their later copies.
Universe: L22-01's 41 fitting calls (each matched to one raw receipt row) and every other row L22-01 found under the same
(id, pair, arm) key (253 distinct rows in 15 files), each re-read here from its file at the stored locator; the
readings (worker CPU, checker CPU, result) are L22-01's per-file extraction, checked against the re-read row.
Every file is placed by what its producer did (module docstrings):
  execution log   the producer ran the worker and wrote one row per call: D17-01, D17-02, S19-02 (T19-24 stage d1702),
                  R19-02, S19-07, T19-23 (t19-15-23), T19-24's S19-07 rerun, K20-20 (D17-02 driver with exit records),
                  L20-05 (v7k56);
  ledger          the producer read earlier logs or the files a run left and re-recorded them: D20-01, D20-02, D20-03,
                  D20-07, D20-10, D21-08, D21-12.
Each row is then one of:
  original receipt         one of the 41 raw rows;
  repeated execution       another execution-log row (its own worker process; for T19-24's S19-07 rerun the D20-10
                           rerun_kind is checked: a rerun that reused an earlier worker is not an execution);
  later copy               a ledger row whose readings equal exactly one execution row of the same key (worker-only
                           copies, where the ledger keeps the worker reading only, are marked as such);
  unresolved provenance    a ledger row matching no execution row of its key, or several with equal readings.
De-duplication: per input and in total, records against distinct executions, fitting records (worker + checker <= 10,
certified) against fitting executions; every execution keeps its own 10 s per arm per input. Disagreements: ledger rows
whose readings differ from every execution of their key, and execution rows of one key with different outcomes.
Output: experiments/results/m23-07-call-identity/identity.json.
Run from the repository root: python3 -m experiments.claude_m23_07_call_identity
Written by Opus (Claude Opus 5.5) for todo.md task M23-07.
"""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import re

R = Path('experiments/results')
OUT = R / 'm23-07-call-identity'
LIMIT = Decimal('10')
EXECUTION = {'d17-01-ag1-repeats', 'd17-02-budget', 's19-02-quiet', 'r19-02-low-load', 's19-07-wphp-sat', 't19-15-23', 't19-24-quiet',
             'k20-20-exit-records', 'l20-05-v7k56'}
LEDGER = {'d20-01-inventory', 'd20-02-r1902-receipts', 'd20-03-witness-identity', 'd20-07-upper-audit', 'd20-10-t1924-links',
          'd21-08-timeouts', 'd21-12-stage-receipts'}


def producer(path):
    return path.split('experiments/results/')[1].split('/')[0]


_cache = {}


def resolve(path, at):
    """re-read the row at L22-01's locator: 'line N $...' (jsonl) or '$...' (json)"""
    if path not in _cache:
        txt = Path(path).read_text()
        _cache[path] = [json.loads(l) for l in txt.splitlines()] if path.endswith('.jsonl') else json.loads(txt)
    m = re.fullmatch(r'line (\d+) (\$.*)', at)
    node, expr = (_cache[path][int(m.group(1)) - 1], m.group(2)) if m else (_cache[path], at)
    for k, i in re.findall(r'\.([A-Za-z_0-9-]+)|\[(\d+)\]', expr[1:]):
        node = node[k] if k else node[int(i)]
    return node


RUN_PRODUCER = {'D17-01': 'd17-01-ag1-repeats', 'D17-02': 'd17-02-budget', 'S19-02': 's19-02-quiet', 'R19-02': 'r19-02-low-load',
                'S19-07': 's19-07-wphp-sat', 'T19-24': 't19-24-quiet'}


def ledger_claims(r, x):
    """what a ledger row says it copies: run, id, arm, pair, worker CPU, load, checker, result (each ledger's own fields)"""
    p = r['producer']
    if p == 'd20-01-inventory':
        return [dict(run=x['run'], id=x['id'], arm=x['arm'], worker=x.get('worker_cpu'), load=x.get('load'), result=x.get('recorded_result'))]
    if p == 'd20-02-r1902-receipts':
        return [dict(run='R19-02', id=x['id'], arm=x['arm'], pair=x.get('pair'), worker=x.get('worker_cpu'), load=x.get('load'),
                     checker=x.get('checker_cpu'), result=x.get('recorded'))]
    if p == 'd20-03-witness-identity':
        return [dict(run='D17-01', id=x['id'], arm=x['arm'], pair=x.get('pair'), worker=x.get('cpu'))]
    if p == 'd20-07-upper-audit':
        return [dict(run='AG1 (ag1_worker_cpu; checker imputed)', id=x['id'], arm=x['arm'], worker=x.get('ag1_worker_cpu'))]
    if p == 'd21-12-stage-receipts':
        return [dict(run='S19-02', id=x['id'], arm=x['arm'], worker=x.get('worker'), result=x.get('result'))]
    if p == 'd21-08-timeouts':
        rc = x.get('receipt') or {}
        return [dict(run=x['run'], id=x['id'], arm=x['arm'], worker=rc.get('worker_cpu'), load=rc.get('load'), result=rc.get('result'))]
    if p == 'd20-10-t1924-links':
        return [dict(run=run, id=x['id'], arm=x['arm'], worker=x[side].get('cpu'), load=x[side].get('load'), result=x[side].get('result'))
                for side, run in (('original', 'S19-07'), ('rerun', 'T19-24'))]
    return [dict(run='unknown ledger', id=None, arm=None, worker=None)]


def num(x):
    return Decimal(str(x)) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def fits(worker, checker, result):
    w, c = num(worker), num(checker)
    return result in ('certified', None) and w is not None and c is not None and w + c <= LIMIT and result == 'certified'


def main():
    d = json.loads((R / 'l22-01-receipt-reread/reread.json').read_bytes())
    d10 = json.loads((R / 'd20-10-t1924-links/run.json').read_bytes())['s19_07']
    rerun_kind = {(x['id'], x['arm']): x['rerun_kind'] for x in d10}
    rows, keys_of = {}, defaultdict(set)
    for c in d['calls']:
        key = (c['w6_id'], c['key'][1], c['key'][2])
        rid = (c['raw_file'], f"line {c['raw_lines'][0]} $")
        rows[rid] = dict(file=c['raw_file'], at=rid[1], worker=c['worker'], checker=c['checker'], result=c['result'], original=True,
                         call=c['call'], run=c['run'], w6_id=c['w6_id'])
        keys_of[rid].add(key)
        for o in c['other_rows']:
            oid = (o['file'], o['at'])
            rows.setdefault(oid, dict(file=o['file'], at=o['at'], worker=o['worker'], checker=o['checker'], result=o['result'], original=False,
                                      w6_id=c['w6_id'], derived=o['derived']))
            keys_of[oid].add(key)
    # re-read every row at its locator
    reread_ok = 0
    for rid, r in rows.items():
        raw = resolve(r['file'], r['at'])
        r['raw_keys'] = sorted(raw)[:20] if isinstance(raw, dict) else None
        flat = json.dumps(raw)
        r['reread_mentions_id'] = r['w6_id'] in flat
        reread_ok += r['reread_mentions_id']
        p = producer(r['file'])
        r['producer'] = p
        r['file_class'] = 'execution log' if p in EXECUTION else 'ledger' if p in LEDGER else 'unplaced'
        if p == 't19-24-quiet' and isinstance(raw, dict):
            r['d20_10_rerun_kind'] = rerun_kind.get((raw.get('id'), raw.get('arm')))
        r['keys'] = sorted(keys_of[rid], key=str)
        r['fit'] = fits(r['worker'], r['checker'], r['result'])
    execs = {rid: r for rid, r in rows.items() if r['original'] or (r['file_class'] == 'execution log' and 'reused' not in (r.get('d20_10_rerun_kind') or ''))}
    for rid, r in execs.items():
        x = resolve(r['file'], r['at'])
        r['exec_fields'] = dict(id=x.get('id'), arm=x.get('arm'), pair=x.get('pair', x.get('run') if isinstance(x.get('run'), int) else None),
                                worker=x.get('worker_cpu', x.get('cpu')), load=x.get('load'), result=x.get('result'))
    for rid, r in rows.items():
        if r['original']:
            r['identity'] = 'original receipt'
        elif r['file_class'] == 'execution log':
            r['identity'] = ('repeated execution' if rid in execs else 'rerun that reused an earlier worker')
        else:
            claims = ledger_claims(r, resolve(r['file'], r['at']))
            r['claims'] = []
            for cl in claims:
                if cl['run'] not in RUN_PRODUCER:
                    cl['match'] = f"outside these logs ({cl['run']})"
                else:
                    cand = [(eid, e) for eid, e in execs.items() if e['producer'] == RUN_PRODUCER[cl['run']]
                            and e['exec_fields']['id'] == cl['id'] and e['exec_fields']['arm'] == cl['arm']
                            and (cl.get('pair') is None or e['exec_fields']['pair'] == cl['pair'])]
                    same = [(eid, e) for eid, e in cand if e['exec_fields']['worker'] == cl['worker']
                            and (cl.get('load') is None or e['exec_fields']['load'] == cl['load'])]
                    cl['candidates'] = len(cand)
                    if len(same) == 1:
                        cl['match'] = 'copy'
                        cl['copy_of'] = f"{same[0][1]['file']} {same[0][1]['at']}"
                        e = same[0][1]
                        cl['readings_differ'] = sorted(k for k in ('checker', 'result') if cl.get(k) is not None and cl[k] != (e['checker'] if k == 'checker' else e['exec_fields']['result']))
                    elif same:
                        cl['match'] = 'ambiguous'
                    else:
                        cl['match'] = 'no execution of the named run has these readings'
                r['claims'].append(cl)
            ms = {c['match'] for c in r['claims']}
            r['identity'] = ('later copy' if ms == {'copy'} and not any(c.get('readings_differ') for c in r['claims']) else
                             'later copy, readings differ' if ms == {'copy'} else
                             'copy of an execution outside these logs' if all(m.startswith('outside') for m in ms) else
                             'unresolved provenance (' + '; '.join(sorted(ms)) + ')')
            r['copy_of'] = [c.get('copy_of') for c in r['claims'] if c.get('copy_of')]
    by_input = {}
    for w in sorted({r['w6_id'] for r in rows.values()}):
        rs = [r for r in rows.values() if r['w6_id'] == w]
        ex = [r for r in rs if r['identity'] in ('original receipt', 'repeated execution')]
        by_input[w] = dict(records=len(rs), by_identity=dict(Counter(r['identity'] for r in rs)),
                           executions=len(ex), executions_by_producer=dict(Counter(r['producer'] for r in ex)),
                           fitting_records=sum(r['fit'] for r in rs), fitting_executions=sum(r['fit'] for r in ex),
                           fitting_originals=sum(r['fit'] for r in rs if r['original']),
                           execution_outcomes=dict(Counter(str(r['result']) for r in ex)),
                           copies_of_fitting_originals=sum(1 for r in rs if any(o['fit'] and f"{o['file']} {o['at']}" in (r.get('copy_of') or []) for o in rs if o['original'])))
    unresolved = [dict(file=r['file'], at=r['at'], w6_id=r['w6_id'], claims=r.get('claims'), identity=r['identity'])
                  for r in rows.values() if r['identity'].startswith('unresolved')]
    disagree_keys = []
    by_key = defaultdict(list)
    for r in execs.values():
        for k in r['keys']:
            by_key[tuple(k)].append(r)
    for k, rs in sorted(by_key.items(), key=lambda kv: str(kv[0])):
        outs = Counter(str(r['result']) for r in rs)
        if len(outs) > 1:
            disagree_keys.append(dict(key=list(k), outcomes=dict(outs), producers=dict(Counter(r['producer'] for r in rs))))
    summ = dict(
        records=len(rows), reread_rows_name_their_id=reread_ok,
        by_file_class=dict(Counter(r['file_class'] for r in rows.values())),
        by_identity=dict(Counter(r['identity'] for r in rows.values())),
        executions=len(execs), originals=sum(r['original'] for r in rows.values()),
        fitting=dict(records=sum(r['fit'] for r in rows.values()), executions=sum(r['fit'] for r in execs.values()),
                     originals=sum(r['fit'] for r in rows.values() if r['original']),
                     repeated_executions=sum(r['fit'] for r in rows.values() if r['identity'] == 'repeated execution'),
                     later_copies=sum(r['fit'] for r in rows.values() if r['identity'].startswith('later copy')),
                     later_copies_of_fitting_executions=sum(1 for r in rows.values() if any(e['fit'] and f"{e['file']} {e['at']}" in (r.get('copy_of') or []) for e in execs.values())),
                     unresolved=sum(r['fit'] for r in rows.values() if r['identity'].startswith('unresolved'))),
        t19_24_rerun_kinds=dict(Counter(r.get('d20_10_rerun_kind') for r in rows.values() if r['producer'] == 't19-24-quiet')),
        by_input=by_input, unresolved=unresolved, keys_with_different_execution_outcomes=len(disagree_keys),
        named={w: by_input.get(w) for w in ('02401', '02583')})
    assert summ['originals'] == 41 and summ['by_file_class'].get('unplaced', 0) == 0 and reread_ok == len(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'identity.json').write_text(json.dumps(dict(summary=summ, disagreements=disagree_keys,
                                                       rows=sorted(rows.values(), key=lambda r: (r['w6_id'], r['file'], r['at']))), indent=1, default=str) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k not in ('by_input', 'unresolved')}, indent=1))
    for w, v in by_input.items():
        print(w, v)


if __name__ == '__main__':
    main()
