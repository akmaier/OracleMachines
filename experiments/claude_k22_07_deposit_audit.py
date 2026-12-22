"""K22-07: the December 13 and 14 deposits audited beyond the current index (tracked files only).
Every declaration of a checked answer in the two review deposits becomes one record (one trial: an arm on an input):
  Dec 13  x127-checked.json   per input and arm (v7, v7j): result, answer, checked {kind, witness_sha256};
          x4.jsonl            per input: the blind worker's and v7's checked {kind, witness_sha256};
          new-refutations.tar.gz  the files deposited with them (certificates and a proof);
          families.json       aggregate counts only (no per-item identity): listed as unresolvable declarations;
  Dec 14  w6-audit.json       selected_replay: per input and arm (v7, v7j, v7k) with checked_artifact_sha256 (K22-04);
          maps.json           per variant: source sha256 and the declared witness kind, without a witness digest;
          families.json / gate-cells.json  aggregate counts only.
Required files per declared role: a model or an inline certificate (capacity_hall, oracle-cert-4) needs the source and the
witness; a 'rup' certificate needs the source, the certificate and the proof beside it. Every tracked file is scanned once
(J22-09's scanner, unchanged, any container, split gzip files joined) for the content sha256 of every declared source
and witness digest. A declaration is resolved only when every required file exists with the declared content digest
(and a rup proof resolves uniquely beside its certificate); otherwise it stays unresolved, with what is missing.
Prior overlap: each source against I22-05's index, J22-07's typed locations and K22-04; each witness against J22-07.
Controls are kept as declared (unlabelled presentations, the blind worker's declines). Different trials on identical
input bytes stay separate records and are counted.
Output: experiments/results/k22-07-deposit-audit/audit.json.
Run from the repository root: python3 -m experiments.claude_k22_07_deposit_audit      (about 30 min, 4 workers)
Written by Opus (Claude Opus 5.5) for todo.md task K22-07.
"""
from collections import Counter
from hashlib import sha256
import json
from multiprocessing import Pool
from pathlib import Path
import re
import subprocess
import tarfile

import experiments.claude_j22_09_negative_scope as J9
from experiments.claude_k22_06_miss_inventory import scan_joined

R = Path('experiments/results')
D13, D14 = R / 'cnf-opus-dec13-review', R / 'cnf-opus-dec14-review'
OUT = R / 'k22-07-deposit-audit'


def declarations():
    recs = []
    for r in json.loads((D13 / 'x127-checked.json').read_bytes()):
        for arm in ('v7', 'v7j'):
            ev = r[arm]
            recs.append(dict(deposit='Dec 13', file=str(D13 / 'x127-checked.json'), id=r['id'], arm=arm, source=r['sha256'],
                             truth=r['truth'], result=ev['result'], answer=ev.get('answer'),
                             kind=(ev.get('checked') or {}).get('kind'), witness=(ev.get('checked') or {}).get('witness_sha256'),
                             control='unlabelled presentation' if r['truth'] is None else None))
    for r in map(json.loads, (D13 / 'x4.jsonl').read_text().splitlines()):
        for arm, res, chk in (('blind', r['blind'], r.get('blind_check')), ('v7', r['v7']['result'], r.get('v7_check'))):
            recs.append(dict(deposit='Dec 13', file=str(D13 / 'x4.jsonl'), id=r['id'], arm=arm, source=r['sha256'], truth=r['truth'],
                             result=res, answer=(r['v7'].get('answer') if arm == 'v7' else (False if res == 'certified' else None)),
                             kind=(chk or {}).get('kind'), witness=(chk or {}).get('witness_sha256'),
                             control='blind worker decline' if arm == 'blind' and res == 'declined' else None))
    for r in json.loads((D14 / 'w6-audit.json').read_bytes())['selected_replay']:
        for arm in ('v7', 'v7j', 'v7k'):
            t = r[arm]
            recs.append(dict(deposit='Dec 14', file=str(D14 / 'w6-audit.json'), id=r['id'], arm=arm, source=r['sha256'], truth=r['truth'],
                             result=t['result'], answer=t.get('answer'),
                             kind=None if t['result'] != 'certified' else ('model' if r['truth'] else 'certificate'),
                             witness=t.get('checked_artifact_sha256'), control=None))
    for i, r in enumerate(json.loads((D14 / 'maps.json').read_bytes())):
        recs.append(dict(deposit='Dec 14', file=str(D14 / 'maps.json'), id=f"maps[{i}] {r.get('variant')} r{r.get('r')} s{r.get('seed')} {r.get('condition')}",
                         arm=None, source=r['sha256'], truth=None, result='declared checked', answer=None,
                         kind=r.get('witness'), witness=None, control=None))
    return recs


def required(rec):
    if rec['result'] not in ('certified', 'declared checked'):
        return []
    roles = ['source', 'witness']
    if rec['kind'] == 'rup':
        roles.append('proof')
    return roles


def main(workers=4):
    recs = declarations()
    want = {r['source'] for r in recs} | {r['witness'] for r in recs if r['witness']}
    tracked = [p for p in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0') if p]
    split = {}
    for p in tracked:
        m = re.fullmatch(r'(.*)\.part-(\d{4})', p)
        if m:
            split.setdefault(m.group(1), []).append(p)
    singles = [p for p in tracked if not re.fullmatch(r'.*\.part-\d{4}', p) and 'k22-07-deposit-audit' not in p]
    with Pool(workers, initializer=J9.init, initargs=(sorted(want),)) as pool:
        res = pool.map(J9.scan_file, singles, chunksize=32)
        res += pool.map(scan_joined, sorted((b, sorted(ps)) for b, ps in split.items()))
    loc = {}
    for r in res:
        for s in r['source_bytes']:
            loc.setdefault(s['digest'], []).append(s['where'])
    # rup proofs beside their certificate (the only rup declarations are in new-refutations.tar.gz)
    proofs = {}
    with tarfile.open(D13 / 'new-refutations.tar.gz') as tf:
        members = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    for name, b in members.items():
        if name.endswith('.cert.json'):
            c = json.loads(b)
            if c.get('proof'):
                cands = [n for n in members if n == c['proof']]
                proofs[sha256(b).hexdigest()] = dict(proof=c['proof'], resolved=len(cands) == 1,
                                                     proof_sha256=sha256(members[cands[0]]).hexdigest() if len(cands) == 1 else None)
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())
    i05_src = {r['source']: r['stage'] for r in i05['rows']}
    j07 = {x['digest'] for x in json.loads((R / 'j22-07-typed-locations/locations.json').read_bytes())}
    k04 = {t['original_sha256'] for t in json.loads((R / 'k22-04-dec14-index/index.json').read_bytes())['trials']}
    for r in recs:
        need = required(r)
        have = dict(source=loc.get(r['source'], []), witness=loc.get(r['witness'], []) if r['witness'] else [])
        missing = [x for x in need if x in ('source', 'witness') and not have[x]]
        if r['witness'] is None and 'witness' in need:
            missing.append('witness digest not declared')
        if 'proof' in need:
            pr = proofs.get(r['witness'])
            r['proof'] = pr
            if not (pr and pr['resolved']):
                missing.append('proof')
        r.update(required=need, source_locations=have['source'], witness_locations=have['witness'], missing=missing,
                 status='no declaration' if not need else 'resolved' if not missing else 'unresolved',
                 source_in_i22_05=i05_src.get(r['source']), source_in_j22_07=r['source'] in j07, source_in_k22_04=r['source'] in k04,
                 witness_in_j22_07=bool(r['witness']) and r['witness'] in j07)
    by_src = Counter(r['source'] for r in recs if r['status'] != 'no declaration')
    for r in recs:
        r['trials_on_same_bytes'] = by_src[r['source']]
    wit_trials = Counter(r['witness'] for r in recs if r['witness'])
    decl = [r for r in recs if r['status'] != 'no declaration']
    summ = dict(
        records=len(recs), declarations=len(decl),
        by_file={f: dict(Counter(r['status'] for r in recs if r['file'] == f)) for f in sorted({r['file'] for r in recs})},
        resolved=sum(r['status'] == 'resolved' for r in decl), unresolved=sum(r['status'] == 'unresolved' for r in decl),
        missing=dict(Counter(m for r in decl for m in r['missing'])),
        unresolved_by_file=dict(Counter(r['file'] for r in decl if r['status'] == 'unresolved')),
        kinds=dict(Counter(f"{r['kind']}" for r in decl)),
        distinct_sources_declared=len({r['source'] for r in decl}), distinct_witnesses_declared=len({r['witness'] for r in decl if r['witness']}),
        sources_tracked=len({r['source'] for r in decl if r['source_locations']}),
        witnesses_tracked=len({r['witness'] for r in decl if r['witness_locations']}),
        rup_proofs=proofs,
        prior_overlap=dict(sources_in_i22_05=len({r['source'] for r in decl if r['source_in_i22_05'] is not None}),
                           sources_credited_in_i22_05=len({r['source'] for r in decl if isinstance(r['source_in_i22_05'], int)}),
                           sources_in_j22_07=len({r['source'] for r in decl if r['source_in_j22_07']}),
                           sources_in_k22_04=len({r['source'] for r in decl if r['source_in_k22_04']}),
                           witnesses_in_j22_07=len({r['witness'] for r in decl if r['witness_in_j22_07']})),
        controls=dict(Counter(r['control'] for r in recs if r['control'])),
        controls_with_declaration=dict(Counter(f"{r['control']}: {r['status']}" for r in recs if r['control'])),
        sources_with_several_trials=sum(1 for s, n in by_src.items() if n > 1),
        witness_digests_shared_by_several_trials=sum(1 for w, n in wit_trials.items() if n > 1),
        aggregate_only=dict(dec13_families=json.loads((D13 / 'families.json').read_bytes()),
                            dec14_gate_cells=json.loads((D14 / 'gate-cells.json').read_bytes()),
                            note='counts without per-item identities: no file can be checked against them; unresolved by construction'),
        deposit_members_new_refutations=sorted(members), files_scanned=len(singles), split_files_joined=len(split),
        unreadable=sum(len(r['unreadable']) for r in res))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'audit.json').write_text(json.dumps(dict(summary=summ, records=recs), indent=1) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k != 'rup_proofs'}, indent=1))


if __name__ == '__main__':
    main()
