"""N23-05: the K20-22 deposit classification tested on copies, with three claims kept apart per timing row.
Inputs (read only): K20-22's own rows (k20-22-replay-cpu/run.json y2018, written by the run), E21-01's index and
k20-22-y2018.tar.gz (the run's work files and witnesses, hashed after the call). Y20-18 (D21-05) is not read: no
evidence is transferred from it.
Claims per K20-22 row:
  input      E21-01 holds exactly one cnf entry for the ID whose member bytes rehash to its digest;
  witness    the witness the row's answer requires (model.json for SAT, cert.json for UNSAT) is present, rehashes,
             is JSON, and its cnf_sha256 equals the input digest; a certificate whose 'proof' names a file requires a
             rup member that rehashes ('compatible witness');
  receipt    the row itself: the only K20-22 row for the ID, result 'certified', a replay field of the witness's kind
             ('model:ok' / 'cert:ok'), numeric cpu and checker_cpu, and its total equal to cpu + checker_cpu. The row
             names no digest, so it is tied to the files by ID only; that is stated, not repaired.
A timing counts (fit) only when all three claims hold and cpu + checker_cpu <= 10 (Decimal).
M23-05's classify (imported unchanged) runs on every copy beside this audit.
Copies (each on one ID, the others must not change): the witness member removed, the work file left (02814, the
review's case); the work file removed, the witness left; the witness's cnf_sha256 contradicted (bytes rewritten and
rehashed, so the file is intact but names another source); the K20-22 row duplicated with the same readings; and
all four on four different IDs at once.
Output: experiments/results/n23-05-k20-22-claims/claims.json.
Run from the repository root: python3 -m experiments.claude_n23_05_k20_22_claims
Written by Opus (Claude Opus 5.5) for todo.md task N23-05.
"""
from collections import Counter, defaultdict
import copy
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import tarfile

from experiments.claude_m23_05_k20_22_provenance import classify as m23_05_classify

R = Path('experiments/results')
OUT = R / 'n23-05-k20-22-claims'
LIMIT = Decimal('10')


def load():
    rows = json.loads((R / 'k20-22-replay-cpu/run.json').read_bytes())['y2018']['rows']
    idx = json.loads((R / 'e21-01-timer-deposit/index.json').read_bytes())['k20_22_y2018']
    with tarfile.open(R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz') as tf:
        blobs = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    return dict(rows=rows, idx=idx, blobs=blobs)


def member(d, f):
    if not f or f.get('sha256') not in d['blobs']:
        return None
    b = d['blobs'][f['sha256']]
    return b if sha256(b).hexdigest() == f['sha256'] else None


def claims(d):
    by_id = defaultdict(list)
    for i, r in enumerate(d['rows']):
        by_id[r['id']].append(i)
    work = defaultdict(list)
    for e in d['idx']:
        work[e['id']].append(e)
    out = []
    for i, r in enumerate(d['rows']):
        sid = r['id']
        es = work.get(sid, [])
        inputs = {f['sha256'] for e in es for f in [e['files'].get('cnf')] if member(d, f) is not None}
        cnf_entries = sum('cnf' in e['files'] for e in es)
        inp = inputs.pop() if len(inputs) == 1 and cnf_entries == 1 else None
        if inp:
            input_claim = 'present'
        elif cnf_entries == 0:
            input_claim = 'no work file'
        elif cnf_entries > 1 or inputs:
            input_claim = 'several work files'
        else:
            input_claim = 'work file bytes missing'
        role = 'model.json' if r.get('answer') else 'cert.json'
        ws = [e['files'].get(role) for e in es if role in e['files']]
        if not ws:
            witness = f'no {role}'
        elif len(ws) > 1:
            witness = f'several {role}'
        else:
            b = member(d, ws[0])
            try:
                w = json.loads(b) if b is not None else None
            except ValueError:
                w = 'unreadable'
            if b is None:
                witness = f'{role} bytes missing'
            elif not isinstance(w, dict):
                witness = f'{role} unreadable'
            elif inp is None:
                witness = f'{role} present, no input to compare'
            elif w.get('cnf_sha256') != inp:
                witness = f'{role} names another source'
            elif isinstance(w.get('proof'), str) and not any(member(d, e['files'].get('rup')) is not None for e in es):
                witness = 'proof sidecar missing'
            else:
                witness = 'compatible'
        kind = 'model:ok' if r.get('answer') else 'cert:ok'
        nums = all(isinstance(r.get(k), (int, float)) for k in ('cpu', 'checker_cpu', 'total'))
        total = Decimal(str(r['cpu'])) + Decimal(str(r['checker_cpu'])) if nums else None
        if len(by_id[sid]) > 1:
            receipt = 'ID repeated in the run'
        elif r.get('result') != 'certified':
            receipt = f"result {r.get('result')}"
        elif r.get('replay') != kind:
            receipt = f"replay {r.get('replay')}"
        elif not nums or total != Decimal(str(r['total'])):
            receipt = 'readings incomplete or inconsistent'
        else:
            receipt = 'own row, tied by ID'
        all3 = input_claim == 'present' and witness == 'compatible' and receipt == 'own row, tied by ID'
        out.append(dict(row=i, id=sid, answer='SAT' if r.get('answer') else 'UNSAT', input=input_claim, input_sha256=inp, witness=witness,
                        receipt=receipt, cpu=r.get('cpu'), checker_cpu=r.get('checker_cpu'), total=str(total) if total is not None else None,
                        under_10=total is not None and total <= LIMIT, all_claims=all3, fit=all3 and total is not None and total <= LIMIT))
    return out


def tally(rows):
    return dict(rows=len(rows), distinct_ids=len({r['id'] for r in rows}),
                input=dict(Counter(r['input'] for r in rows)), witness=dict(Counter(r['witness'] for r in rows)),
                receipt=dict(Counter(r['receipt'] for r in rows)), all_claims=sum(r['all_claims'] for r in rows),
                fit=sum(r['fit'] for r in rows), fit_by_answer=dict(Counter(r['answer'] for r in rows if r['fit'])),
                all_claims_over_10=[(r['id'], r['total']) for r in rows if r['all_claims'] and not r['under_10']])


def main():
    d = load()
    base = claims(d)
    base_m = {(r['row'], r['id']): r for r in m23_05_classify(d | dict(man=[], w6=[], y18=[]))}
    key = lambda r: (r['row'], r['id'])
    bmap = {key(r): r for r in base}
    sat = [r['id'] for r in base if r['answer'] == 'SAT' and r['fit']]
    unsat_rup = [e['id'] for e in d['idx'] if 'rup' in e['files']]
    A, B, C, D = '02814', sat[0], sat[1], unsat_rup[0]

    def drop_witness(c, sid=A):
        for e in c['idx']:
            if e['id'] == sid:
                for role in ('cert.json', 'model.json'):
                    if role in e['files']:
                        c['blobs'].pop(e['files'][role]['sha256'], None)
                        del e['files'][role]

    def drop_work(c, sid=B):
        for e in c['idx']:
            if e['id'] == sid:
                c['blobs'].pop(e['files']['cnf']['sha256'], None)
                del e['files']['cnf']

    def contradict(c, sid=C):
        for e in c['idx']:
            if e['id'] == sid:
                role = 'model.json' if 'model.json' in e['files'] else 'cert.json'
                w = json.loads(c['blobs'][e['files'][role]['sha256']])
                w['cnf_sha256'] = '0' * 64
                b = json.dumps(w).encode()
                h = sha256(b).hexdigest()
                c['blobs'][h] = b
                e['files'][role] = dict(e['files'][role], sha256=h)

    def duplicate(c, sid=D):
        c['rows'].append(copy.deepcopy(next(r for r in c['rows'] if r['id'] == sid)))

    def all_four(c):
        drop_witness(c), drop_work(c), contradict(c), duplicate(c)

    fx = []
    for name, f, targets in (('witness removed, work file left', drop_witness, [A]), ('work file removed, witness left', drop_work, [B]),
                             ("witness's cnf_sha256 contradicted (rewritten, rehashed)", contradict, [C]),
                             ('K20-22 row duplicated with the same readings', duplicate, [D]), ('all four at once', all_four, [A, B, C, D])):
        c = copy.deepcopy(d)
        f(c)
        rs = claims(c)
        ms = m23_05_classify(c | dict(man=[], w6=[], y18=[]))
        changed = sorted({r['id'] for r in rs if bmap.get(key(r)) != r})
        tgt = [dict(id=r['id'], row=r['row'], input=r['input'], witness=r['witness'], receipt=r['receipt'], fit=r['fit']) for r in rs if r['id'] in targets]
        m23 = [dict(id=m['id'], row=m['row'], cls=m['cls'], fit=m['fit']) for m in ms if m['id'] in targets]
        fx.append(dict(copy=name, targets=targets, changed_ids=changed, rows=tgt, m23_05_on_same_copy=m23, tally=tally(rs),
                       ok=changed == sorted(targets) and not any(t['fit'] for t in tgt)))
    assert all(f['ok'] for f in fx), [f for f in fx if not f['ok']]
    t = tally(base)
    recon = dict(rows=len(base), totals_equal_record=sum(1 for r, x in zip(base, d['rows']) if r['total'] is not None and Decimal(r['total']) == Decimal(str(x['total']))),
                 fits_equal_record=sum(r['fit'] == x['fits_10s'] for r, x in zip(base, d['rows'])),
                 m23_05_direct=sum(m['cls'] == 'direct' for m in base_m.values()), m23_05_fit=sum(m['fit'] for m in base_m.values()),
                 m23_05_fit_equals_claims_fit=all(base_m[key(r)]['fit'] == r['fit'] for r in base))
    summ = dict(tally=t, reconciliation=recon, fixtures_ok=sum(f['ok'] for f in fx), fixtures=len(fx),
                named={sid: next(dict(input=r['input'], witness=r['witness'], receipt=r['receipt'], total=r['total'], fit=r['fit']) for r in base if r['id'] == sid)
                       for sid in ('01257', '02780', '02814')})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'claims.json').write_text(json.dumps(dict(summary=summ, copies=fx, rows=base), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for f in fx:
        print(f['ok'], f['copy'], f['changed_ids'], f['rows'], f['m23_05_on_same_copy'])


if __name__ == '__main__':
    main()
