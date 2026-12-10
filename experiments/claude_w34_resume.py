"""W34 resume: finish W34's frozen run after a timer race.

W34's run stopped at row 4,027 of 4,682: a SIGPROF from V93.run_slice
fired inside run_slice's own cleanup while the V85 comparator arm ran
(experiments.claude_v93_cdcl_slice.Slice escaped safe_trial). The race is
the one W39 met; as there, it is counted as a decline of that arm
('race' status). This driver does not change W34's frozen files: it
checks W34's manifest hashes, imports W34's route and inputs, keeps the
4,027 logged rows, re-runs from the first unlogged row with the race
caught, appends to W34's run.jsonl and writes W34's summary (same code as
W34.run's summary, plus race counts).

Run from the repository root: python3 -m experiments.claude_w34_resume
Written by Opus (Claude Opus 5.5) for todo.md task W34.
"""
from collections import Counter
import json

import experiments.claude_u1_union as U
import experiments.claude_v85_freeze as V85
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w34_freeze as W34


def trial(cnf, truth, route):
    try:
        t = V89.safe_trial(cnf, truth, route)
        t['race'] = False
        return t
    except V93.Slice:
        return dict(answer=None, status='race', cpu_seconds=10.0, work=Counter(), race=True)


def main():
    man = json.loads(W34.MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = W34.items()
    assert [(s, n) for s, _, n, _, _ in xs] == [(m['source'], m['name']) for m in man['inputs']]
    log_path = W34.OUT / 'run.jsonl'
    rows = [json.loads(l) for l in log_path.open()]
    done = len(rows)
    v85 = json.loads((V85.OUT / 'run.json').read_text())['rows']
    with log_path.open('a') as log:
        for i in range(done, len(xs)):
            s, p, n, raw, truth = xs[i]
            m = man['inputs'][i]
            cnf = [tuple(c) for c in raw]
            row = dict(source=s, panel=p, name=n, truth=truth, sha256=m['sha256'])
            t = trial(cnf, truth if truth is not None else False, W34.route)
            row.update(w34=t['answer'] is not None, w34_cpu=round(t['cpu_seconds'], 3), w34_status=t['status'],
                       w34_step=next((k[9:] for k in t['work'] if k.startswith('step_w34_')), None))
            if s == 'v85':
                row.update(v85=v85[i]['v85'], v85_cpu=v85[i]['v85_cpu'])
            else:
                t = trial(cnf, truth if truth is not None else False, V85.route)
                row.update(v85=t['answer'] is not None, v85_cpu=round(t['cpu_seconds'], 3), v85_status=t['status'])
            row['resumed'] = True
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    assert len(rows) == len(xs)
    s = {'resumed_from_row': done}
    for src in dict.fromkeys(r['source'] for r in rows):
        for truth in (True, False, None):
            g = [r for r in rows if r['source'] == src and r['truth'] == truth]
            if g:
                s[f'{src}|{truth}'] = dict(n=len(g), v85=sum(r['v85'] for r in g), w34=sum(r['w34'] for r in g),
                                           gained=sum(r['w34'] and not r['v85'] for r in g),
                                           lost=sum(r['v85'] and not r['w34'] for r in g),
                                           steps=dict(Counter(r['w34_step'] for r in g if r['w34'])))
    uniq = {}
    for r in rows:
        u = uniq.setdefault(r['sha256'], dict(v85=False, w34=False))
        u['v85'] |= r['v85']
        u['w34'] |= r['w34']
    s['unique_sources'] = dict(n=len(uniq), v85=sum(u['v85'] for u in uniq.values()), w34=sum(u['w34'] for u in uniq.values()),
                               gained=sum(u['w34'] and not u['v85'] for u in uniq.values()),
                               lost=sum(u['v85'] and not u['w34'] for u in uniq.values()))
    s['races'] = dict(w34=sum(r.get('w34_status') == 'race' for r in rows), v85=sum(r.get('v85_status') == 'race' for r in rows))
    (W34.OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
