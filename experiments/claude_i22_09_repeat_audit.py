"""I22-09: what counts as a repeat across the X255, X259 and X260 ledgers (records only).
Ledgers: panels -- X255 grid run 1 (x246 grid only), X255 grid run 2 + panels, X259, X260 (panels.jsonl each); W6 --
X255 and X260 (w6/run.jsonl + w6/replay.jsonl). X259's W6 run was stopped and its partial log deleted: it is kept as
'unknown' and enters no count. Panel keys carry no digest; I22-08's key -> digest map (same harness chain and manifests)
supplies it; W6 rows carry bytes_sha256.
Every row is one trial of an item in which the ledger's candidate arm and the reference arm v7k22g (W6: label v7k17 =
claude_x248_gate_slice) ran side by side. Kinds, per item:
  same-trial comparison   the candidate and the reference verdict inside one row (what X240's pair() compares);
  first trial             the row with run '' (W6: the run.jsonl row) of each ledger;
  repeated reference arm  the reference arm's first trials of the same item in different ledgers -- the same module on
                          the same bytes, run again; the candidates differ (v7k22c / v7k22d / v7k22e), so they never
                          repeat each other across ledgers;
  selective repetition    the '_r0'/'_r1' rows (W6: replay.jsonl), run only for items whose first trial was discordant.
Accounts for all 270 panel keys (by digest): ledgers holding each, first trials, reference first trials and their
agreement, selective repetitions and in which ledger, candidate trials per arm. W6: reference-arm agreement between X255
and X260 per digest, selective repetitions, and the overlap of W6 digests with the panel digests.
Output: experiments/results/i22-09-repeat-audit/repeats.json.
Run from the repository root: python3 -m experiments.claude_i22_09_repeat_audit
Written by Opus (Claude Opus 5.5) for todo.md task I22-09.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'i22-09-repeat-audit'
REF = 'v7k22g'
PANELS = {'X255 run 1': (R / 'x255-canon-shape-first/grid-run1/panels.jsonl', 'v7k22c'),
          'X255 run 2': (R / 'x255-canon-shape-first/panels.jsonl', 'v7k22c'),
          'X259': (R / 'x259-split-gated/panels.jsonl', 'v7k22d'),
          'X260': (R / 'x260-lazy-split/panels.jsonl', 'v7k22e')}
W6 = {'X255': R / 'x255-canon-shape-first/w6', 'X260': R / 'x260-lazy-split/w6'}


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def ok(x):
    return x['result'] == 'certified'


def main():
    dig = json.loads((R / 'i22-08-x260-panel-identity/identity.json').read_bytes())['keys']
    items = defaultdict(lambda: dict(trials=[]))
    for led, (p, cand) in PANELS.items():
        for r in jl(p):
            k = f"{r['set']}:{r['id']}"
            items[k]['trials'].append(dict(ledger=led, run=r['run'], candidate=cand, cand_ok=ok(r[cand]), ref_ok=ok(r[REF]), ref_cpu=r[REF].get('cpu'),
                                           kind='first trial' if r['run'] == '' else 'selective repetition'))
    assert len(items) == 270 and set(items) == set(dig)
    acc, ref_flip, cls = {}, [], Counter()
    for k, it in sorted(items.items()):
        t = it['trials']
        first = [x for x in t if x['kind'] == 'first trial']
        sel = [x for x in t if x['kind'] == 'selective repetition']
        ledgers = sorted({x['ledger'] for x in t})
        disc_first = sorted(x['ledger'] for x in first if x['cand_ok'] != x['ref_ok'])
        sel_ledgers = sorted({x['ledger'] for x in sel})
        assert sel_ledgers == disc_first, (k, sel_ledgers, disc_first)        # repetitions only where the first trial was discordant
        assert all(Counter(x['ledger'] for x in sel)[l] == 2 for l in sel_ledgers)
        ref_first = {x['ledger']: x['ref_ok'] for x in first}
        ref_all = [x['ref_ok'] for x in t]
        flip = len(set(ref_first.values())) > 1
        if flip:
            ref_flip.append((k, ref_first))
        acc[k] = dict(sha256=dig[k]['sha256'], ledgers=ledgers, first_trials=len(first), same_trial_comparisons=len(t),
                      reference_trials=len(ref_all), reference_first_trials=len(ref_first), reference_first_agree=not flip,
                      reference_all_agree=len(set(ref_all)) == 1,
                      reference_successes=sum(ref_all), reference_certified_cpu=sorted(x['ref_cpu'] for x in t if x['ref_ok']),
                      selective_repetitions=len(sel), repeated_in=sel_ledgers,
                      candidate_trials={c: sum(1 for x in t if x['candidate'] == c) for c in sorted({x['candidate'] for x in t})},
                      first_cells={x['ledger']: ('both' if x['cand_ok'] and x['ref_ok'] else 'candidate only' if x['cand_ok'] else
                                                 'reference only' if x['ref_ok'] else 'neither') for x in first})
        cls[(len(first), len(sel) > 0)] += 1
    # W6
    w6 = {n: {r['bytes_sha256']: r for r in jl(d / 'run.jsonl')} for n, d in W6.items()}
    rep = {n: jl(d / 'replay.jsonl') for n, d in W6.items()}
    assert all(len(v) == 3500 for v in w6.values())
    same_set = set(w6['X255']) == set(w6['X260'])
    ref_dis = sorted((w6['X255'][h]['id'], ok(w6['X255'][h]['v7k17']), ok(w6['X260'][h]['v7k17'])) for h in w6['X255'] if h in w6['X260']
                     and ok(w6['X255'][h]['v7k17']) != ok(w6['X260'][h]['v7k17']))
    first_disc = {n: sorted(r['id'] for r in v.values() if ok(r['v7k18a']) != ok(r['v7k17'])) for n, v in w6.items()}
    reps = {n: dict(rows=len(v), ids=sorted({x['id'] for x in v}), per_id=dict(Counter(x['id'] for x in v)),
                    only_discordant=sorted({x['id'] for x in v}) == first_disc[n]) for n, v in rep.items()}
    panel_digests = {v['sha256'] for v in acc.values()}
    w6_overlap = sorted(panel_digests & (set(w6['X255']) | set(w6['X260'])))
    gains = json.loads((R / 'x260-lazy-split/panels.json').read_bytes())['stable_gains']
    x260_gains = {g: dict(sha256=acc[g]['sha256'], reference_trials=acc[g]['reference_trials'], reference_successes=acc[g]['reference_successes'],
                          reference_certified_cpu=acc[g]['reference_certified_cpu'], first_cells=acc[g]['first_cells']) for g in gains}
    mixed = sorted(k for k, v in acc.items() if 0 < v['reference_successes'] < v['reference_trials'])
    summ = dict(panel_keys=len(acc), distinct_digests=len(panel_digests),
                keys_by_first_trials_and_repetition={f'{a} first trials, {"with" if b else "no"} selective repetition': n for (a, b), n in sorted(cls.items())},
                same_trial_comparisons=sum(v['same_trial_comparisons'] for v in acc.values()),
                first_trials=sum(v['first_trials'] for v in acc.values()),
                selective_repetitions=dict(rows=sum(v['selective_repetitions'] for v in acc.values()),
                                           keys=sum(v['selective_repetitions'] > 0 for v in acc.values()),
                                           by_ledger=dict(Counter(l for v in acc.values() for l in v['repeated_in'])),
                                           keys_repeated_in_more_than_one_ledger=sorted(k for k, v in acc.items() if len(v['repeated_in']) > 1)),
                reference_arm=dict(first_trials=sum(v['reference_first_trials'] for v in acc.values()),
                                   keys_with_repeated_reference=sum(v['reference_first_trials'] > 1 for v in acc.values()),
                                   first_trials_disagree=ref_flip, all_trials_disagree=sorted(k for k, v in acc.items() if not v['reference_all_agree'])),
                candidate_arms_never_repeat_across_ledgers=True,
                reference_mixed_verdict_keys=dict(n=len(mixed), keys={k: (acc[k]['reference_successes'], acc[k]['reference_trials'], acc[k]['reference_certified_cpu']) for k in mixed}),
                x260_stable_gains=x260_gains,
                w6=dict(ledgers=list(W6), same_3500_digests=same_set, reference_first_trial_disagreements=ref_dis,
                        first_trial_discordant=first_disc, selective_repetitions=reps, overlap_with_panel_digests=len(w6_overlap),
                        X259='unknown: stopped after 1,120 of 3,500 sources, partial log deleted; no rows, not counted',
                        X259_w6_directory_present=(R / 'x259-split-gated/w6').exists()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'repeats.json').write_text(json.dumps(dict(summary=summ, keys=acc), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
