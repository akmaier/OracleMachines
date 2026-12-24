"""R24-05: do records outside the original eight logs identify originals of the 312-input ledger through a full witness
digest written by the execution that produced the witness?
Inputs (read only): L22-04's 312-input selection; I22-05's refs for those inputs (run, call, roles, deposits); named
execution records and the code that wrote them (listed below, each by exact path; snippets asserted at the commit that
first added the record); named later records; the deposits named by the refs (N23-01's Store) for certificates whose
proof role is absent.
  types      every reference outside the eight by witness type: model (direct model check), self-contained certificate
             (fetched: names no proof), certificate with an external proof ('rup' role), proof only (cnf + rup);
  source     whether the execution record names the reference's input by full digest;
  execution  a witness digest is execution-bound only if the record written by that execution holds it for the same
             call, the code hashes the witness the call wrote right after the call (asserted snippet), and the record
             and that code were first committed together;
  later      every other record that holds these witness digests, with the reason it is a copy or a later
             measurement (deposit, bundle, audit, replication, post-run inventory);
  eight      the eight original logs scanned the same way, as the reference point.
No solver, producer or checker is run.
Output: experiments/results/r24-05-witness-logs/witness_logs.json
Run from the repository root: python3 -m experiments.claude_r24_05_witness_logs
Written by Opus (Claude Opus 5.5) for todo.md task R24-05.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from experiments import claude_n23_01_digest_validation as valid

R = Path('experiments/results')
OUT = Path('experiments/results/r24-05-witness-logs')
EIGHT = {'D17-01': 'd17-01-ag1-repeats/runs.jsonl', 'D17-02': 'd17-02-budget/runs.jsonl', 'S19-02': 's19-02-quiet/runs.jsonl',
         'R19-02': 'r19-02-low-load/runs.jsonl', 'K20-20': 'k20-20-exit-records/runs.jsonl',
         'K20-21': 'k20-21-r1908-fresh/run.json', 'K20-22': 'k20-22-replay-cpu/run.json', 'T19-15': 't19-15-23/run.json'}
# run outside the eight -> the record its execution wrote
PRODUCER = {
    'Y20-18': 'y20-18-c7-union/run.json', 'K20-13': 'k20-13-base-gate/run.json',
    'R19-01': 'r19-01-pebbling-low-load/run.json', 'Z20-23/W20-11': 'z20-23-quiet-batch/run.json',
    'S19-07': 's19-07-wphp-sat/run.json', 'T19-24-S19-07': 't19-24-quiet/s19-07/run.json',
    'T19-24-R19-08': 't19-24-quiet/r19-08/eval.jsonl', 'AJ11': 'aj11-quiet-remainder/run.json',
    # Codex reviews that executed calls themselves
    'cnf-opus-dec16-review': 'cnf-opus-dec16-review/review.json',          # cold runs (check.py replay_ripple)
    'cnf-opus-dec16-noon': 'cnf-opus-dec16-noon/paired.jsonl',             # paired runs; proofs: proof-audit.jsonl
    # witnesses found later in scratch copies (G22-11 'X253 older witness'): the same bytes as dec16-noon's
    'd1711': 'cnf-opus-dec16-noon/paired.jsonl', 'd17p11': 'cnf-opus-dec16-noon/proof-audit.jsonl',
    'g22-11-aj5-replication': 'cnf-opus-dec16-noon/paired.jsonl',
}
# execution records that hash a witness right after the call, keyed by the I22-05 call name
EXEC = {
    'cnf-opus-dec16-review': dict(
        record='cnf-opus-dec16-review/review.json', code='cnf-opus-dec16-review/check.py',
        snippets=["trial = runner.call_full(panel.ARMS[arm], path, 'None', work, name)",
                  "result['arms'][arm].update(replay=replay, artifact_sha256=sha256(artifact.read_bytes()).hexdigest())"],
        pairs=lambda o: {(c['sha256'], v['artifact_sha256']): f"{c['id']} {a}"
                         for c in o['cold_runs'] for a, v in c['arms'].items() if 'artifact_sha256' in v},
        sources=lambda o: {c['sha256'] for c in o['cold_runs']}),
    'cnf-opus-dec16-noon': dict(
        record='cnf-opus-dec16-noon/proof-audit.jsonl', code='cnf-opus-dec16-noon/random_proofs.py',
        snippets=["verdict, lines = cdcl(clauses, collections.Counter())",
                  "(dest / (sid+'.rup.gz')).write_bytes(gzip.compress(proof,mtime=0))",
                  "return dict(id=sid, sha256=digest, proof_sha256=hashlib.sha256(proof).hexdigest(), lines=len(lines),"],
        pairs=lambda o: {(r['sha256'], r['proof_sha256']): r['id'] for r in o},
        sources=lambda o: {r['sha256'] for r in o}),
}
LATER = {
    'e21-01-timer-deposit/index.json': 'deposit index (E21-01): binding "digest first measured after the call" except K20-21\'s logged witnesses',
    'g22-04-k2013-retention/manifest.json': 'digest-only bundle built from K20-13\'s scratch files on December 22 (G22-04)',
    'g22-02-unlinked-successes/manifest.json': 'digest-only bundle built from AJ11 / Z20-23 scratch files on December 22 (G22-02)',
    'g22-11-aj5-replication/run.json': 'G22-11 searched SCRATCH and experiments/results for witness files after the fact',
    'g22-11-aj5-replication/deposit.json': 'G22-11 deposit of the four bundles it found',
    'd17-p11-ac1/summary.json': 'D17-P11 audit of saved AC1 / dec16-noon proofs (December 19)',
    'cnf-opus-dec16-noon/paired-receipts.json': 'post-run inventory: verify_pairs.py re-reads the saved artifacts after the paired run and hashes them',
}
LATER_SNIPPETS = {'cnf-opus-dec16-noon/paired-receipts.json': ('cnf-opus-dec16-noon/verify_pairs.py',
                  "inventory.append(dict(tag=tag,sha256=r['sha256'],evidence=sha256(art.read_bytes()).hexdigest(),checked=checked))")}
WROLES = ('model.json', 'cert.json', 'rup')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def first_commit(p):
    h, t = git('log', '--diff-filter=A', '--format=%h|%cI', '--', str(R / p)).strip().splitlines()[-1].split('|')
    return dict(commit=h, committed=t)


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)


def digests(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from digests(k)
            yield from digests(v)
    elif isinstance(o, list):
        for v in o:
            yield from digests(v)
    elif isinstance(o, str):
        yield from re.findall(r'[0-9a-f]{64}', o)


def wtype(src, x, store):
    roles = x['roles']
    if 'model.json' in roles:
        return 'model (direct model check)'
    if 'cert.json' in roles and 'rup' in roles:
        return 'certificate + external proof'
    if 'cert.json' in roles:
        body = store.get(x['deposits']['cert.json'][-1])
        assert body is not None and sha256(body).hexdigest() == roles['cert.json']
        c = json.loads(body)
        assert c['cnf_sha256'] == src
        if not isinstance(c.get('proof'), str):      # no proof, or the proof inline (e.g. oracle-cert-13 extended_rup)
            return 'self-contained certificate'
        return 'certificate naming an undeposited proof'
    if 'rup' in roles:
        return 'proof only (external proof, no certificate)'
    return 'no witness role'


def main():
    sel = {r['source']: r for r in load('l22-04-selection-reconcile/selection.json')['rows']}
    assert len(sel) == 312
    refs = defaultdict(list)
    for r in load('i22-05-aggregate-index/index.json')['rows']:
        if r['source'] in sel:
            for x in r['refs']:
                refs[x['run']].append((r['source'], x))
    outside = {k: v for k, v in refs.items() if k not in EIGHT}
    assert set(outside) == set(PRODUCER), sorted(set(outside) ^ set(PRODUCER))
    store = valid.Store()
    # execution records with a witness digest written right after the call
    bound, exec_info = {}, {}       # (source, witness digest) -> (run, call) written by that execution
    for run, e in EXEC.items():
        fc_rec, fc_code = first_commit(e['record']), first_commit(e['code'])
        code = git('show', f"{fc_code['commit']}:{R}/{e['code']}")
        assert all(s in code for s in e['snippets']), run
        assert fc_rec['commit'] == fc_code['commit']
        o = load(e['record'])
        pairs = e['pairs'](o)
        bound.update({k: (run, v) for k, v in pairs.items()})
        exec_info[run] = dict(record=f"{R}/{e['record']}", code=f"{R}/{e['code']}", first_commit=fc_rec,
                              snippets=e['snippets'], sources_named=len(e['sources'](o)), witness_digests=len(pairs))
    runs = {}
    for run, xs in sorted(outside.items()):
        prod = PRODUCER[run]
        pd = set(digests(load(prod)))
        rows = []
        for src, x in xs:
            t = wtype(src, x, store)
            wd = {r: x['roles'][r] for r in WROLES if r in x['roles']}
            by = {r: bound[(src, d)] for r, d in wd.items() if (src, d) in bound}
            # outside the EXEC records no producing log holds a witness digest of its own reference
            assert not any(d in pd for d in wd.values()) or by, (run, x['call'])
            rows.append(dict(source=src, call=x['call'], type=t, status=x['status'], evidence=x['evidence'],
                             source_digest_in_execution_record=src in pd or any(src == k[0] for k in bound),
                             bound_roles={r: dict(execution=v[0], call=v[1]) for r, v in by.items()},
                             unbound_roles=sorted(set(wd) - set(by))))
        runs[run] = dict(execution_record=f'{R}/{prod}', references=len(rows), inputs=len({r['source'] for r in rows}),
                         by_type=dict(Counter(r['type'] for r in rows)),
                         bound=dict(Counter(f"{r['type']}: {'+'.join(sorted(r['bound_roles']))} bound, "
                                            f"{'+'.join(r['unbound_roles']) or 'nothing'} not"
                                            for r in rows if r['bound_roles'])),
                         unbound=sum(not r['bound_roles'] for r in rows), rows=rows)
    # the eight, as reference point
    eight = {}
    for run, p in EIGHT.items():
        mine = {x['roles'][r] for _, x in refs.get(run, []) for r in WROLES if r in x['roles']}
        eight[run] = dict(own_witness_digests=len(mine), in_log=len(mine & set(digests(load(p)))))
    assert {k for k, v in eight.items() if v['in_log']} == {'K20-21'}
    # later records holding these witness digests
    allw = {x['roles'][r]: run for run, xs in outside.items() for _, x in xs for r in WROLES if r in x['roles']}
    later = {}
    for p, why in LATER.items():
        if p in LATER_SNIPPETS:
            f, s = LATER_SNIPPETS[p]
            assert s in (R / f).read_text()
        hits = [d for d in set(digests(load(p))) if d in allw]
        later[p] = dict(reason=why, first_commit=first_commit(p), witness_digests=len(hits),
                        runs=sorted({allw[d] for d in hits}))
    bound_refs = [(run, r) for run, v in runs.items() for r in v['rows'] if r['bound_roles']]
    summary = dict(
        ledger_inputs=312, runs_outside_eight=len(outside), references_outside_eight=sum(v['references'] for v in runs.values()),
        inputs_outside_eight=len({r['source'] for v in runs.values() for r in v['rows']}),
        by_type=dict(Counter(r['type'] for v in runs.values() for r in v['rows'])),
        execution_bound=dict(references=len(bound_refs), inputs=len({r['source'] for _, r in bound_refs}),
                             by_run={run: v['bound'] for run, v in runs.items() if v['bound']}),
        execution_records=exec_info,
        unbound_by_run={run: v['unbound'] for run, v in runs.items()},
        eight_logs=eight, later=later)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'witness_logs.json').write_text(json.dumps(dict(summary=summary, runs=runs), indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('later', 'execution_records')}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
