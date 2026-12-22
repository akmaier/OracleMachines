"""G22-05: AJ5 reconciled with the source labels and replay status, from AJ5's unchanged raw log (no rerun).
Inputs: experiments/results/aj5-hashseed-audit/run.jsonl (624 rows = 208 sources x 3 rounds, two arms each), AJ5's frozen
run.json and corrected summary.json (both read, never rewritten; their sha256 recorded), X253's labels (truth True /
False / None per source, from x253-heldout13/j3/run.jsonl; checked equal to the labels AJ5 copied into its rows).
Decision rules (a call 'reports' the source):
  receipt   result 'certified' and replay ending ':ok' (cert:ok or model:ok);
  strict    receipt AND recorded worker CPU <= 10.0 s (the 10 s worker limit taken literally).
Per round and rule: the four disjoint cells -- both arms / only v7k23r2 / only v7k23 / neither -- each split by label
class (known SAT, known UNSAT, absent), plus timeouts per arm.
Sign agreement: every reporting call's answer against its witness kind (answer False <-> cert, True <-> model) and,
where a label exists, against the label; for absent labels, agreement of the answer across arms and rounds.
The 234 'wrong' entries of AJ5's frozen run.json are re-examined one by one: label, result, replay, answer, witness kind.
Output: experiments/results/g22-05-aj5-labels/run.json.
Run from the repository root: python3 -m experiments.claude_g22_05_aj5_labels
Written by Opus (Claude Opus 5.5) for todo.md task G22-05.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

A = Path('experiments/results/aj5-hashseed-audit')
OUT = Path('experiments/results/g22-05-aj5-labels')
ARMS = ('v7k23r2', 'v7k23')
LAB = {True: 'known SAT', False: 'known UNSAT', None: 'absent'}


def main():
    rows = [json.loads(l) for l in open(A / 'run.jsonl')]
    x253 = {r['id']: r['truth'] for r in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl'))}
    label_copy_ok = all(r['truth'] == x253[r['id']] for r in rows)
    frozen = json.loads((A / 'run.json').read_text())
    rep = lambda c: c['result'] == 'certified' and str(c.get('replay', '')).endswith(':ok')
    rules = {'receipt': rep, 'strict': lambda c: rep(c) and c['cpu'] is not None and c['cpu'] <= 10.0}
    cells = {}
    for rule, ok in rules.items():
        for rnd in range(3):
            t = {k: Counter() for k in ('both arms', 'only v7k23r2', 'only v7k23', 'neither')}
            for r in rows:
                if r['round'] != rnd:
                    continue
                a, b = ok(r['v7k23r2']), ok(r['v7k23'])
                cell = 'both arms' if a and b else 'only v7k23r2' if a else 'only v7k23' if b else 'neither'
                t[cell][LAB[x253[r['id']]]] += 1
            cells.setdefault(rule, {})[str(rnd)] = {k: dict(v, total=sum(v.values())) for k, v in t.items()}
            cells[rule][str(rnd)]['union'] = sum(cells[rule][str(rnd)][k]['total'] for k in ('both arms', 'only v7k23r2', 'only v7k23'))
            cells[rule][str(rnd)]['timeouts'] = {a: sum(1 for r in rows if r['round'] == rnd and r[a]['result'] == 'timeout') for a in ARMS}
    # sign agreement
    wit = lambda c: (c.get('replay') or '').split(':')[0]
    sign = Counter()
    answers = {}
    for r in rows:
        for a in ARMS:
            c = r[a]
            if not rep(c):
                continue
            sign['witness_matches_answer' if (c['answer'] is False) == (wit(c) == 'cert') and (c['answer'] is True) == (wit(c) == 'model') else 'witness_mismatch'] += 1
            lab = x253[r['id']]
            if lab is not None:
                sign['label_agrees' if c['answer'] is lab else 'label_disagrees'] += 1
            answers.setdefault(r['id'], set()).add(c['answer'])
    absent = sorted(s for s, v in x253.items() if v is None)
    absent_consistent = sum(1 for s in absent if len(answers.get(s, set())) == 1)
    absent_reported = sum(1 for s in absent if s in answers)
    absent_by_answer = Counter('UNSAT' if answers[s] == {False} else 'SAT' if answers[s] == {True} else 'mixed' for s in absent if s in answers)
    # the frozen 'wrong' entries
    by = {(r['id'], r['round']): r for r in rows}
    w = []
    for sid, rnd, arm in frozen['wrong']:
        c = by[(sid, rnd)][arm]
        w.append(dict(source=sid, round=rnd, arm=arm, label=x253[sid], result=c['result'], replay=c.get('replay'), answer=c.get('answer'),
                      witness=wit(c), cpu=c['cpu']))
    wsum = dict(entries=len(w), label_absent=sum(e['label'] is None for e in w), label_present=sum(e['label'] is not None for e in w),
                certified_replay_ok=sum(e['result'] == 'certified' and str(e['replay']).endswith(':ok') for e in w),
                answer_false_cert=sum(e['answer'] is False and e['witness'] == 'cert' for e in w),
                answer_true_model=sum(e['answer'] is True and e['witness'] == 'model' for e in w),
                families=dict(Counter(e['source'].split('__')[0] for e in w)), sources=len({e['source'] for e in w}),
                verdict='none is wrong: every entry is a replay-checked answer on a source without a label' if all(
                    e['label'] is None and e['result'] == 'certified' and str(e['replay']).endswith(':ok') for e in w) else 'see entries')
    over = [dict(source=r['id'], round=r['round'], arm=a, cpu=r[a]['cpu'], result=r[a]['result'], replay=r[a].get('replay'))
            for r in rows for a in ARMS if r[a]['result'] == 'certified' and r[a]['cpu'] is not None and r[a]['cpu'] > 10.0]
    res = dict(rows=len(rows), calls=2 * len(rows), sources=len(x253), label_classes=dict(Counter(LAB[v] for v in x253.values())),
               labels_in_aj5_rows_equal_x253=label_copy_ok,
               frozen_retained=dict(run_json_sha256=sha256((A / 'run.json').read_bytes()).hexdigest(), summary_json_sha256=sha256((A / 'summary.json').read_bytes()).hexdigest()),
               cells=cells, rounds_identical={rule: all(cells[rule][str(k)] == cells[rule]['0'] for k in (1, 2)) for rule in rules},
               sign=dict(sign), absent_label_sources=len(absent), absent_reported=absent_reported, absent_answer_consistent=absent_consistent,
               absent_by_answer=dict(absent_by_answer), over_10s_certified=over, frozen_wrong=wsum, frozen_wrong_entries=w)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k not in ('frozen_wrong_entries', 'cells')}, indent=1))
    for rule in rules:
        for rnd in ('0', '1', '2'):
            c = cells[rule][rnd]
            print(rule, rnd, {k: c[k] for k in ('both arms', 'only v7k23r2', 'only v7k23', 'neither')}, 'union', c['union'], 'timeouts', c['timeouts'])


if __name__ == '__main__':
    main()
