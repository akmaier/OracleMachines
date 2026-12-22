"""I22-06: what the archived records hold for the 140 AJ5 reports without checked evidence, and the 14 'neither' inputs.
Population (I22-01's table): X253 inputs where AJ5 reported an answer and no bundle or raw proof checks it (140), and
inputs with neither an AJ5 answer nor checked evidence (14). Per input:
  family;
  label provenance  the X253 manifest's truth and how the generator set it (claude_x253_heldout13.py: the put() call
                    for the family passes a construction flag/literal, or the truth returned by the family's instance());
                    agreement of AJ5's answer with it;
  source bytes      'matching bytes' when tracked storage holds bytes with the original digest (H22-04 scope.json
                    source_bytes, plus G22-01's focus-sources.tar.gz), else 'reference alone' (the digest is only
                    mentioned; files listed); G22-01's record of the digest bound at execution is kept separately;
  checker output    what is retained per call: the receipt's replay string (AJ5 6 calls, X253 2 calls), checker CPU
                    (none), the witness (G22-01: deleted after replay; none in H22-04's scan), any checker log (none
                    found under a name tied to the input).
Then 'establishes' / 'cannot establish' per group is derived from these fields, not asserted.
Output: experiments/results/i22-06-aj5-uncorroborated/records.json.
Run from the repository root: python3 -m experiments.claude_i22_06_aj5_uncorroborated
Written by Opus (Claude Opus 5.5) for todo.md task I22-06.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import tarfile

R = Path('experiments/results')
OUT = R / 'i22-06-aj5-uncorroborated'


def jl(p):
    return [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]


def provenance():
    """family -> how the generator sets truth, read from the X253 generator source"""
    src = Path('experiments/claude_x253_heldout13.py').read_text()
    out = {}
    for m in re.finditer(r"put\('(\w+)',\s*(.*)\)\s*$", src, re.M):
        fam, args = m.group(1), m.group(2)
        last = args.rsplit(',', 1)[-1].strip()
        kind = ('generator instance() return value' if last == 'truth' else 'unknown (None)' if last == 'None'
                else f'construction ({last})')
        out.setdefault(fam, set()).add(kind)
    return {k: sorted(v) for k, v in out.items()}


def item_prov(kinds, prior):
    """the generator path for one item: a family with a literal False (UNSAT) and a SAT flag splits by the label"""
    if len(kinds) == 1:
        return kinds[0]
    pick = [k for k in kinds if (k == 'construction (False)') == (prior == 'UNSAT')]
    assert len(pick) == 1, (kinds, prior)
    return pick[0]


def main():
    table = json.loads((R / 'i22-01-x253-table/table.json').read_bytes())['rows']
    scope = {r['sha256']: r for r in json.loads((R / 'h22-04-x253-scope/scope.json').read_bytes())['rows']}
    with tarfile.open(R / 'g22-01-aj5-witnesses/focus-sources.tar.gz') as tf:
        focus = {sha256(tf.extractfile(m).read()).hexdigest(): m.name for m in tf.getmembers() if m.isfile()}
    inv = {}
    for r in jl('g22-01-aj5-witnesses/inventory.jsonl'):
        inv.setdefault(r['source'], []).append(r)
    prov = provenance()
    pop = [r for r in table if (r['aj5_reported'] and not r['checked_answer']) or (not r['aj5_reported'] and not r['checked_answer'])]
    recs = []
    for r in pop:
        h = r['sha256']
        sc = scope[h]
        tracked = sorted({tuple(x) for x in sc['source_bytes']} | ({(str(R / 'g22-01-aj5-witnesses/focus-sources.tar.gz'), focus[h])} if h in focus else set()))
        calls = inv[r['id']]
        bound = {c['source_role']['bound_at_execution'] for c in calls}
        aj5_calls = r['aj5']
        rep = Counter(t['replay'] for t in aj5_calls if t['result'] == 'certified')
        x_rep = Counter(t['replay'] for t in r['x253'].values() if t['result'] == 'certified')
        ans = r['aj5_reported']
        recs.append(dict(id=r['id'], sha256=h, family=r['family'], group='AJ5 reported, no checked evidence' if ans else 'neither',
                         prior=r['prior'], label_provenance=item_prov(prov[r['family']], r['prior']),
                         aj5_answer=ans[0] if ans and len(ans) == 1 else ans, aj5_agrees_with_prior=(ans == [r['prior']]) if ans else None,
                         aj5_certified_calls=sum(t['result'] == 'certified' for t in aj5_calls), aj5_routes=sorted({t['route'] for t in aj5_calls if t['route']}),
                         aj5_rounds_certified=sorted({t['round'] for t in aj5_calls if t['result'] == 'certified'}),
                         x253_certified_arms=sorted(a for a, t in r['x253'].items() if t['result'] == 'certified'),
                         source=dict(status='matching bytes' if tracked else 'reference alone', tracked_bytes=tracked,
                                     mention_files=len(sc['mention_files']), h22_04_status=sc['status'],
                                     bound_at_execution_equal=bound == {h}),
                         checker_output=dict(aj5_replay_strings=dict(rep), x253_replay_strings=dict(x_rep),
                                             checker_cpu=sum(t.get('checker_cpu') is not None for t in aj5_calls),
                                             witness_retained=any(c['witness_role']['present_now'] for c in calls) or bool(sc['witnesses']),
                                             witness_note=sorted({c['witness_role']['note'] for c in calls}))))
    rep = [x for x in recs if x['group'] != 'neither']
    nei = [x for x in recs if x['group'] == 'neither']

    def tab(sel):
        return dict(n=len(sel), by_family=dict(sorted(Counter(x['family'] for x in sel).items())),
                    by_prior=dict(Counter(x['prior'] for x in sel)),
                    by_provenance=dict(Counter(x['label_provenance'] for x in sel)),
                    agrees_with_prior=dict(Counter(str(x['aj5_agrees_with_prior']) for x in sel)),
                    source=dict(Counter(x['source']['status'] for x in sel)),
                    source_matching=[(x['id'], x['source']['tracked_bytes']) for x in sel if x['source']['status'] == 'matching bytes'],
                    bound_at_execution_equal=sum(x['source']['bound_at_execution_equal'] for x in sel),
                    certified_calls=dict(Counter(x['aj5_certified_calls'] for x in sel)),
                    replay_strings=dict(sum((Counter(x['checker_output']['aj5_replay_strings']) for x in sel), Counter())),
                    x253_certified_arms=dict(Counter('+'.join(x['x253_certified_arms']) or 'none' for x in sel)),
                    checker_cpu_readings=sum(x['checker_output']['checker_cpu'] for x in sel),
                    witnesses_retained=sum(x['checker_output']['witness_retained'] for x in sel))
    by_fam = {f: dict(n=len(v), SAT=sum(x['aj5_answer'] == 'SAT' for x in v), UNSAT=sum(x['aj5_answer'] == 'UNSAT' for x in v),
                      provenance=dict(Counter(x['label_provenance'] for x in v)), agree=sum(bool(x['aj5_agrees_with_prior']) for x in v),
                      matching_bytes=sum(x['source']['status'] == 'matching bytes' for x in v))
              for f in sorted({x['family'] for x in rep}) for v in [[x for x in rep if x['family'] == f]]}
    T = tab(rep)
    establishes = []
    if T['agrees_with_prior'] == {'True': len(rep)}:
        establishes.append(f'for all {len(rep)}: AJ5 recorded the same answer as the generator label in every certified call (no disagreement anywhere)')
    establishes.append(f"the run-time source digest equals the original digest for {T['bound_at_execution_equal']}/{len(rep)} (G22-01, bound at execution)")
    establishes.append(f"each certified call recorded a replay outcome string ({T['replay_strings']}) -- the run's own report of its checker")
    cannot = [f"re-check any answer: {T['witnesses_retained']} witnesses retained (G22-01: deleted after replay; none in the H22-04 scan)",
              f"checker time: {T['checker_cpu_readings']} checker CPU readings",
              f"that the replay strings are correct: no checker log or witness to re-run",
              f"bytes for re-generation-free inspection: {T['source'].get('reference alone', 0)} of {len(rep)} have the digest as a reference alone"]
    summ = dict(population=len(recs), reported=T, by_family=by_fam, neither=tab(nei),
                neither_list=[dict(id=x['id'], family=x['family'], prior=x['prior'], provenance=x['label_provenance'],
                                   aj5_certified_calls=x['aj5_certified_calls'], x253_certified_arms=x['x253_certified_arms'],
                                   source=x['source']['status']) for x in nei],
                generator_provenance=prov, establishes=establishes, cannot_establish=cannot)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'records.json').write_text(json.dumps(dict(summary=summ, records=recs), indent=1) + '\n')
    print(json.dumps(summ, indent=1)[:9000])


if __name__ == '__main__':
    main()
