"""H22-10: K20-13 panel and control membership for the 41 completed (certified, witness-retained) records; records only.
Per record (G22-04's manifest, the deposited bytes): the original source file (full sha256) and how its identity is
anchored -- panel: K20-13's manifest.json (written before the run, 24 sources); control: AK6's sources as K20-13 wrote
them (no K20-13 manifest; compared with AH4's manifest digests); the role set (roles and full digests, cnf included);
F21-11's prior record (16-hex witness prefixes, source digest) and agreement; K20-13's own receipt (panel rows: result,
route, worker CPU, replay; controls: the gate event's CPU, no replay field).
Membership: 24 panel sources (12 plain + 12 blinded) and 5 controls (5 of AK6's 29 gate controls certified); which panel
sources were certified in both arms (and whether the two arms' certificates are byte-identical); missing timings listed
per record (no checker CPU in any K20-13 receipt; controls carry no replay at all). K20-14 is kept separate: its
receipts only, no witnesses (F21-11), and it enters no count here.
Output: experiments/results/h22-10-k2013-membership/membership.json.
Run from the repository root: python3 -m experiments.claude_h22_10_k2013_membership
Written by Opus (Claude Opus 5.5) for todo.md task H22-10.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'h22-10-k2013-membership'


def js(p):
    return json.loads((R / p).read_text())


def main():
    g04 = js('g22-04-k2013-retention/manifest.json')['calls']
    man = {m['tag']: m for m in js('k20-13-base-gate/manifest.json')}
    run = js('k20-13-base-gate/run.json')
    rows = {r['tag']: r for r in run['rows']}
    ctl = {'ak6_' + c['name']: c for c in run['controls']}
    f11 = {(r['source_tag'], r['arm']): r for r in js('f21-11-panel-provenance/run.json')['k20_13']}
    ah4 = {m['sha256']: m for m in js('ah4-mycielski/manifest.json')}
    assert len(g04) == 41
    recs = []
    for c in g04:
        tag, arm = c['source_tag'], c['arm']
        src = c['source']['sha256']
        prior = f11[(tag, arm)]
        roles = {k: v['sha256'] for k, v in sorted(c['files'].items())}
        prefix = {k: roles[k].startswith(v) for k, v in prior['witness'].items()}
        if arm == 'gate':
            k = ctl[tag]
            kind = 'control'
            anchor = dict(k20_13_manifest=None, ah4_manifest=ah4[src]['graph'] if src in ah4 else None,
                          note='written by K20-13 from AK6.sources() during the run; no K20-13 manifest entry')
            receipt = dict(result='certified' if k['certified'] else 'declined', route=k['info'].get('attempt'), worker_cpu=k['info'].get('cpu'),
                           replay=None, checker_cpu=None)
            missing = ['replay result', 'checker CPU']
        else:
            r = rows[tag][arm]
            kind = 'panel'
            anchor = dict(k20_13_manifest=man[tag]['sha256'] == src, variant=man[tag]['variant'], graph=man[tag]['graph'])
            receipt = dict(result=r['result'], route=r['route'], worker_cpu=r['cpu'], replay=r.get('replay'), checker_cpu=r.get('checker_cpu'))
            missing = [] if r.get('checker_cpu') is not None else ['checker CPU']
        recs.append(dict(call=c['call'], kind=kind, source_tag=tag, arm=arm, source_sha256=src, anchor=anchor, roles=roles,
                         f21_11=dict(source_sha256=prior['source_sha256'], source_equal=prior['source_sha256'] == src, witness_prefix=prior['witness'],
                                     prefix_agreement=prefix, recheck=prior['recheck']),
                         receipt=receipt, missing_timing=missing))
    by_src = defaultdict(list)
    for r in recs:
        by_src[r['source_sha256']].append(r)
    panel = {h: v for h, v in by_src.items() if v[0]['kind'] == 'panel'}
    control = {h: v for h, v in by_src.items() if v[0]['kind'] == 'control'}
    both = sorted(v[0]['source_tag'] for v in panel.values() if len(v) == 2)
    same_cert = {v[0]['source_tag']: v[0]['roles']['cert.json'] == v[1]['roles']['cert.json'] for v in panel.values() if len(v) == 2}
    uncertified_panel = [t for t in man if not any(r['source_tag'] == t for r in recs)]
    summ = dict(records=len(recs), by_kind=dict(Counter(r['kind'] for r in recs)), by_arm=dict(Counter(r['arm'] for r in recs)),
                original_files=len(by_src), panel_sources=len(panel), control_sources=len(control),
                panel_by_variant=dict(Counter(v[0]['anchor']['variant'] for v in panel.values())),
                panel_by_graph=dict(Counter(v[0]['anchor']['graph'].split('(')[1].rstrip(')') for v in panel.values())),
                panel_certified_in_both_arms=len(both), panel_both_arms_ids=both,
                panel_both_arms_identical_certificate=sum(same_cert.values()),
                panel_v7k59_only=sorted(v[0]['source_tag'] for v in panel.values() if len(v) == 1),
                panel_sources_without_record=uncertified_panel,
                panel_sources_match_k20_13_manifest=sum(v[0]['anchor']['k20_13_manifest'] for v in panel.values()),
                controls=sorted(v[0]['source_tag'] for v in control.values()),
                controls_in_ah4_manifest=sum(v[0]['anchor']['ah4_manifest'] is not None for v in control.values()),
                controls_of_ak6=dict(n=run['summary']['controls']['n'], certified=run['summary']['controls']['certified']),
                f21_11_source_equal=sum(r['f21_11']['source_equal'] for r in recs),
                f21_11_prefix_agreement=sum(all(r['f21_11']['prefix_agreement'].values()) for r in recs),
                f21_11_prefixes=sum(len(r['f21_11']['prefix_agreement']) for r in recs),
                missing_timing=dict(Counter(m for r in recs for m in r['missing_timing'])),
                records_with_worker_cpu=sum(r['receipt']['worker_cpu'] is not None for r in recs),
                k20_14=dict(js('f21-11-panel-provenance/run.json')['summary']['k20_14'], kept_separate=True,
                            note='receipts only, no witnesses; not counted here'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'membership.json').write_text(json.dumps(dict(summary=summ, records=recs), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
