"""G22-09: double counting of repeated evidence in the 502-call table (F21-04's per-original inventory).
Three identity views over the 502 calls (each call: the original CNF digest 'source' and its witness roles with full
digests, sidecars included, as F21-04 recorded them):
  original CNF     distinct source digests
  witness only     distinct witness role sets {role: sha256} ignoring the source
  exact role set   distinct (source, witness role set)
Per view and per deposit (and for each deposit pair): calls, distinct, repeats (calls - distinct). Successes only for the
witness views (timeouts have no witness). Cross-checks: witness sets shared by different sources (would merge evidence
for different inputs), sources with more than one distinct witness set (an example is reported in full).
Distinct-check definitions reconciled:
  F21-02    D20 only: units deduplicated by key = sorted (role, sha256) of the unit's files + the tracked source digest
            (if any) -> launches
  E21-11    D20 with the same key (E21-03's replay_unit per key) PLUS every Y20-18 record checked once, no dedup
Both recomputed from the tracked indexes and compared with F21-02's recorded 32 and with the exact-role-set view.
Output: experiments/results/g22-09-double-counting/run.json.
Run from the repository root: python3 -m experiments.claude_g22_09_double_counting
Written by Opus (Claude Opus 5.5) for todo.md task G22-09.
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'g22-09-double-counting'


def main():
    inv = json.loads((R / 'f21-04-original-inventory/inventory.json').read_text())['originals']
    calls = [dict(t, source=o['source']) for o in inv for t in o['trials']]
    wset = lambda c: tuple(sorted((k, v['sha256']) for k, v in (c.get('witnesses') or {}).items()))
    succ = [c for c in calls if c['status'] == 'success' and c.get('witnesses')]
    deps = sorted({c['deposit'] for c in calls})

    def view(cs):
        return dict(calls=len(cs), original_cnf=len({c['source'] for c in cs}),
                    witness_only=len({wset(c) for c in cs if c.get('witnesses')}),
                    exact_role_set=len({(c['source'], wset(c)) for c in cs if c.get('witnesses')}),
                    successes_with_witness=sum(1 for c in cs if c['status'] == 'success' and c.get('witnesses')))
    views = dict(all=view(calls), **{d: view([c for c in calls if c['deposit'] == d]) for d in deps})
    for v in views.values():
        v['repeats'] = dict(original_cnf=v['calls'] - v['original_cnf'], exact_role_set=v['successes_with_witness'] - v['exact_role_set'],
                            witness_only=v['successes_with_witness'] - v['witness_only'])
    pairs = {}
    for a, b in combinations(deps, 2):
        A = {(c['source'], wset(c)) for c in succ if c['deposit'] == a}
        B = {(c['source'], wset(c)) for c in succ if c['deposit'] == b}
        SA = {c['source'] for c in calls if c['deposit'] == a}
        SB = {c['source'] for c in calls if c['deposit'] == b}
        pairs[f'{a} & {b}'] = dict(shared_sources=len(SA & SB), shared_exact_bundles=len(A & B))
    by_w = defaultdict(set)
    by_s = defaultdict(set)
    for c in succ:
        by_w[wset(c)].add(c['source'])
        by_s[c['source']].add(wset(c))
    w_multi = {str(k): sorted(v) for k, v in by_w.items() if len(v) > 1}
    s_multi = {s: v for s, v in by_s.items() if len(v) > 1}
    ex = None
    if s_multi:
        s = sorted(s_multi, key=lambda x: -len(s_multi[x]))[0]
        ex = dict(source=s, distinct_witness_sets=len(s_multi[s]),
                  calls=[dict(deposit=c['deposit'], run=c['run'], call=c['call'], label=c.get('label'), witnesses={k: v['sha256'] for k, v in c['witnesses'].items()})
                         for c in succ if c['source'] == s])
    # distinct-check definitions
    idx = json.loads((R / 'd20-05-replay-index/index.json').read_text())
    key = lambda u: tuple(sorted((r, f['sha256']) for r, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())
    d20_keys = {key(u) for u in idx['units']}
    y = json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())['ids']
    yrec = [e for e in y if e['files']]
    yset = {tuple(sorted((k, v['sha256']) for k, v in e['files'].items())) for e in yrec}
    f02 = json.loads((R / 'f21-02-single-launch/run.json').read_text())['positives']
    checks = dict(f21_02=dict(scope='D20 units', units=len(idx['units']), distinct_checks=len(d20_keys), recorded=f02['distinct_checks'],
                              recorded_launches=f02['launches'], equal=len(d20_keys) == f02['distinct_checks']),
                  e21_11=dict(scope='D20 units (same key) + every Y20-18 record', d20_checks=len(d20_keys), y20_18_checks=len(yrec),
                              y20_18_distinct_role_sets=len(yset), y20_18_repeat_checks=len(yrec) - len(yset), total_checks=len(d20_keys) + len(yrec)),
                  d20_key_vs_exact_role_set=dict(d20_key_distinct=len(d20_keys), d20_exact_role_set_in_502_table=views['D20']['exact_role_set'],
                                                 note='the D20 key includes the cnf role and the tracked source; the 502-table view keys on (original source, witness roles)'))
    res = dict(views=views, deposit_pairs=pairs, witness_sets_shared_by_different_sources=len(w_multi), witness_sets_shared_examples=dict(list(w_multi.items())[:3]),
               sources_with_several_witness_sets=len(s_multi), example_same_source_different_witnesses=ex, distinct_check_definitions=checks)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k not in ('example_same_source_different_witnesses',)}, indent=1))
    print(json.dumps(ex, indent=1)[:1500])


if __name__ == '__main__':
    main()
