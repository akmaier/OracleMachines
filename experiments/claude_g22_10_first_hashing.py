"""G22-10: first hashing versus checking, traced for the first qualifying trial of each of the 16 original files with a
serial combined fit (F21-10 / the midnight review: 9 SAT + 7 UNSAT; 12 in W6 from D20, 4 K20-21 controls).
Qualifying trial: a success whose worker CPU and checker CPU come from the same receipt with a serial timer and sum to
<= 10.0 s (D20: F21-01's timing join, reading 'number' and fit; K20-21: its run.json, cpu + checker_cpu, as F21-10).
K20-22's threaded readings are excluded (exposed timer). 'First' = the first qualifying trial in F21-04's per-original
trial order (deposit order D20, K20-21; within a run, the recorded order).
Per original, for that trial: the receipt (run, call, worker / checker / total CPU, recorded replay); the source identity
(original digest; how it was bound before the call -- W6 manifest bytes_sha256 for W6 sources, K20-21's manifest for its
controls -- and whether the deposited / archived cnf bytes equal it); every witness and sidecar role with its full digest
and WHEN it was first hashed (F21-04's / E21-01's recorded binding: 'witnessed at execution' vs 'first measured after the
call'); whether the bytes are in a tracked archive.
Flags kept separate: missing execution-time binding (a witness or sidecar digest first measured after the call) and
missing timing (no checker CPU in the receipt -- none here by construction, checked).
Output: experiments/results/g22-10-first-hashing/run.json.
Run from the repository root: python3 -m experiments.claude_g22_10_first_hashing
Written by Opus (Claude Opus 5.5) for todo.md task G22-10.
"""
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'g22-10-first-hashing'


def main():
    inv = json.loads((R / 'f21-04-original-inventory/inventory.json').read_text())['originals']
    tj = {(r['run'], r['call']): r for r in json.loads((R / 'f21-01-timing-join/run.json').read_text())['rows']}
    k21 = {f"{r['name']}_{r['run']}": r for r in json.loads((R / 'k20-21-r1908-fresh/run.json').read_text())['rows']}
    e01 = {e['tag']: e for e in json.loads((R / 'e21-01-timer-deposit/index.json').read_text())['k20_21']}
    w6 = {json.loads(l)['bytes_sha256']: json.loads(l)['id'] for l in open(R / 'aa1-w6-transfer/run.jsonl')}
    idx = {(u['run'], u['tag']): u for u in json.loads((R / 'd20-05-replay-index/index.json').read_text())['units']}
    arch = set()
    for p in subprocess.run(['git', 'ls-files', 'experiments/results'], capture_output=True, text=True).stdout.split():
        if p.endswith('.tar.gz'):
            try:
                with tarfile.open(p) as tf:
                    arch |= {m.name for m in tf.getmembers() if len(m.name) == 64}
            except Exception:
                pass
    arch |= set(json.loads((R / 'cnf-opus-dec21-review/replayed.json').read_text())['locations'])

    def timing(t):
        if t['deposit'] == 'D20':
            j = tj.get((t['run'], t['call']))
            if j and j.get('reading') == 'number':
                return dict(worker=j['worker_cpu'], checker=j['checker_cpu'], total=round(j['worker_cpu'] + j['checker_cpu'], 3), fit=bool(j['fit']), timer='serial (D20 receipt)')
        if t['deposit'] == 'K20-21':
            j = k21.get(t['call'])
            if j and j.get('checker_cpu') is not None:
                tot = round(j['cpu'] + j['checker_cpu'], 3)
                return dict(worker=j['cpu'], checker=j['checker_cpu'], total=tot, fit=tot <= 10.0, timer='serial (K20-21)')
        return None
    rows = []
    for o in inv:
        q = [(t, timing(t)) for t in o['trials'] if t['status'] == 'success' and t['deposit'] in ('D20', 'K20-21')]
        q = [(t, tm) for t, tm in q if tm and tm['fit']]
        if not q:
            continue
        t, tm = q[0]
        wit = {}
        for role, w in (t.get('witnesses') or {}).items():
            fm = w.get('first_measured', '')
            if t['deposit'] == 'K20-21':
                fm = e01.get(t['call'], {}).get('files', {}).get(role, {}).get('binding', fm)
            wit[role] = dict(sha256=w['sha256'], first_hashed=fm, at_execution='execution' in fm and 'after' not in fm, archived=w['sha256'] in arch)
        src_files = (idx.get((t['run'], t['call'])) or {}).get('files', {}) if t['deposit'] == 'D20' else e01.get(t['call'], {}).get('files', {})
        cnf = src_files.get('cnf', {}).get('sha256') or ((idx.get((t['run'], t['call'])) or {}).get('source_tracked') or {}).get('sha256')
        if t['deposit'] == 'D20':
            src_bind = f"W6 manifest {w6[o['source']]} (bytes_sha256 fixed before the call)" if o['source'] in w6 else 'no pre-call manifest found'
        else:
            src_bind = e01.get(t['call'], {}).get('files', {}).get('cnf', {}).get('binding', 'unknown')
        rows.append(dict(source=o['source'], w6_id=o.get('w6_id'), label=t.get('label'), qualifying_trials=len(q),
                         first=dict(deposit=t['deposit'], run=t['run'], call=t['call']), receipt=tm,
                         source_identity=dict(original_sha256=o['source'], bound_before_call=src_bind, archived_cnf_sha256=cnf,
                                              archived_cnf_equals_original=cnf == o['source'], archived=o['source'] in arch),
                         witnesses=wit,
                         flags=dict(missing_execution_time_binding=sorted(r for r, w in wit.items() if not w['at_execution']),
                                    missing_timing=tm is None or tm.get('checker') is None)))
    summ = dict(originals=len(rows), by_label={l: sum(r['label'] == l for r in rows) for l in ('SAT', 'UNSAT')},
                by_first_deposit={d: sum(r['first']['deposit'] == d for r in rows) for d in ('D20', 'K20-21')},
                in_w6=sum(r['w6_id'] is not None for r in rows),
                witness_bound_at_execution=sum(not r['flags']['missing_execution_time_binding'] for r in rows),
                witness_first_hashed_after_call=sum(bool(r['flags']['missing_execution_time_binding']) for r in rows),
                missing_timing=sum(r['flags']['missing_timing'] for r in rows),
                source_bound_before_call=sum('fixed before' in r['source_identity']['bound_before_call'] for r in rows),
                archived_cnf_equals_original=sum(r['source_identity']['archived_cnf_equals_original'] for r in rows),
                all_witness_bytes_archived=sum(all(w['archived'] for w in r['witnesses'].values()) for r in rows),
                originals_with_execution_bound_trial_anywhere=None)
    # does any qualifying trial of a 'after the call' original have an execution-time binding? (K20-21 vs D20)
    summ['originals_with_execution_bound_trial_anywhere'] = sum(
        any(t['deposit'] == 'K20-21' and timing(t) and timing(t)['fit'] for t in o['trials']) for o in inv if o['source'] in {r['source'] for r in rows})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for r in rows:
        print(r['w6_id'] or r['source'][:12], r['label'], r['first']['deposit'], r['first']['run'], r['first']['call'], r['receipt']['total'],
              {k: ('exec' if w['at_execution'] else 'after') for k, w in r['witnesses'].items()}, r['source_identity']['archived_cnf_equals_original'], r['qualifying_trials'])


if __name__ == '__main__':
    main()
