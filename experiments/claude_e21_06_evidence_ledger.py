"""E21-06: one ledger row per call for the two archives -- the D20 index (90 calls) and the Y20-18 sample (200 calls).
Columns, kept separate:
  recorded_status   the receipt's result: 'success' (recorded success), 'timeout artifact' (recorded timeout that left a
                    complete witness; no credit), 'timeout, no file' (Y20-18 02780);
  files             each indexed file's role, sha256, where the exact bytes are now (tracked recovery path, D21-01 bundle,
                    D21-05 bundle) and when its digest was first measured (all: at inventory, after the call -- D20-01 /
                    D20-02 / D20-03 / D20-04 / D20-10 / D20-15 inventories; no run recorded a witness digest at execution);
  original_verifier the checker the run's own replay used (module-derived, below);
  fresh_result      today's outcome: E21-03's wrapper for D20 units, D21-06's audit for Y20-18 records;
  timing_method     worker CPU: the worker's own process_time (all runs); checker CPU: 'RUSAGE_CHILDREN around the
                    checker, serial loop' (D17-01, D17-02 and the runs through them: S19-02, R19-02) or 'not recorded'
                    (x207 replay: R19-01, S19-07, T19-24 repeats, Y20-18);
  unknowns          what the records cannot tell.
Run -> module -> original verifier: D17-01 claude_d17_01_ag1_repeats (v11 / verify_model); D17-02 claude_d17_02_budget
(v11); S19-02 claude_t19_24_quiet_reruns stage d1702 = D17-02's module (v11); R19-01 claude_r19_01_pebbling_low_load
(x207 replay, v11); R19-02 claude_r19_02_low_load (D17-01's replay, v11); S19-07 / T19-24-S19-07 claude_s19_07_wphp_sat
(x207, v11 / verify_model); T19-24-R19-08 claude_r19_08_skyscrapers9 (AQ4 evaluate, x207, v11 / verify_model); Y20-18
claude_y20_18_c7_union (AE6 harness, ThreadPoolExecutor(3), x207, v11 / verify_model).
Tests: the nine timeout artifacts stay nine distinct rows with status 'timeout artifact' and no credit although fresh =
accepted; Y20-18 02780 stays one row 'timeout, no file' with no files and fresh 'not run', distinct from K20-22's later
certified 02780 (E21-01, not part of these archives).
Run from the repository root: python3 -m experiments.claude_e21_06_evidence_ledger
Written by Opus (Claude Opus 5.5) for todo.md task E21-06.
"""
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'e21-06-evidence-ledger'
VERIFIER = {'D17-01': 'v11 / verify_model (D17-01 replay)', 'D17-02': 'v11 (D17-02 replay)', 'S19-02': 'v11 (D17-02 module via T19-24 stage d1702)',
            'R19-01': 'v11 (x207 replay)', 'R19-02': 'v11 / verify_model (D17-01 replay)', 'S19-07': 'v11 / verify_model (x207 replay)',
            'T19-24-S19-07': 'v11 / verify_model (x207 replay)', 'T19-24-R19-08': 'v11 / verify_model (AQ4 evaluate, x207)',
            'Y20-18': 'v11 / verify_model (x207 replay, AE6 harness)'}
TIMED = {'D17-01', 'D17-02', 'S19-02', 'R19-02'}
INVENTORY = {'d20-01': 'D20-01', 'd20-02': 'D20-02', 'd20-03': 'D20-03', 'd20-04': 'D20-04', 'd20-10': 'D20-10'}


def main():
    import experiments.claude_d21_02_validate as D02
    vs = D02.load_saved()
    idx = json.loads((R / 'd20-05-replay-index/index.json').read_text())
    succ = vs.recorded_successes()
    replayed = json.loads((R / 'cnf-opus-dec21-review/replayed.json').read_text())
    tracked_loc = replayed['locations']
    dep1 = {o['sha256'] for o in json.loads((R / 'd21-01-deposit/manifest.json').read_text())['objects']}
    fresh = {(r['run'], r['tag']): r['outcome'] for r in json.loads((R / 'e21-03-replay-wrapper/run.json').read_text())['rows']}
    rows = []
    for u in idx['units']:
        k = (u['run'], u['tag'])
        files = {}
        for role, f in u['files'].items():
            h = f['sha256']
            files[role] = dict(sha256=h, location=tracked_loc.get(h) or ('d21-01-deposit/objects.tar.gz' if h in dep1 else 'UNAVAILABLE'),
                               digest_first_measured=f"at inventory {INVENTORY[u['task']]} (after the call)")
        if u.get('source_tracked'):
            files['cnf'] = dict(sha256=u['source_tracked']['sha256'], location=u['source_tracked']['path'], digest_first_measured='tracked source (before the call)')
        unk = []
        if u['run'] not in TIMED:
            unk.append('checker CPU not recorded')
        unk.append('witness digest not recorded at execution')
        if k not in succ:
            unk.append('timeout: when the artifact was written relative to the deadline')
        rows.append(dict(archive='D20', run=u['run'], call=u['tag'], recorded_status='success' if k in succ else 'timeout artifact',
                         credit=k in succ, files=files, original_verifier=VERIFIER[u['run']], fresh_result=fresh[k],
                         timing_method=dict(worker='worker process_time (self-reported)',
                                            checker='RUSAGE_CHILDREN around the checker, serial loop' if u['run'] in TIMED else 'not recorded'),
                         unknowns=unk))
    y = json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())
    aud = {r['id']: r for r in json.loads((R / 'd21-06-y2018-audit/run.json').read_text())['rows']}
    for e in y['ids']:
        a = aud[e['id']]
        ok = e['recorded_result'] == 'certified'
        rows.append(dict(archive='Y20-18', run='Y20-18', call=e['id'], recorded_status='success' if ok else 'timeout, no file', credit=ok,
                         files={r: dict(sha256=f['sha256'], location='d21-05-y2018-deposit/objects.tar.gz', digest_first_measured='at inventory D20-15 (after the call)')
                                for r, f in e['files'].items()},
                         unavailable=e['unavailable'], original_verifier=VERIFIER['Y20-18'],
                         fresh_result=('accepted' if a.get('checker_accepts') else 'rejected') if ok else 'not run (no file)',
                         timing_method=dict(worker='worker process_time (self-reported); calls ran three at a time', checker='not recorded'),
                         unknowns=['checker CPU not recorded', 'witness digest not recorded at execution'] + ([] if ok else ['no artifact: nothing to replay'])))
    # tests
    ta = [r for r in rows if r['recorded_status'] == 'timeout artifact']
    t_nine = len(ta) == 9 and len({(r['run'], r['call']) for r in ta}) == 9 and all(not r['credit'] and r['fresh_result'] == 'accepted' for r in ta)
    m = [r for r in rows if r['archive'] == 'Y20-18' and r['call'] == '02780']
    t_02780 = len(m) == 1 and m[0]['recorded_status'] == 'timeout, no file' and not m[0]['files'] and not m[0]['credit'] and m[0]['fresh_result'].startswith('not run')
    k22 = json.loads((R / 'e21-01-timer-deposit/index.json').read_text())
    k02780 = next(e for e in k22['k20_22_y2018'] if e['id'] == '02780')
    t_distinct = k02780['files']['cert.json']['sha256'] not in {f['sha256'] for r in rows for f in r['files'].values()}
    summ = dict(rows=len(rows), by_archive={a: sum(r['archive'] == a for r in rows) for a in ('D20', 'Y20-18')},
                by_status={s: sum(r['recorded_status'] == s for r in rows) for s in ('success', 'timeout artifact', 'timeout, no file')},
                credited=sum(r['credit'] for r in rows), fresh={f: sum(r['fresh_result'] == f for r in rows) for f in sorted({r['fresh_result'] for r in rows})},
                files_unavailable=sum(f['location'] == 'UNAVAILABLE' for r in rows for f in r['files'].values()),
                checker_cpu_recorded=sum(r['timing_method']['checker'] != 'not recorded' for r in rows),
                tests=dict(nine_timeout_artifacts_distinct_uncredited=t_nine, y20_18_02780_single_no_file=t_02780,
                           k20_22_02780_certificate_not_in_ledger=t_distinct))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ledger.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    assert all(summ['tests'].values())


if __name__ == '__main__':
    main()
