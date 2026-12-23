"""M23-03: a ledger of the 54 historical inputs built from the December 16 records themselves, without aggregate labels.
Records (read only; archive members read in memory, nothing extracted to disk, no checker run):
  paired   cnf-opus-dec16-noon/paired.jsonl (53 rows x arms v7k22 / v7k23: status, answer, in-run replay),
           paired-receipts.json (tag -> input digest, witness digest, checked) and paired-evidence.tar.gz (members);
  proofs   cnf-opus-dec16-noon/proof-audit.jsonl (12 AC1 proofs: input and proof digest), proof-checks.json (positive /
           control flags) and proofs/ (the tracked .cnf and .rup.gz bytes, rehashed here);
  cold     cnf-opus-dec16-review/review.json cold_runs (4 inputs x arms v7j / v7k23) and ripple-replays.tar.gz;
  AJ5      g22-11-aj5-replication/deposit.json and bundles.tar.gz (four AJ5 bundles; no December 16 call record);
  checks   cnf-opus-dec22-morning-review/checked.json (the three-archive checker's 92 accepted candidates).
Per call: input digest, arm, call status, answer, in-run replay, receipt (tag, witness digest, checked), archive member
(witness digest by rehash, the certificate's cnf_sha256 and named proof sidecar with its digest), and whether the
morning checker accepted that member. Per raw proof: input and proof digests against the tracked bytes and the
check_saved flags. Per input: every record kind that names it, the verdict each implies, and whether they agree.
Overlap, counted two ways:
  by call logs   inputs with a certified paired call (39), a cold run with a certified arm (4), a raw proof (12);
  by checks      inputs accepted by the three-archive checker (46: paired + cold + AJ5) and by the raw-proof checker (12);
both unions must be the same 54 inputs; each overlap is listed by input.
Archive members: every member of the three archives is placed (source, witness, proof sidecar) and joined to a call
receipt: certified call with a receipt, timeout call (member present, no receipt), or no December 16 call (AJ5).
Calls with no member are counted by status. The two AJ11 timeout-only originals (02498, 02902) are reported apart from
the 54, from L22-04's selection.json (their certificates were replayed there with v11).
Output: experiments/results/m23-03-historical-ledger/ledger.json.
Run from the repository root: python3 -m experiments.claude_m23_03_historical_ledger
Written by Opus (Claude Opus 5.5) for todo.md task M23-03.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile

R = Path('experiments/results')
NOON, REV, AJ5 = R / 'cnf-opus-dec16-noon', R / 'cnf-opus-dec16-review', R / 'g22-11-aj5-replication'
OUT = R / 'm23-03-historical-ledger'
ARCH = {'paired': NOON / 'paired-evidence.tar.gz', 'cold': REV / 'ripple-replays.tar.gz', 'AJ5': AJ5 / 'bundles.tar.gz'}


def h(b):
    return sha256(b).hexdigest()


def members(p):
    with tarfile.open(p) as tf:
        return {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}


def kind(name):
    return 'model' if name.endswith('.model.json') else 'cert' if name.endswith('.cert.json') else 'proof' if name.endswith('.rup') else 'source' if name.endswith('.cnf') else 'object'


def witness_info(arch, name, data):
    b = data[name]
    obj = json.loads(b)
    side = obj.get('proof') if kind(name) == 'cert' else None
    return dict(member=name, archive=arch, witness=h(b), format=obj.get('format'), cnf_sha256=obj.get('cnf_sha256'),
                source_member_sha256=h(data[name.rsplit('.', 2)[0] + '.cnf']) if name.rsplit('.', 2)[0] + '.cnf' in data else None,
                proof_named=side, proof_sha256=h(data[side]) if side and side in data else None,
                proof_present=None if not side else side in data)


def main():
    data = {k: members(p) for k, p in ARCH.items()}
    checked = json.loads((R / 'cnf-opus-dec22-morning-review/checked.json').read_bytes())['candidates']
    accepted = {(c['archive'].split('/')[-1], c['member']): c for c in checked}
    calls, member_use = [], defaultdict(list)
    # paired
    receipts = {r['tag']: r for r in json.loads((NOON / 'paired-receipts.json').read_bytes())}
    for r in map(json.loads, (NOON / 'paired.jsonl').read_text().splitlines()):
        for arm in ('v7k22', 'v7k23'):
            a = r[arm]
            tag = f"{r['neutral']}{r['run']}__{arm}"
            rec = receipts.get(tag)
            names = [n for n in (f'{tag}.model.json', f'{tag}.cert.json') if n in data['paired']]
            w = witness_info('paired', names[0], data['paired']) if names else None
            if w:
                member_use[('paired', names[0])].append(tag)
            calls.append(dict(kind='paired', input=r['sha256'], id=r['id'], call=tag, arm=arm, status=a['result'], answer=a.get('answer'),
                              in_run_replay=a.get('replay'), receipt=None if not rec else dict(input=rec['sha256'], witness=rec['evidence'], checked=rec['checked']),
                              member=w, morning_accepted=bool(w) and ('paired-evidence.tar.gz', w['member']) in accepted))
    # cold
    for row in json.loads((REV / 'review.json').read_bytes())['cold_runs']:
        for arm, a in sorted(row['arms'].items()):
            names = [n for n in (row['sha256'] + arm + '.model.json', row['sha256'] + arm + '.cert.json') if n in data['cold']]
            w = witness_info('cold', names[0], data['cold']) if names else None
            if w:
                member_use[('cold', names[0])].append(f"{row['id']}/{arm}")
            calls.append(dict(kind='cold', input=row['sha256'], id=row['id'], call=f"{row['id']}/{arm}", arm=arm, status=a['result'],
                              answer=None if a['result'] != 'certified' else a['replay'] == 'model:ok', in_run_replay=a.get('replay'),
                              receipt=None if 'artifact_sha256' not in a else dict(input=row['sha256'], witness=a['artifact_sha256'], checked=a.get('replay')),
                              member=w, morning_accepted=bool(w) and ('ripple-replays.tar.gz', w['member']) in accepted))
    # AJ5 bundles (no December 16 call)
    dep = json.loads((AJ5 / 'deposit.json').read_bytes())
    aj5 = []
    for e in dep['entries']:
        wrole = next(r for r in e['files'] if r.endswith('.json'))
        wd = e['files'][wrole]['sha256']
        member_use[('AJ5', wd)].append('AJ5 bundle (no call record)')
        for role, f in e['files'].items():
            if role != wrole:
                member_use[('AJ5', f['sha256'])].append(f'AJ5 bundle {role}')
        aj5.append(dict(input=e['source'] if len(e['source']) == 64 else e['files']['cnf']['sha256'], id=e['source'], kind=e['kind'],
                        aj5_reported=e['aj5_reported'], witness=wd, proof=e['files'].get('rup', {}).get('sha256'),
                        bytes_match=all(h(data['AJ5'][f['sha256']]) == f['sha256'] for f in e['files'].values()),
                        morning_accepted=('bundles.tar.gz', wd) in accepted))
    # raw proofs
    flags = {c['sha256']: c for c in json.loads((NOON / 'proof-checks.json').read_bytes())}
    raw = []
    for r in map(json.loads, (NOON / 'proof-audit.jsonl').read_text().splitlines()):
        cnf = (NOON / 'proofs' / f"{r['id']}.cnf").read_bytes()
        prf = gzip.decompress((NOON / 'proofs' / f"{r['id']}.rup.gz").read_bytes())
        f = flags[r['sha256']]
        raw.append(dict(input=r['sha256'], id=r['id'], proof=r['proof_sha256'], recorded_checked=r['checked'],
                        tracked_cnf_matches=h(cnf) == r['sha256'], tracked_proof_matches=h(prf) == r['proof_sha256'],
                        check_saved=dict(positive=f['positive'], sat_control_rejected=f['sat_control_rejected'], bare_empty_rejected=f['bare_empty_rejected'])))
    # per input
    ins = defaultdict(lambda: dict(ids=set(), kinds=Counter(), verdicts=Counter(), calls=Counter(), witnesses=set(), proofs=set()))
    for c in calls:
        x = ins[c['input']]
        x['ids'].add(c['id'])
        x['calls'][f"{c['kind']} {c['status']}"] += 1
        if c['status'] == 'certified':
            x['kinds'][c['kind']] += 1
            x['verdicts']['SAT' if c['answer'] else 'UNSAT'] += 1
        if c['member']:
            x['witnesses'].add(c['member']['witness'])
            if c['member']['proof_sha256']:
                x['proofs'].add(c['member']['proof_sha256'])
    for a in aj5:
        x = ins[a['input']]
        x['ids'].add(a['id'])
        x['kinds']['AJ5'] += 1
        x['verdicts']['SAT' if a['kind'] == 'model' else 'UNSAT'] += 1
        x['witnesses'].add(a['witness'])
        if a['proof']:
            x['proofs'].add(a['proof'])
    for p in raw:
        x = ins[p['input']]
        x['ids'].add(p['id'])
        x['kinds']['raw proof'] += 1
        x['verdicts']['UNSAT'] += 1
        x['proofs'].add(p['proof'])
    ledger = []
    for src in sorted(ins):
        x = ins[src]
        ledger.append(dict(input=src, ids=sorted(x['ids']), evidence=dict(sorted(x['kinds'].items())), calls=dict(sorted(x['calls'].items())),
                           verdict=next(iter(x['verdicts'])) if len(x['verdicts']) == 1 else None, verdict_conflict=len(x['verdicts']) > 1,
                           witnesses=sorted(x['witnesses']), proofs=sorted(x['proofs'])))
    has = lambda k: {l['input'] for l in ledger if l['evidence'].get(k)}
    paired_in, cold_in, raw_in, aj5_in = has('paired'), has('cold'), has('raw proof'), has('AJ5')
    by_logs = paired_in | cold_in | raw_in
    arch_in = {c['source'] for c in checked}
    by_checks = arch_in | raw_in
    name = {l['input']: l['ids'][0] for l in ledger}
    ov = lambda a, b: sorted(name[s] for s in a & b)
    counting = dict(
        by_call_logs=dict(paired=len(paired_in), cold=len(cold_in), raw_proof=len(raw_in), sum=len(paired_in) + len(cold_in) + len(raw_in),
                          overlaps=dict(paired_raw=ov(paired_in, raw_in), paired_cold=ov(paired_in, cold_in), cold_raw=ov(cold_in, raw_in)), union=len(by_logs)),
        by_checks=dict(three_archive_checker=len(arch_in), raw_proof_checker=len(raw_in), sum=len(arch_in) + len(raw_in),
                       overlap=ov(arch_in, raw_in), union=len(by_checks),
                       archive_inputs_by_kind=dict(paired=len(paired_in & arch_in), cold=len(cold_in & arch_in), AJ5=len(aj5_in & arch_in)),
                       archive_shared_paired_AJ5=ov(paired_in, aj5_in)),
        same_set=by_logs == by_checks, aj5_inputs_without_other_call=ov(aj5_in - paired_in - cold_in, aj5_in), aj5_inputs_only_in_aj5=ov(aj5_in - paired_in - cold_in - raw_in, aj5_in))
    # archive members
    placed = []
    for arch, d in data.items():
        for n, b in sorted(d.items()):
            if arch == 'AJ5':
                uses = member_use.get(('AJ5', n), [])
                k = 'witness' if any('no call' in u for u in uses) else 'source' if any(u.endswith('cnf') for u in uses) else 'proof' if any(u.endswith('rup') for u in uses) else 'unreferenced'
            else:
                k = kind(n)
                uses = member_use.get((arch, n), [])
            if k in ('model', 'cert', 'witness'):
                cs = [c for c in calls if c['member'] and c['member']['archive'] == arch and c['member']['member'] == n]
                st = ('no December 16 call (AJ5 bundle)' if arch == 'AJ5' else
                      'no call' if not cs else
                      'certified call with receipt' if all(c['status'] == 'certified' and c['receipt'] and c['receipt']['witness'] == h(b) for c in cs) else
                      'timeout call, no receipt' if all(c['status'] == 'timeout' and not c['receipt'] for c in cs) else 'mixed')
            elif k == 'proof':
                owners = [c for c in calls if c['member'] and c['member']['archive'] == arch and c['member']['proof_named'] == n]
                st = 'sidecar of ' + ', '.join(sorted({c['call'] + ' (' + c['status'] + ')' for c in owners})) if owners else ('AJ5 bundle proof' if arch == 'AJ5' else 'unowned proof')
            else:
                st = 'source'
            placed.append(dict(archive=arch, member=n, role=k, sha256=h(b), status=st))
    member_status = Counter((p['archive'], p['role'], p['status'] if not p['status'].startswith('sidecar') else 'sidecar of a ' + ('timeout' if 'timeout' in p['status'] else 'certified') + ' call')
                            for p in placed)
    timeout_members = [p for p in placed if 'timeout' in p['status']]
    no_receipt = [p for p in placed if p['role'] in ('model', 'cert', 'witness') and p['status'] != 'certified call with receipt']
    calls_without_member = Counter(f"{c['kind']} {c['status']}" for c in calls if not c['member'])
    receipt_checks = dict(certified_calls=sum(c['status'] == 'certified' for c in calls),
                          with_receipt=sum(c['status'] == 'certified' and bool(c['receipt']) for c in calls),
                          receipt_input_matches=sum(bool(c['receipt']) and c['receipt']['input'] == c['input'] for c in calls),
                          receipt_witness_matches_member=sum(bool(c['receipt'] and c['member']) and c['receipt']['witness'] == c['member']['witness'] for c in calls),
                          member_cnf_sha256_matches_input=sum(bool(c['member']) and c['member']['cnf_sha256'] == c['input'] == c['member']['source_member_sha256'] for c in calls),
                          members=sum(bool(c['member']) for c in calls), morning_accepted=sum(c['morning_accepted'] for c in calls),
                          proof_sidecars_named=sum(bool(c['member'] and c['member']['proof_named']) for c in calls),
                          proof_sidecars_present=sum(bool(c['member'] and c['member']['proof_present']) for c in calls))
    rec_w = {c['receipt']['witness']: c['call'] for c in calls if c['receipt']}
    raw_p = {p['proof']: p['id'] for p in raw}
    for a in aj5:
        a['witness_in_dec16_receipt'] = rec_w.get(a['witness'])
        a['proof_equals_raw_proof'] = raw_p.get(a['proof']) if a['proof'] else None
    timeout_rows = defaultdict(set)
    for c in calls:
        if c['kind'] == 'paired':
            timeout_rows[(c['input'], c['call'].split('__')[0])].add(c['status'])
    only_timeout = sorted({s for (s, _), st in timeout_rows.items() if st == {'timeout'}})
    paired_timeout_inputs = [dict(id=name[s], input=s[:16], certified_paired_elsewhere=s in paired_in, raw_proof=s in raw_in, AJ5=s in aj5_in)
                             for s in only_timeout]
    sel = json.loads((R / 'l22-04-selection-reconcile/selection.json').read_bytes())
    aj11 = [dict(w6_id=l['w6_id'], source=l['source'], refs=l['refs'], certificate=l['certificate'], cert_cnf_sha256_matches=l['cert_cnf_sha256_matches'],
                 v11=l['v11']['stdout'], row=l['row'], in_54=l['source'] in ins) for l in sel['summary']['aj11_links']]
    summ = dict(inputs=len(ledger), by_verdict=dict(Counter(l['verdict'] for l in ledger)), verdict_conflicts=sum(l['verdict_conflict'] for l in ledger),
                counting=counting, calls=dict(Counter(f"{c['kind']} {c['status']}" for c in calls)), receipt_checks=receipt_checks,
                raw_proofs=dict(n=len(raw), tracked_cnf_matches=sum(p['tracked_cnf_matches'] for p in raw), tracked_proof_matches=sum(p['tracked_proof_matches'] for p in raw),
                                all_flags=sum(all(p['check_saved'].values()) and p['recorded_checked'] for p in raw)),
                aj5=dict(n=len(aj5), bytes_match=sum(a['bytes_match'] for a in aj5), morning_accepted=sum(a['morning_accepted'] for a in aj5),
                         aj5_reported=dict(Counter(str(a['aj5_reported']) for a in aj5)),
                         joins=[dict(id=a['id'], kind=a['kind'], aj5_reported=a['aj5_reported'], witness_in_dec16_receipt=a['witness_in_dec16_receipt'],
                                     proof_equals_raw_proof=a['proof_equals_raw_proof']) for a in aj5]),
                paired_rows_timeout_on_both_arms=dict(rows=sum(st == {'timeout'} for st in timeout_rows.values()), inputs=paired_timeout_inputs),
                archive_members={f'{a} / {r} / {s}': n for (a, r, s), n in sorted(member_status.items())},
                members_with_timeout=[dict(archive=p['archive'], member=p['member'], role=p['role'], status=p['status']) for p in timeout_members],
                witness_members_without_receipt=[dict(archive=p['archive'], member=p['member'][:80], status=p['status']) for p in no_receipt],
                calls_without_member=dict(calls_without_member),
                same_proof_digest_several_members=[dict(sha256=s, members=[p['member'] for p in placed if p['sha256'] == s]) for s, n in
                                                   Counter(p['sha256'] for p in placed if p['role'] == 'proof').items() if n > 1],
                aj11_separate=aj11)
    assert len(ledger) == 54 and counting['same_set'] and summ['verdict_conflicts'] == 0
    assert receipt_checks['with_receipt'] == receipt_checks['certified_calls'] == receipt_checks['receipt_witness_matches_member']
    assert not any(a['in_54'] for a in aj11)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ledger.json').write_text(json.dumps(dict(summary=summ, inputs=ledger, calls=calls, raw_proofs=raw, aj5=aj5, members=placed), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
