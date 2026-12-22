"""I22-01: one evidence row for each of the 208 original X253 inputs (by full sha256), from stored records only.
Per input:
  prior     the manifest's truth label (x253-heldout13/j3/run.jsonl; None = absent) -- the manifest is read, never written,
            and its digest is checked against the committed blob before and after;
  x253      X253's own receipts per arm (v7k23, v7j): result, route, worker CPU, recorded replay ('model:ok' / 'cert:ok');
            no witness retained, so the implied answer is a recorded claim;
  aj5       AJ5's receipts by round (0, 1, 2) and arm (v7k23r2, v7k23): result, answer, recorded replay; no witness;
  bundles   every candidate in the three archives that the review replayed (cnf-opus-dec22-morning-review/checked.json:
            archive, member, format, verdict, witness and proof digests), joined with H22-04's scope.json candidate list by
            (id, archive, member) and witness digest;
  rup       the direct RUP check of the saved proof (cnf-opus-dec16-noon: proof-audit.jsonl + proof-checks.json): source
            and proof digests, positive check, SAT-subset control, bare-empty control;
  answers   every answer by origin; 'checked' = bundles + rup only (replayable evidence), 'recorded' = receipts only;
  conflict  any two answers that differ (prior vs checked, checked vs recorded, within a group).
The 50 absent labels are reconciled in a separate list: the checked answer and the evidence that carries it (manifest
untouched). Replays are not repeated here (the review's commands re-run them: verify_archives.py and check_saved.py);
'--replay' re-runs both into a temporary directory and compares the outputs byte-for-byte with the committed ones.
Output: experiments/results/i22-01-x253-table/table.json and table.csv (one line per input).
Run from the repository root: python3 -m experiments.claude_i22_01_x253_table [--replay]
Written by Opus (Claude Opus 5.5) for todo.md task I22-01.
"""
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'i22-01-x253-table'
MANIFEST = R / 'x253-heldout13/j3/run.jsonl'
REVIEW = R / 'cnf-opus-dec22-morning-review'
NOON = R / 'cnf-opus-dec16-noon'
KIND = {'model:ok': 'SAT', 'cert:ok': 'UNSAT'}


def lab(v):
    return None if v is None else 'SAT' if v else 'UNSAT'


def jl(p):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def blob_digest(p):
    raw = subprocess.run(['git', 'show', f'HEAD:{p}'], capture_output=True, check=True).stdout
    return sha256(raw).hexdigest()


def replay():
    """re-run the review's two replay commands; compare byte-for-byte with the committed outputs"""
    out = {}
    env = dict(os.environ, PYTHONPATH='.')
    with tempfile.TemporaryDirectory() as tmp:
        for name, cmd, ref in (('verify_archives', [sys.executable, str(REVIEW / 'verify_archives.py')], REVIEW / 'checked.json'),
                               ('check_saved', [sys.executable, str(NOON / 'check_saved.py')], NOON / 'proof-checks.json')):
            p = subprocess.run(cmd, capture_output=True, env=env, timeout=3600)
            (Path(tmp) / name).write_bytes(p.stdout)
            out[name] = dict(rc=p.returncode, identical=p.stdout == ref.read_bytes(), stderr=p.stderr.decode()[-200:])
    return out


def conflicts_of(prior, checked_ans, rec):
    out = []
    if len(checked_ans) > 1:
        out.append(f'checked evidence disagrees: {dict(checked_ans)}')
    if len(rec) > 1:
        out.append(f'recorded receipts disagree: {dict(rec)}')
    ca = next(iter(checked_ans)) if len(checked_ans) == 1 else None
    if prior and ca and prior != ca:
        out.append(f'prior {prior} vs checked {ca}')
    if ca and rec and set(rec) != {ca}:
        out.append(f'checked {ca} vs recorded {dict(rec)}')
    if prior and rec and set(rec) != {prior}:
        out.append(f'prior {prior} vs recorded {dict(rec)}')
    return out


def tests():
    """inert fixtures for the conflict rule: expected number of conflict entries per case"""
    C = Counter
    cases = [('agreement', ('SAT', C(SAT=2), C(SAT=6)), 0), ('absent label, checked', (None, C(UNSAT=1), C(UNSAT=3)), 0),
             ('no evidence at all', (None, C(), C()), 0), ('prior vs checked', ('SAT', C(UNSAT=1), C()), 1),
             ('bundle vs rup', (None, C(SAT=1, UNSAT=1), C()), 1), ('receipts split', ('UNSAT', C(), C(SAT=1, UNSAT=5)), 2),
             ('checked vs receipts', (None, C(SAT=1), C(UNSAT=2)), 1), ('prior vs receipts only', ('UNSAT', C(), C(SAT=6)), 1)]
    res = [dict(case=n, expected=e, found=len(conflicts_of(*a)), ok=len(conflicts_of(*a)) == e) for n, a, e in cases]
    return dict(all_ok=all(r['ok'] for r in res), cases=res)


def main():
    before = sha256(MANIFEST.read_bytes()).hexdigest()
    committed = blob_digest(MANIFEST)
    man = jl(MANIFEST)
    assert len(man) == 208 and len({r['sha256'] for r in man}) == 208 and len({r['id'] for r in man}) == 208
    by_id = {r['id']: r for r in man}
    aj5 = {}
    for r in jl(R / 'aj5-hashseed-audit/run.jsonl'):
        assert r['id'] in by_id and lab(r['truth']) == lab(by_id[r['id']]['truth'])
        for arm in ('v7k23r2', 'v7k23'):
            t = r[arm]
            aj5.setdefault(r['id'], []).append(dict(round=r['round'], arm=arm, result=t['result'], route=t.get('route'), cpu=t.get('cpu'),
                                                    answer=lab(t.get('answer')) if t['result'] == 'certified' else None,
                                                    replay=t.get('replay')))
    checked = json.loads((REVIEW / 'checked.json').read_bytes())['candidates']
    scope = {r['id']: r for r in json.loads((R / 'h22-04-x253-scope/scope.json').read_bytes())['rows']}
    s_wit = {(r['id'], *w['where']): w['sha256'] for r in scope.values() for w in r['witnesses']}
    bundles = {}
    for c in checked:
        assert c['source'] == by_id[c['id']]['sha256']
        key = (c['id'], c['archive'], c['member'])
        bundles.setdefault(c['id'], []).append(dict(archive=c['archive'], member=c['member'], format=c['format'], verdict=c['verdict'],
                                                    witness_sha256=c['witness'], proof_sha256=c['proof'],
                                                    h22_04_witness_sha256_equal=s_wit.get(key) == c['witness']))
    audit = {r['id']: r for r in jl(NOON / 'proof-audit.jsonl')}
    checks = {r['id']: r for r in json.loads((NOON / 'proof-checks.json').read_bytes())}
    assert audit.keys() == checks.keys()
    rows, csvrows = [], []
    for m in man:
        k, h = m['id'], m['sha256']
        prior = lab(m['truth'])
        x253 = {a: dict(result=m[a]['result'], route=m[a].get('route'), cpu=m[a].get('cpu'), replay=m[a].get('replay'),
                        answer=KIND.get(m[a].get('replay'))) for a in ('v7k23', 'v7j')}
        a5 = sorted(aj5.get(k, []), key=lambda t: (t['round'], t['arm']))
        assert len(a5) == 6
        bl = bundles.get(k, [])
        rup = None
        if k in audit:
            a, c = audit[k], checks[k]
            assert a['sha256'] == c['sha256']
            rup = dict(source_sha256=a['sha256'], source_is_original=a['sha256'] == h, proof_sha256=a['proof_sha256'], lines=a['lines'],
                       positive=c['positive'], sat_control_rejected=c['sat_control_rejected'], bare_empty_rejected=c['bare_empty_rejected'],
                       verdict='UNSAT' if c['positive'] else None,
                       proof_in_bundle=any(b['proof_sha256'] == a['proof_sha256'] for b in bl))
        checked_ans = Counter(b['verdict'] for b in bl) + Counter(['UNSAT'] if rup and rup['positive'] and rup['source_is_original'] else [])
        rec = Counter(t['answer'] for t in x253.values() if t['answer']) + Counter(t['answer'] for t in a5 if t['answer'])
        conflicts = conflicts_of(prior, checked_ans, rec)
        ca = next(iter(checked_ans)) if len(checked_ans) == 1 else None
        evidence = ('bundle+rup' if bl and rup else 'bundle' if bl else 'rup only' if rup else
                    'recorded receipts only' if rec else 'none')
        aj5_rep = sorted({t['answer'] for t in a5 if t['answer']})
        rows.append(dict(id=k, family=m['family'], sha256=h, prior=prior, x253=x253, aj5=a5,
                         aj5_reported=aj5_rep or None, aj5_certified_calls=sum(t['result'] == 'certified' for t in a5),
                         bundles=bl, rup=rup, checked_answer=ca, checked_evidence=dict(checked_ans), recorded_answers=dict(rec),
                         evidence=evidence, conflicts=conflicts))
        csvrows.append(dict(id=k, family=m['family'], sha256=h, prior=prior or '', checked=ca or '', evidence=evidence,
                            bundles=len(bl), bundle_archives=';'.join(sorted({Path(b['archive']).parent.name + '/' + Path(b['archive']).name for b in bl})),
                            distinct_witnesses=len({b['witness_sha256'] for b in bl}), rup=('ok' if rup and rup['positive'] else ''),
                            x253_v7k23=x253['v7k23']['answer'] or x253['v7k23']['result'], x253_v7j=x253['v7j']['answer'] or x253['v7j']['result'],
                            **{f'aj5_r{t["round"]}_{t["arm"]}': t['answer'] or t['result'] for t in a5},
                            conflicts=' | '.join(conflicts)))
    unl = [r for r in rows if r['prior'] is None]
    recon = [dict(id=r['id'], sha256=r['sha256'], family=r['family'], checked_answer=r['checked_answer'], evidence=r['evidence'],
                  carriers=[f"{Path(b['archive']).parent.name}:{b['member']} ({b['format']})" for b in r['bundles']] +
                           ([f"rup:{r['id']}.rup.gz"] if r['rup'] else []),
                  aj5_reported=r['aj5_reported'], x253_recorded={a: t['answer'] for a, t in r['x253'].items()}) for r in unl]
    after = sha256(MANIFEST.read_bytes()).hexdigest()
    cnt = lambda f: dict(sorted(Counter(f(r) for r in rows).items(), key=str))
    summ = dict(inputs=len(rows), manifest=dict(sha256=before, unchanged=before == after == committed),
                prior=cnt(lambda r: r['prior']), evidence=cnt(lambda r: r['evidence']),
                checked=cnt(lambda r: r['checked_answer']),
                bundle_inputs=sum(bool(r['bundles']) for r in rows), bundle_candidates=sum(len(r['bundles']) for r in rows),
                distinct_bundle_witnesses=len({b['witness_sha256'] for r in rows for b in r['bundles']}),
                bundle_formats=dict(Counter(b['format'] for r in rows for b in r['bundles'])),
                h22_04_witness_digest_agreement=sum(b['h22_04_witness_sha256_equal'] for r in rows for b in r['bundles']),
                rup_inputs=sum(r['rup'] is not None for r in rows), rup_only=sorted(r['id'] for r in rows if r['evidence'] == 'rup only'),
                rup_proof_in_bundle=sorted(r['id'] for r in rows if r['rup'] and r['rup']['proof_in_bundle']),
                rup_and_bundle_different_proof=sorted(r['id'] for r in rows if r['rup'] and r['bundles'] and not r['rup']['proof_in_bundle']),
                aj5_reported=sum(bool(r['aj5_reported']) for r in rows),
                aj5_vs_checked=dict(corroborated=sum(bool(r['aj5_reported'] and r['checked_answer']) for r in rows),
                                    checked_on_aj5_miss=sum(bool(not r['aj5_reported'] and r['checked_answer']) for r in rows),
                                    reported_without_checked=sum(bool(r['aj5_reported'] and not r['checked_answer']) for r in rows),
                                    neither=sum(not r['aj5_reported'] and not r['checked_answer'] for r in rows)),
                unlabelled=dict(n=len(unl), checked=dict(Counter(x['checked_answer'] for x in recon)),
                                by_evidence=dict(Counter(x['evidence'] for x in recon))),
                conflicts=sum(bool(r['conflicts']) for r in rows), conflict_rule_tests=tests()['all_ok'],
                conflict_ids=[(r['id'], r['conflicts']) for r in rows if r['conflicts']])
    out = dict(summary=summ, conflict_rule_tests=tests(), unlabelled_reconciliation=recon, rows=rows)
    if '--replay' in sys.argv:
        out['replay'] = replay()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'table.json').write_text(json.dumps(out, indent=1) + '\n')
    with open(OUT / 'table.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(csvrows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(csvrows)
    print(json.dumps(summ | ({'replay': out['replay']} if 'replay' in out else {}), indent=1))


if __name__ == '__main__':
    main()
