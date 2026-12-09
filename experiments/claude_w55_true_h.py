"""W55: true hole size H (all components) vs the time V67 needed, on V85's losses.

Run from the repository root: PYTHONPATH=. python3 experiments/claude_w55_true_h.py
Written by Opus (Claude Opus 5.5) for todo.md task W55.
"""
import json
from collections import Counter
import experiments.claude_v67_ordered_certified as V67, experiments.claude_v74_single_clause_holes as V74, experiments.claude_w26_refine_guard as W26
def hole_vars(cnf):
    tot = [0, 0]
    def record(vs, local):
        if local and len(vs) >= 2:
            tot[0] += len(vs); tot[1] += 1
    ns = dict(V74.__dict__); ns['_w26_record'] = record; ns['capacity'] = lambda local, vs, work: None
    exec(compile(W26.recording_find_pass(), V74.__file__, 'exec'), ns); ns['find_pass'](cnf, Counter()); return tot
rows = {x['name']: x for x in json.load(open('experiments/results/claude-v85-freeze/run.json'))['rows'] if x['source'] == 'v67'}
lost = {n for n, x in rows.items() if x['v67'] and not x['v85']}
for g, p, n, raw, t in V67.items():
    if n in lost:
        H, c = hole_vars([tuple(x) for x in raw]); print(json.dumps(dict(name=n, panel=p, H=H, comps=c, v67_cpu=rows[n]['v67_cpu'])), flush=True)
