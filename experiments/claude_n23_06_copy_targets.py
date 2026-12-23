"""N23-06: the 112 later copies of M23-07 (with the ten D20-10 paired rows) resolved to their original file and
position by a resolver that searches each named run's whole log, not M23-07's preselected universe.
Inputs (read only): M23-07's identity.json (the 276 rows and their locators), the ledger files at those locators, and
the six execution logs the ledgers name (D17-01, D17-02, S19-02, R19-02, S19-07, T19-24's S19-07 rerun), read in full.
Each copy row is re-read at its locator; what it claims to copy comes from each ledger's own fields (M23-07's
ledger_claims, imported unchanged). Each claim is then matched against every row of the named run's log:
  same id and arm, the same pair when the claim names one, the same worker CPU, and the same load when the claim names
  one; checker CPU and result, when the claim has them, must agree (otherwise 'readings differ').
  Outcome: 'resolved' (exactly one row; its file and position are recorded), 'ambiguous' (several), 'missing target'
  (none). AG1 imputations name no log here and stay 'outside these logs' (the 22 rows), counted apart.
A D20-10 paired row resolves only if both its references (S19-07 original, T19-24 rerun) resolve; its rerun_kind is
reported (a rerun that reused an earlier worker is not a separate execution).
Counts (M23-07's definitions, recomputed from identity.json): executions (original receipts + repeated executions),
qualifying calls (certified, worker + checker <= 10), originals (inputs with a qualifying execution).
Controls on disposable in-memory copies of the logs:
  ambiguous copy   the execution row behind the one qualifying copy (R19-02 02401 v7k23 pair 0) duplicated in its log;
                   also one D20-10 target (S19-07) duplicated;
  missing target   that R19-02 row removed from its log; also one D20-10 target (T19-24) removed.
For each control: the copies that change, and the executions / qualifying calls / originals with the changed rows
counted both ways where identity cannot be decided (lower and upper bound).
Output: experiments/results/n23-06-copy-targets/targets.json.
Run from the repository root: python3 -m experiments.claude_n23_06_copy_targets
Written by Opus (Claude Opus 5.5) for todo.md task N23-06.
"""
from collections import Counter
import copy
from decimal import Decimal
import json
from pathlib import Path

from experiments.claude_m23_07_call_identity import ledger_claims, resolve

R = Path('experiments/results')
OUT = R / 'n23-06-copy-targets'
LOGS = {'D17-01': 'experiments/results/d17-01-ag1-repeats/runs.jsonl', 'D17-02': 'experiments/results/d17-02-budget/runs.jsonl',
        'S19-02': 'experiments/results/s19-02-quiet/runs.jsonl', 'R19-02': 'experiments/results/r19-02-low-load/runs.jsonl',
        'S19-07': 'experiments/results/s19-07-wphp-sat/run.json', 'T19-24': 'experiments/results/t19-24-quiet/s19-07/run.json'}


def read_log(path):
    txt = Path(path).read_text()
    if path.endswith('.jsonl'):
        return [(f'line {i} $', json.loads(l)) for i, l in enumerate(txt.splitlines(), 1)]
    return [(f'$[{i}]', x) for i, x in enumerate(json.loads(txt))]


def fields(x):
    return dict(id=x.get('id'), arm=x.get('arm'), pair=x.get('pair'), worker=x.get('worker_cpu', x.get('cpu')), load=x.get('load'),
                checker=x.get('checker_cpu'), result=x.get('result'))


def match(cl, logs):
    if cl['run'] not in logs:
        return dict(outcome=f"outside these logs ({cl['run']})")
    rows = logs[cl['run']]
    cand = [(at, f) for at, x in rows for f in [fields(x)] if f['id'] == cl['id'] and f['arm'] == cl['arm']
            and (cl.get('pair') is None or f['pair'] == cl['pair']) and f['worker'] == cl['worker']
            and (cl.get('load') is None or f['load'] == cl['load'])]
    if not cand:
        return dict(outcome='missing target')
    if len(cand) > 1:
        return dict(outcome='ambiguous', positions=[f"{LOGS[cl['run']]} {at}" for at, _ in cand])
    at, f = cand[0]
    differ = sorted(k for k in ('checker', 'result') if cl.get(k) is not None and cl[k] != f[k])
    return dict(outcome='resolved' if not differ else 'resolved, readings differ', target=f"{LOGS[cl['run']]} {at}", readings_differ=differ)


def resolve_all(rows, logs):
    out = []
    for r in rows:
        if r['identity'] not in ('later copy', 'copy of an execution outside these logs'):
            continue
        x = resolve(r['file'], r['at'])
        claims = ledger_claims(r, x)
        ms = [dict(claim={k: cl.get(k) for k in ('run', 'id', 'arm', 'pair', 'worker')}, **match(cl, logs)) for cl in claims]
        oc = {m['outcome'] for m in ms}
        status = ('outside these logs' if all(o.startswith('outside') for o in oc) else 'resolved' if oc == {'resolved'} else
                  'missing target' if 'missing target' in oc else 'ambiguous' if 'ambiguous' in oc else 'readings differ')
        out.append(dict(file=r['file'], at=r['at'], producer=r['producer'], w6_id=r['w6_id'], fit=r['fit'], m23_07_identity=r['identity'],
                        m23_07_copy_of=r.get('copy_of') or [], references=ms, status=status,
                        rerun_kind=x.get('rerun_kind') if r['producer'] == 'd20-10-t1924-links' else None,
                        agrees_with_m23_07=[m.get('target') for m in ms if m.get('target')] == (r.get('copy_of') or [])))
    return out


def counts(rows, removed=(), duplicated=()):
    ex = [r for r in rows if r['identity'] in ('original receipt', 'repeated execution')]
    pos = lambda r: f"{r['file']} {r['at']}"
    kept = [r for r in ex if pos(r) not in removed]
    dup = [r for r in kept if pos(r) in duplicated]
    q = [r for r in kept if r['fit']]
    lower = dict(executions=len(kept), qualifying=len(q), originals=len({r['w6_id'] for r in q}))
    upper = dict(executions=len(kept) + len(dup), qualifying=len(q) + sum(r['fit'] for r in dup), originals=lower['originals'])
    return dict(lower=lower, upper=upper) if dup else lower


def main():
    ident = json.loads((R / 'm23-07-call-identity/identity.json').read_bytes())['rows']
    logs = {run: read_log(p) for run, p in LOGS.items()}
    base = resolve_all(ident, logs)
    base_counts = counts(ident)
    copies = [b for b in base if b['m23_07_identity'] == 'later copy']
    refs = [m for b in copies for m in b['references']]
    d2010 = [b for b in copies if b['producer'] == 'd20-10-t1924-links']
    fitcopy = next(b for b in copies if b['fit'])
    T = fitcopy['references'][0]['target']
    d_t = d2010[0]['references'][0]['target'], d2010[0]['references'][1]['target']

    def control(name, f, removed=(), duplicated=()):
        lg = copy.deepcopy(logs)
        f(lg)
        rs = resolve_all(ident, lg)
        bm = {(b['file'], b['at']): b for b in base}
        changed = [dict(file=r['file'], at=r['at'], producer=r['producer'], w6_id=r['w6_id'], fit=r['fit'], status=r['status'],
                        was=bm[(r['file'], r['at'])]['status']) for r in rs if r['status'] != bm[(r['file'], r['at'])]['status']]
        return dict(control=name, changed_copies=changed, counts=counts(ident, removed, duplicated),
                    resolved_copies=sum(r['status'] == 'resolved' for r in rs if r['m23_07_identity'] == 'later copy'))

    def at_of(target):
        file, at = target.split(' ', 1)
        run = next(k for k, v in LOGS.items() if v == file)
        return run, at

    def dup(target):
        def f(lg):
            run, at = at_of(target)
            lg[run].append((at + ' (duplicate)', copy.deepcopy(next(x for a, x in lg[run] if a == at))))
        return f

    def drop(target):
        def f(lg):
            run, at = at_of(target)
            lg[run] = [(a, x) for a, x in lg[run] if a != at]
        return f
    ctl = [control('ambiguous copy: the qualifying copy\'s R19-02 target duplicated in its log', dup(T), duplicated={T}),
           control('ambiguous copy: one D20-10 S19-07 target duplicated', dup(d_t[0]), duplicated={d_t[0]}),
           control('missing target: the qualifying copy\'s R19-02 target removed', drop(T), removed={T}),
           control('missing target: one D20-10 T19-24 target removed', drop(d_t[1]), removed={d_t[1]})]
    summ = dict(
        rows_read=len(base), later_copies=len(copies), references_in_copies=len(refs),
        reference_outcomes=dict(Counter(m['outcome'] for m in refs)), copy_status=dict(Counter(b['status'] for b in copies)),
        copies_by_producer=dict(Counter(b['producer'] for b in copies)),
        outside_rows=sum(b['status'] == 'outside these logs' for b in base), outside_references=sum(len(b['references']) for b in base if b['status'] == 'outside these logs'),
        agree_with_m23_07=sum(b['agrees_with_m23_07'] for b in copies),
        targets_distinct=len({m['target'] for m in refs if m.get('target')}), targets_by_log=dict(Counter(m['target'].split(' ')[0] for m in refs if m.get('target'))),
        d20_10=dict(rows=len(d2010), references=sum(len(b['references']) for b in d2010), resolved_both=sum(b['status'] == 'resolved' for b in d2010),
                    rerun_kinds=dict(Counter(str(b['rerun_kind']) for b in d2010)), inputs=sorted({b['w6_id'] for b in d2010}),
                    fit=sum(b['fit'] for b in d2010)),
        qualifying_copy=dict(file=fitcopy['file'], at=fitcopy['at'], target=T),
        counts=base_counts, controls=[dict(control=c['control'], changed=len(c['changed_copies']), counts=c['counts']) for c in ctl])
    assert base_counts == dict(executions=142, qualifying=71, originals=12)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'targets.json').write_text(json.dumps(dict(summary=summ, controls=ctl, copies=copies, outside=[b for b in base if b['status'] == 'outside these logs']), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
