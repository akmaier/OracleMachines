"""C25-05: the timing comparison at the input level.
Joins the 282 qualifying positions of A25-04 (their exit class) and B25-06 (serial or pooled) to the 215 timed originals
of U24-08 through the position strings that U24-08 lists per original (qualifying_records). Each position is placed in
exactly one class:
  serial, no exit     a final event, no recorded exit, not pooled (78);
  pooled, no exit     the K20-22 y2018 records run three at a time (199);
  clean exit          a final event and a recorded return code 0 (5, K20-20).
Per original (keyed by full source digest) the script reports which classes it has, the intersections, and the verdict.
Cross-checks: every position's replay kind (model:ok / cert:ok) agrees with its original's verdict; B25-06's per-log counts
and A25-04's exit counts are reproduced; every one of the 215 timed originals has at least one position and no untimed
original has one.
Unsupported joins: U24-08 counts, per original, the qualifying positions with no indexed witness of their own run (T19-23 25,
K20-20 5). The script identifies those positions and keeps them visible in every table; the per-original counts must equal
U24-08's.
No exit is inferred: positions without a recorded exit stay 'not recorded'. Nothing is run.
Output: experiments/results/c25-05-timing-inputs/timing_inputs.json
Run from the repository root: python3 -m experiments.claude_c25_05_timing_inputs
Written by Opus (Claude Opus 5.5) for todo.md task C25-05.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'c25-05-timing-inputs'
PINS = {'a25-04-abnormal-exit/exits.json': '21054d8b3bfc90eb07058cda862e80924ce310d476aae55ca197020acdd03675',
        'b25-06-clock-scope/clock_scope.json': 'd31c6c919b03cb4d58312fd095efdc02743268b94a723dbfd4155529d5a893b5',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4'}
POOLED_LOG = 'k20-22-replay-cpu/run.json'
UNSUPPORTED = ('t19-15-23/run.json $.T19-23', 'k20-20-exit-records/runs.jsonl')


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest().startswith(PINS[p]), p
    return json.loads(b)


def main():
    exits = js('a25-04-abnormal-exit/exits.json')
    clock = js('b25-06-clock-scope/clock_scope.json')
    archive = js('u24-08-archive-table/archive_table.json')['rows']

    pos = {r['position']: r for r in exits['rows'] if r['qualifying']}
    assert len(pos) == 282
    owner = {}
    for r in archive:
        for p in r['qualifying_records']:
            assert p not in owner
            owner[p] = r
    assert owner.keys() == pos.keys()
    timed = {r['source'] for r in archive if r['timed']}
    assert len(timed) == 215 and {r['source'] for r in owner.values()} == timed

    def cls(p):
        x = pos[p]
        assert x['final_event'] and x['verified'] and x['result'] == 'certified'
        if x['exit'] == 'return code 0':
            return 'clean exit'
        assert x['exit'] == 'not recorded'
        return 'pooled, no exit' if x['log'] == POOLED_LOG else 'serial, no exit'

    rows = []
    for p in sorted(pos):
        o = owner[p]
        kind = pos[p]['replay'].split(':')[0]
        assert pos[p]['replay'].endswith(':ok') and {'model': 'SAT', 'cert': 'UNSAT'}[kind] == o['verdict'], p
        rows.append(dict(position=p, log=pos[p]['log'], cls=cls(p), exit=pos[p]['exit'], final_cpu=pos[p]['final_cpu'],
                         source=o['source'], id=o['id'], verdict=o['verdict'], unsupported_join=p.startswith(UNSUPPORTED)))

    c = Counter(r['cls'] for r in rows)
    assert c == {'serial, no exit': 78, 'pooled, no exit': 199, 'clean exit': 5}
    no_exit = Counter(r['log'] for r in rows if r['cls'] != 'clean exit')
    assert dict(no_exit) == clock['summary']['by_log'] and clock['summary']['serial'] == 78 and clock['summary']['pooled'] == 199
    assert Counter(r['exit'] for r in rows) == exits['qualifying']['exit']

    # unsupported joins, per original, must equal U24-08
    uj = Counter(r['source'] for r in rows if r['unsupported_join'])
    assert {r['source']: r['unsupported_join_positions'] for r in archive if r['unsupported_join_positions']} == dict(uj)
    assert sum(uj.values()) == 30 and Counter(r['log'] for r in rows if r['unsupported_join']) == \
        {'t19-15-23/run.json': 25, 'k20-20-exit-records/runs.jsonl': 5}

    # per original
    per = defaultdict(lambda: defaultdict(list))
    for r in rows:
        per[r['source']][r['cls']].append(r['position'])
    by_source = {r['source']: r for r in archive}
    originals = []
    for h in sorted(per, key=lambda h: by_source[h]['id']):
        v = per[h]
        sup = [p for k in v for p in v[k] if not p.startswith(UNSUPPORTED)]
        originals.append(dict(source=h, id=by_source[h]['id'], verdict=by_source[h]['verdict'], timing=by_source[h]['timing'],
                              classes=sorted(v), positions={k: sorted(ps) for k, ps in sorted(v.items())},
                              unsupported_join_positions=uj.get(h, 0),
                              classes_without_unsupported=sorted({k for k, ps in v.items() for p in ps if not p.startswith(UNSUPPORTED)}),
                              supported_positions=len(sup)))
    assert len(originals) == 215 and sum(o['supported_positions'] for o in originals) == 252

    def table(key):
        t = Counter((' + '.join(o[key]) or '(none)', o['verdict']) for o in originals)
        out = defaultdict(dict)
        for (k, v), n in t.items():
            out[k][v] = n
        return {k: dict(SAT=v.get('SAT', 0), UNSAT=v.get('UNSAT', 0), total=sum(v.values())) for k, v in sorted(out.items())}

    by_class = {k: dict(positions=n, originals=len({r['source'] for r in rows if r['cls'] == k}),
                        SAT=len({r['source'] for r in rows if r['cls'] == k and r['verdict'] == 'SAT'}),
                        UNSAT=len({r['source'] for r in rows if r['cls'] == k and r['verdict'] == 'UNSAT'}),
                        unsupported_join_positions=sum(r['unsupported_join'] for r in rows if r['cls'] == k))
                for k, n in sorted(c.items())}
    pooled_vs_label = Counter((o['timing'], ' + '.join(o['classes'])) for o in originals)
    assert all((t == 'pooled') == (k == 'pooled, no exit') for (t, k) in pooled_vs_label)

    summary = dict(
        positions=282, supported_positions=252, timed_originals=215, by_class=by_class,
        intersections=table('classes'),
        intersections_without_unsupported_joins=table('classes_without_unsupported'),
        unsupported_joins=dict(positions=30, by_log={'t19-15-23/run.json $.T19-23': 25, 'k20-20-exit-records/runs.jsonl': 5},
                               originals={by_source[h]['id']: n for h, n in sorted(uj.items(), key=lambda kv: by_source[kv[0]]['id'])},
                               originals_full_digest=sorted(uj)),
        originals_with_clean_exit_supported=sorted(o['id'] for o in originals
                                                   if any(not p.startswith(UNSUPPORTED) for p in o['positions'].get('clean exit', []))),
        u24_08_timing_label=dict(Counter(f"{t} -> {k}" for (t, k) in pooled_vs_label.elements())),
        return_codes_inferred=0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'timing_inputs.json').write_text(json.dumps(dict(summary=summary, originals=originals, positions=rows),
                                                       indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
