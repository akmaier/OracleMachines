"""X205: attribute and replay X195's pigeon-family gains (v7k11taf vs v7k11tao vs v7j, five runs each).

X195: v7k11taf certified php_mix__3_28_0 / 1 / 3 / 4 (shape_first+canon, 8.8-9.5 s) and wphp__totalizer_4_48 /
wphp__adder_2_48 (tree+canon 7.8 s / tree_binary+canon 8.9 s) where v7j timed out; php_mix__3_28_2 was certified by both
(v7j 9.59 s). All single runs, near the clock. v7k11tao (X188's candidate, without X191's memoizations) was not run.
Here: those 7 X195 sources (bytes from X195's work directory, hashes checked against X195's run.jsonl), each run five
times under each of v7k11taf, v7k11tao and v7j (arm order rotated per repetition), one cold process each, 10 s CPU,
artifacts replayed (AA18.replay); the workers' stage events give the per-stage CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x205_attribute X195WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task X205.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import statistics
import sys

OUT = Path('experiments/results/x205-attribute')
ARMS = {'v7k11taf': 'experiments.claude_x195_heldout2', 'v7k11tao': 'experiments.claude_x188_heldout', 'v7j': 'experiments.claude_x125_policy_v7i'}
IDS = ['php_mix__3_28_0', 'php_mix__3_28_1', 'php_mix__3_28_2', 'php_mix__3_28_3', 'php_mix__3_28_4', 'wphp__totalizer_4_48', 'wphp__adder_2_48']
REPS = 5


def main(x195work, work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    x195 = {r['id']: r for r in map(json.loads, open('experiments/results/x195-heldout2/run.jsonl'))}
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    jobs = []
    for sid in IDS:
        p = Path(x195work) / 'src' / f'{sid}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x195[sid]['sha256'], sid
        for k in range(REPS):
            order = list(ARMS)[k % 3:] + list(ARMS)[:k % 3]
            jobs.append((sid, p, k, order))

    def go(j):
        sid, p, k, order = j
        out = []
        for a in order:
            r = V7J.call_full(ARMS[a], p, 'None', certs, f'{sid}_{k}__{a}')
            if r['result'] == 'certified':
                r['replay'] = AA18.replay(certs, f'{sid}_{k}__{a}')
            out.append(dict(id=sid, rep=k, arm=a, **r))
        return out
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for rs in ex.map(go, jobs):
            for r in rs:
                rows.append(r)
                f.write(json.dumps(r) + '\n')
    s = {}
    for sid in IDS:
        s[sid] = {}
        for a in ARMS:
            g = [r for r in rows if r['id'] == sid and r['arm'] == a]
            cert = [r for r in g if r['result'] == 'certified']
            stages = {}
            for r in g:
                for name, res, c in r['attempts']:
                    if c is not None:
                        stages.setdefault(name, []).append(c)
            s[sid][a] = dict(certified=len(cert), runs=len(g), cpu=sorted(r['cpu'] for r in cert), routes=sorted({r['route'] for r in cert}),
                             replay_failures=sum(not str(r.get('replay', '')).endswith('ok') for r in cert),
                             stage_cpu_median={k: round(statistics.median(v), 3) for k, v in stages.items()})
    s['totals'] = {a: sum(s[sid][a]['certified'] for sid in IDS) for a in ARMS}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
