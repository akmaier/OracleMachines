"""W20-19 / W20-20 / W20-23 / W20-24: what certificate does the frozen union produce for the structure questions' sources?
The union (v7k23, experiments.claude_x257_cdcl_first) certifies all of them (C7 correction); this records, per source, the
certificate it emits: route, format / kind, and the kind's structural content (pigeons / holes and their sizes for
counting / Hall kinds, equations for xor kinds, proof lines for rup kinds, other top-level fields' sizes), its byte size,
and the independent replay (v11, separate process). One AE6.call per source (10 s clock), load recorded.
Sources: 02814 sched_bubble_4_400, 02638 sched_totalizer_4_400 (W20-19); 03107 match_commander_renamed_17 (W20-20);
03161 complete_13 (W20-23); 03117 exact4_renamed_161 (W20-24).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_19_union_certs W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks W20-19, W20-20, W20-23 and W20-24.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/w20-19-union-certs')
IDS = {'02814': 'W20-19', '02638': 'W20-19', '03107': 'W20-20', '03161': 'W20-23', '03117': 'W20-24'}


def describe(cert):
    d = dict(format=cert.get('format'), kind=cert.get('kind'))
    for k, v in cert.items():
        if k in ('format', 'kind', 'cnf_sha256'):
            continue
        if isinstance(v, list):
            d[f'{k}_count'] = len(v)
            if v and isinstance(v[0], list):
                sizes = [len(x) for x in v if isinstance(x, list)]
                if sizes:
                    d[f'{k}_sizes'] = [min(sizes), max(sizes)]
            if v and isinstance(v[0], dict):
                d[f'{k}_keys'] = sorted(v[0].keys())[:8]
                if 'lits' in v[0]:
                    d[f'{k}_lits_sizes'] = [min(len(x['lits']) for x in v), max(len(x['lits']) for x in v)]
                if 'c' in v[0]:
                    d[f'{k}_c'] = sorted({x.get('c') for x in v})[:5]
        elif isinstance(v, (str, int, float)):
            d[k] = v if not isinstance(v, str) or len(v) < 80 else v[:80]
        elif isinstance(v, dict):
            d[f'{k}_keys'] = sorted(v.keys())[:10]
    return d


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    names = {r['id']: r['aliases'][0]['name'] for r in json.loads((Path(w6) / 'sources.json').read_text())}
    rows = []
    for sid, row_id in IDS.items():
        r = AE6.call('experiments.claude_x257_cdcl_first', Path(w6) / 'src' / f'{sid}.cnf', work, sid)
        r.pop('pre_cpu', None)
        row = dict(id=sid, name=names[sid], row=row_id, load=round(os.getloadavg()[0], 1), **r)
        c = work / f'{sid}.cert.json'
        if r['result'] == 'certified' and c.exists():
            row['replay'] = R.replay(work, sid, verifier='verifier/verify_certificate_v11.py')
            row['bytes'] = c.stat().st_size
            row['cert'] = describe(json.loads(c.read_text()))
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
