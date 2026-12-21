"""E21-05: the 218 checked originals (afternoon review: 19 from the D20 index with at least one recorded success -- 8 SAT,
11 UNSAT -- and 199 certified Y20-18 records -- 115 SAT, 84 UNSAT) reconciled against the frozen W6 manifest
(y3-identity-join/sources.jsonl, panel w6, unchanged since 618491c39) by exact source bytes (sha256 of the deposited /
tracked source = the manifest's byte_sha256).
Classes per original: W6 (exactly one manifest row), ambiguous (several rows), outside W6 (none; the other y3 panels are
listed when they match). Splits: SAT / UNSAT (by the replayed witness: model = SAT, certificate = UNSAT; compared with the
manifest truth for W6 matches), X251 misses (the 41 IDs of D21-10) vs other W6 IDs. Replay is a checked witness, not a
budget fit: no time field is used.
Run from the repository root: python3 -m experiments.claude_e21_05_originals_w6
Written by Opus (Claude Opus 5.5) for todo.md task E21-05.
"""
from collections import Counter, defaultdict
import contextlib
import io
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'e21-05-originals-w6'


def main():
    import experiments.claude_d21_02_validate as D02
    vs = D02.load_saved()
    y3 = [json.loads(l) for l in (R / 'y3-identity-join/sources.jsonl').read_text().splitlines() if l.strip()]
    by_hash = defaultdict(list)
    for r in y3:
        by_hash[r['byte_sha256']].append(r)
    misses = {r['id'] for r in json.loads((R / 'd21-10-x251-misses/run.json').read_text())['rows']}
    origs = {}                                       # source sha256 -> dict
    idx = json.loads((R / 'd20-05-replay-index/index.json').read_text())
    succ = vs.recorded_successes()
    for u in idx['units']:
        if (u['run'], u['tag']) not in succ:
            continue
        s = dict(vs.signature(u))
        o = origs.setdefault(s['cnf'], dict(sha256=s['cnf'], archives=set(), witness=set(), records=[]))
        o['archives'].add('D20')
        o['witness'].add('SAT' if u['witness'] == 'model.json' else 'UNSAT')
        o['records'].append(f"{u['run']}/{u['tag']}")
    y = json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())
    for e in y['ids']:
        if e['recorded_result'] != 'certified':
            continue
        h = e['files']['cnf']['sha256']
        o = origs.setdefault(h, dict(sha256=h, archives=set(), witness=set(), records=[]))
        o['archives'].add('Y20-18')
        o['witness'].add('SAT' if 'model.json' in e['files'] else 'UNSAT')
        o['records'].append(f"Y20-18/{e['id']}")
    rows = []
    for h, o in sorted(origs.items()):
        m = by_hash.get(h, [])
        w6 = [r for r in m if r['panel'] == 'w6']
        cls = 'W6' if len(w6) == 1 else 'ambiguous' if len(w6) > 1 else 'outside W6'
        verdict = '/'.join(sorted(o['witness']))
        row = dict(sha256=h, archives=sorted(o['archives']), verdict=verdict, records=o['records'][:6], n_records=len(o['records']), cls=cls,
                   w6_ids=[r['id'] for r in w6], other_panels=sorted({f"{r['panel']}:{r['id']}" for r in m if r['panel'] != 'w6'}))
        if len(w6) == 1:
            row['manifest_truth'] = 'SAT' if w6[0]['truth'] else 'UNSAT'
            row['truth_agrees'] = row['manifest_truth'] == verdict
            row['x251_miss'] = w6[0]['id'] in misses
        rows.append(row)
    c = Counter((r['cls'], r['verdict']) for r in rows)
    w6r = [r for r in rows if r['cls'] == 'W6']
    out = dict(originals=len(rows), by_archive=dict(Counter('+'.join(r['archives']) for r in rows)),
               by_verdict=dict(Counter(r['verdict'] for r in rows)),
               by_class_and_verdict={f'{a}/{b}': n for (a, b), n in sorted(c.items())},
               w6=dict(n=len(w6r), x251_misses=dict(n=sum(r['x251_miss'] for r in w6r), SAT=sum(r['x251_miss'] and r['verdict'] == 'SAT' for r in w6r),
                                                   UNSAT=sum(r['x251_miss'] and r['verdict'] == 'UNSAT' for r in w6r),
                                                   ids=sorted(r['w6_ids'][0] for r in w6r if r['x251_miss'])),
                       other_ids=dict(n=sum(not r['x251_miss'] for r in w6r), SAT=sum(not r['x251_miss'] and r['verdict'] == 'SAT' for r in w6r),
                                      UNSAT=sum(not r['x251_miss'] and r['verdict'] == 'UNSAT' for r in w6r)),
                       truth_disagreements=[r for r in w6r if not r['truth_agrees']]),
               ambiguous=[r for r in rows if r['cls'] == 'ambiguous'],
               outside_w6=[dict(sha256=r['sha256'][:16], verdict=r['verdict'], records=r['records'], other_panels=r['other_panels']) for r in rows if r['cls'] == 'outside W6'],
               mixed_verdicts=[r for r in rows if '/' in r['verdict']],
               note='replay = a checked witness for these bytes; it is not a budget fit and no time is used', rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
