"""E21-02: validate the E21-01 deposit from a fresh checkout (tracked files only).
Each bundle passes D21-14's header-first check against the index; members are extracted in memory into a temporary
directory. Per record: source bytes = original digest; witness cnf_sha256 = original digest (models / certificates);
for K20-21 the witness = its execution-time witness_sha256; the witness (with sidecar) checked by the recorded checker
kind -- verifier v11 for certificates, verify_model for models, separate process -- and compared with the recorded replay
verdict. Counts by trial (K20-22 y2018, K20-21), verdict (SAT / UNSAT), run (K20-21's rounds) and hash.
02780: two records exist and must stay distinct -- Y20-18 (D21-05 index): timeout, no file; K20-22 y2018 (E21-01):
certified, certificate a5b4f0a7.... The test asserts the Y20-18 record has no file in either deposit, that the K20-22
certificate's digest is not referenced by the Y20-18 index, and that no timeout record in any of the three indexes is
given a witness.
Run from the repository root of a fresh checkout: python3 -m experiments.claude_e21_02_timer_validate
Written by Opus (Claude Opus 5.5) for todo.md task E21-02.
"""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
DEP = R / 'e21-01-timer-deposit'
OUT = R / 'e21-02-timer-validate'
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def check(d, tag, kind):
    if kind == 'cert':
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')], capture_output=True, text=True)
    else:
        pr = subprocess.run([sys.executable, '-c', MODEL, str(d / f'{tag}.model.json')], capture_output=True, text=True)
    return f"{kind}:{'ok' if pr.returncode == 0 else 'FAIL'}"


def main():
    import experiments.claude_d21_14_deposit_portability as D14
    idx = json.loads((DEP / 'index.json').read_text())
    res = {}
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for name, key, idf in (('k20-22-y2018', 'k20_22_y2018', 'id'), ('k20-21', 'k20_21', 'tag')):
            recs = idx[key]
            blob = (DEP / f'{name}.tar.gz').read_bytes()
            exp = {f['sha256']: f['size'] for e in recs for f in e['files'].values()}
            ok, why = D14.check(blob, exp, idx['summary'][name]['bundle']['sha256'])
            assert ok, why
            with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:
                objs = {m.name: tf.extractfile(m).read() for m in tf.getmembers()}
            cnt, rows = Counter(), []
            for e in recs:
                t = e[idf]
                kind = 'model' if 'model.json' in e['files'] else 'cert' if 'cert.json' in e['files'] else None
                d = work / f'{name}_{t}'
                d.mkdir()
                for role, f in e['files'].items():
                    (d / f'{t}.{role}').write_bytes(objs[f['sha256']])
                src_ok = e['files'].get('cnf', {}).get('sha256') == e['original_sha256'] and sha256((d / f'{t}.cnf').read_bytes()).hexdigest() == e['original_sha256']
                wit = json.loads((d / f'{t}.{kind}.json').read_bytes()) if kind else {}
                wit_cnf = wit.get('cnf_sha256') == e['original_sha256']
                wit_exec = None if 'recorded_witness_sha256' not in e else e['files'][f'{kind}.json']['sha256'] == e['recorded_witness_sha256']
                v = check(d, t, kind) if kind else None
                verdict = 'SAT' if kind == 'model' else 'UNSAT'
                agree = src_ok and wit_cnf and v == e['recorded_replay'] and wit_exec is not False
                cnt[(verdict, 'agree' if agree else 'DISAGREE')] += 1
                rows.append(dict(record=t, run=e.get('run'), verdict=verdict, source_original=src_ok, witness_cnf_original=wit_cnf,
                                 witness_execution_digest=wit_exec, check_now=v, recorded=e['recorded_replay'], agree=agree,
                                 witness_sha256=e['files'][f'{kind}.json']['sha256'] if kind else None))
            by_run = Counter((r['run'], r['agree']) for r in rows if r['run'] is not None)
            res[name] = dict(records=len(rows), agree=sum(r['agree'] for r in rows), by_verdict={f'{a}/{b}': n for (a, b), n in sorted(cnt.items())},
                             by_run={f'run {a}': n for (a, ok_), n in sorted(by_run.items()) if ok_} or None,
                             distinct_witness_hashes=len({r['witness_sha256'] for r in rows}), distinct_sources=len({e['original_sha256'] for e in recs}),
                             execution_digest_matches=sum(r['witness_execution_digest'] is True for r in rows) if name == 'k20-21' else 'not recorded',
                             disagreements=[r for r in rows if not r['agree']], rows=rows)
    # 02780: two distinct records
    y18 = json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())
    y = next(e for e in y18['ids'] if e['id'] == '02780')
    k = next(e for e in idx['k20_22_y2018'] if e['id'] == '02780')
    y18_digests = {f['sha256'] for e in y18['ids'] for f in e['files'].values()}
    t02780 = dict(y20_18=dict(result=y['recorded_result'], files=y['files'], unavailable=y['unavailable']),
                  k20_22=dict(result=k['recorded_result'], replay=k['recorded_replay'], certificate=k['files']['cert.json']['sha256']),
                  y20_18_has_no_file=not y['files'], k20_22_certificate_not_in_y20_18_index=k['files']['cert.json']['sha256'] not in y18_digests,
                  k20_22_check_now=next(r['check_now'] for r in res['k20-22-y2018']['rows'] if r['record'] == '02780'))
    t02780['distinct'] = t02780['y20_18_has_no_file'] and t02780['k20_22_certificate_not_in_y20_18_index'] and y['recorded_result'] == 'timeout' and k['recorded_result'] == 'certified'
    timeouts_with_witness = [e['id'] for e in y18['ids'] if e['recorded_result'] != 'certified' and e['files']] + \
                            [e.get('id') or e.get('tag') for k_ in ('k20_22_y2018', 'k20_21') for e in idx[k_] if e['recorded_result'] != 'certified' and e['files']]
    out = dict(trials={n: {a: b for a, b in v.items() if a != 'rows'} for n, v in res.items()}, record_02780=t02780,
               timeout_records_with_a_witness=timeouts_with_witness, rows={n: v['rows'] for n, v in res.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k_: v for k_, v in out.items() if k_ != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
