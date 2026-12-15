"""X214 (replay part): X207's v8 replay on every artifact stored by X214's W6 run (both arms).

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x214_replay WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X214.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/x214-v7k14/w6')


def main(work):
    import experiments.claude_x207_replay_v8 as R
    d = Path(work) / 'certs'
    names = sorted({p.name[:-len('.cert.json')] for p in d.glob('*.cert.json')} | {p.name[:-len('.model.json')] for p in d.glob('*.model.json')})

    def go(n):
        c = d / f'{n}.cert.json'
        fmt = json.loads(c.read_text()).get('format') if c.exists() else 'model'
        return dict(name=n, format=fmt, v8=R.replay(d, n))
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(go, names))
    (OUT / 'replay_v8.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = dict(artifacts=len(rows), by_format={f: dict(n=sum(r['format'] == f for r in rows), ok=sum(r['format'] == f and r['v8'].endswith('ok') for r in rows))
                                             for f in sorted({r['format'] for r in rows})},
             failures=[(r['name'], r['v8']) for r in rows if not r['v8'].endswith('ok')])
    (OUT / 'replay_v8.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
