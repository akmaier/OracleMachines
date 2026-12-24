"""U24-01: independent check of the 02830 correction (evening review of Dec 24).
Inputs (read only, pinned): K20-20's and S19-02's logs (each identical to its producing commit's blob), W6's source table,
AG1's ledger, R24-08's reconcile (verdicts), S24-03 / S24-04 (per-original class before T24-08), T24-02's table and
T24-07's own-record list (the S19-02 file sets on 02830), the evening review's audit (compared only at the end).
  pairing     both logs come from the same 38 AG1 pairs in the same order; line i of one is line i of the other;
  code        the producing code at each log's commit: both drivers assert the source against AG1 before the call and run
              the same arm commands; the arm chain (X257 / X251 -> ... -> X125.finish_cert) is byte-identical between the
              two commits; finish_cert hashes the bytes it read, writes them and the certificate with cnf_sha256, checks it
              with V4, then prints final=..., sha256=h; K20-20's driver keeps that event, D17-02's (S19-02) drops it; both
              replays run verify_certificate_v11, which rejects a cnf_sha256 differing from the .cnf beside it;
  38 rows     every K20-20 row classed by its own fields (final event, return code, digest, CPU), the nine digests
              compared with W6 / AG1, the answer with the verdict, worker_cpu with the event's cpu;
  02830       K20-20 lines 21-23 against S19-02 lines 21-23 field by field;
  partition   S24-08's per-original classes plus every K20-20 digest, recomputed for all 312 and the timed 215;
  controls    on in-memory copies of the K20-20 log: swapped exit events (other source, same source, deadline event,
              SAT event), each through the same checks.
No producer, solver or checker is run.
Output: experiments/results/u24-01-02830-check/check.json
Run from the repository root: python3 -m experiments.claude_u24_01_02830_check
Written by Opus (Claude Opus 5.5) for todo.md task U24-01.
"""
from collections import Counter
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'u24-01-02830-check'
PINS = {'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687',
        's19-02-quiet/runs.jsonl': 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4',
        'x251-php-table/w6/run.jsonl': '095f20990b226f8a8c320d096ee18bb085c2bfc25af7991616ee89af6524b87c',
        'ag1-complement-ledger/ledger.jsonl': 'f1875191d2ce5759a6ff59520de25183b1fdb3f48baf7e9251680528f34fc73f',
        'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
        't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        't24-07-digest-limits/limits.json': 'dc7409d3856f7302a79c1c88e9658862791b7aa233e2c023e332da01d49acb65',
        't24-08-position-provenance/provenance.json': '41eafbeb878afefe95e37b57a472da1bc2c42a7e2c70eee2072dbaaf19ee6477',
        'cnf-opus-dec24-evening-review/audit.json': '045d4bae28d3e43def650dbf4c84e5aa87239021839ce98cef9bc2c9d42b7ac7'}
K20, S19 = '04466ac3d', 'ce3bc2e98'      # the commits that added each log
CHAIN = ['claude_x257_cdcl_first', 'claude_x251_php_table', 'claude_x248_gate_slice', 'claude_x247_v7k21',
         'claude_x243_v7k20', 'claude_x233_v67_share', 'claude_x240_v7k19', 'claude_x238b_v7k18b', 'claude_x220_probsat_first',
         'claude_x214_v7k14', 'claude_x212_tight_gate', 'claude_x209_v7k13', 'claude_x201_v7k12', 'claude_x172_policy',
         'claude_x175_v7k11', 'claude_x153_v7k6_portfolio', 'claude_aa17_cost_gate', 'claude_x125_policy_v7i',
         'claude_x1_one_clock', 'claude_af12_v7k25']


def blob(rev, path):
    return subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True, check=True).stdout


def raw(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def jl(p):
    return [json.loads(l) for l in raw(p).splitlines()]


def code():
    """The producing code at each log's commit, asserted by snippet."""
    k20 = blob(K20, 'experiments/claude_k20_20_exit_records.py')
    d17 = blob(S19, 'experiments/claude_d17_02_budget.py')
    t19 = blob(S19, 'experiments/claude_t19_24_quiet_reruns.py')
    arms = b"ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}"
    pre = b"""assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256']"""
    cmd = b"[sys.executable, '-W', 'ignore', '-m', mod, 'one', str(src), 'None', str(certs), tag]"
    for s in (arms, pre, cmd, b"ex = dict(returncode=rc, signal=-rc if rc < 0 else None, stderr_tail=pr.stderr[-400:], events=len(ev), last_event=ev[-1] if ev else None, cls=cls)",
              b"cls = 'final' if fin else ('deadline' if rc in (-24, -9, 152, 137) else 'error')",
              b"result=fin['final'] if fin else ex['cls'], exit=ex, **stages(ev, fin))",
              b"out = dict(route=route, worker_cpu=fin['cpu'] if fin else 10.0)",
              b"v, cpu, _ = K22.replay(certs, tag)"):
        assert s in k20, s
    for s in (arms, pre, cmd, b"    return ev, fin\n", b"result=fin['final'] if fin else 'timeout', **stages(ev, fin))",
              b"out = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')"):
        assert s in d17, s
    assert b"exit=" not in d17 and b"sha256=fin" not in d17
    assert b"D.main(scratch, work / 'd1702')" in t19
    k22 = blob(K20, 'experiments/claude_k20_22_replay_cpu.py')
    assert b"def replay(certs, name, verifier='verifier/verify_certificate_v11.py'):" in k22
    x125 = blob(K20, 'experiments/claude_x125_policy_v7i.py')
    for s in (b"raw = Path(cnf_path).read_bytes()", b"h = hashlib.sha256(raw).hexdigest()",
              b"(out / f'{name}.cnf').write_bytes(raw)",
              b"p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))", b"ok, why = V4.verify(p)",
              b"say(final=r, route=route, answer=False, sha256=h)", b"if finish_cert('construct', X43.signed_cert(body, G), t0):",
              b"resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))", b"LIMIT = 10"):
        assert s in x125, s
    v11 = blob(K20, 'verifier/verify_certificate_v11.py')
    assert b"if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):" in v11
    assert b"cnf = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')" in v11
    v4 = blob(K20, 'verifier/verify_certificate_v4.py')
    assert b"if hashlib.sha256(cnf_path.read_bytes()).hexdigest() != cert.get('cnf_sha256'):" in v4
    same = {}
    for m in CHAIN + ['claude_x207_replay_v8']:
        p = f'experiments/{m}.py'
        same[m] = blob(K20, p) == blob(S19, p)
    for p in ('verifier/verify_certificate_v11.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_model.py'):
        same[p] = blob(K20, p) == blob(S19, p)
    assert all(same.values()), same
    # the logs at HEAD are the producing commits' blobs
    for p, rev in (('k20-20-exit-records/runs.jsonl', K20), ('s19-02-quiet/runs.jsonl', S19)):
        assert blob(rev, f'experiments/results/{p}') == raw(p)
    return dict(
        k20_20_driver=f'{K20} experiments/claude_k20_20_exit_records.py: keeps exit.last_event (the worker\'s last printed event)',
        s19_02_driver=f'{S19} experiments/claude_d17_02_budget.py via T19-24 D.main: worker() returns (ev, fin) only; no exit, no digest in the row',
        both_drivers=['ARMS identical', 'source asserted against AG1 sha256 before each call', 'same worker command line'],
        worker='X125.finish_cert: raw = read_bytes(cnf_path); h = sha256(raw); writes NAME.cnf = raw and NAME.cert.json with cnf_sha256=h; V4.verify (sha256 of NAME.cnf == cnf_sha256); then final=..., sha256=h',
        checkers=dict(k20_20='K20-22 replay helper -> verify_certificate_v11', s19_02='X207 replay -> verify_certificate_v11',
                      v11='rejects when sha256(.cnf beside the certificate) != cnf_sha256'),
        unchanged_between_commits=sorted(same))


def main():
    w6 = {r['id']: r['bytes_sha256'] for r in jl('x251-php-table/w6/run.jsonl')}
    ag1 = {r['id']: r['sha256'] for r in jl('ag1-complement-ledger/ledger.jsonl')}
    ledger = json.loads(raw('r24-08-portable-reconcile/reconcile.json'))['originals']
    k = jl('k20-20-exit-records/runs.jsonl')
    s = jl('s19-02-quiet/runs.jsonl')
    assert len(k) == len(s) == 38 and all((a['id'], a['arm']) == (b['id'], b['arm']) for a, b in zip(k, s))
    proof = code()

    def classify(row):
        """Class a K20-20 row by its own fields only; return the digest it supports, if any."""
        e = row['exit']
        le = e['last_event'] or {}
        fin = 'final' in le
        assert e['cls'] == ('final' if fin else 'deadline')
        if not fin:
            assert row['result'] == 'deadline' and e['returncode'] == -24 and 'sha256' not in le
            return dict(cls='deadline', digest=None, why='no final event; SIGXCPU')
        problems = []
        h = le.get('sha256')
        if h != w6[row['id']] or h != ag1[row['id']]:
            problems.append('digest differs from W6 / AG1 for this id')
        if h not in ledger:
            problems.append('digest not a checked original')
        elif le['answer'] != (ledger[h]['verdict'] == 'SAT'):
            problems.append('answer differs from the verdict')
        if row['worker_cpu'] != le['cpu']:
            problems.append('worker_cpu differs from the event cpu')
        if row['route'] != le['route'] or row['result'] != le['final']:
            problems.append('route / result differ from the event')
        if not str(row.get('replay', '')).endswith('ok'):
            problems.append('replay not ok')
        return dict(cls='final', digest=None if problems else h, problems=problems, returncode=e['returncode'])

    rows = []
    for i, r in enumerate(k, 1):
        c = classify(r)
        assert not c.get('problems'), (i, c)
        rows.append(dict(line=i, id=r['id'], arm=r['arm'], cls=c['cls'], returncode=r['exit']['returncode'],
                         digest=c['digest'], total_cpu=r.get('total_cpu'), fits_10s=r.get('fits_10s'),
                         stage=(lambda le: le.get('stage') or le.get('attempt') or '-')(r['exit']['last_event'] or {}),
                         s19_02=dict(result=s[i - 1]['result'], total_cpu=s[i - 1].get('total_cpu'), fits_10s=s[i - 1].get('fits_10s'))))
    finals = [r for r in rows if r['cls'] == 'final']
    tally = dict(rows=len(rows), cls=dict(Counter(r['cls'] for r in rows)),
                 final_by_returncode=dict(Counter(str(r['returncode']) for r in finals)),
                 final_qualifying=sum(bool(r['fits_10s']) for r in finals),
                 final_over_10s=[f"line {r['line']} {r['id']} {r['arm']} {r['total_cpu']}" for r in finals if not r['fits_10s']],
                 deadline_stage=dict(Counter(r['stage'] for r in rows if r['cls'] == 'deadline')),
                 pairing_k20_s19=dict(Counter(f"{r['cls']} / {r['s19_02']['result']}" for r in rows)))
    assert tally['cls'] == {'final': 9, 'deadline': 29} and tally['final_qualifying'] == 5 and len(tally['final_over_10s']) == 4
    sigx = [f"line {r['line']} {r['id']} {r['arm']}" for r in finals if r['returncode'] == -24]
    assert sigx == ['line 5 02582 v7k23', 'line 22 02830 v7k23t']

    # 02830: K20-20 lines 21-23 against S19-02 lines 21-23
    h30 = w6['02830']
    assert ledger[h30]['verdict'] == 'UNSAT'
    hexre = re.compile(r'\b[0-9a-f]{64}\b')
    side = []
    for i in (21, 22, 23):
        a, b = k[i - 1], s[i - 1]
        side.append(dict(line=i, arm=a['arm'],
                         k20_20=dict(result=a['result'], returncode=a['exit']['returncode'], route=a.get('route'),
                                     event_sha256=(a['exit']['last_event'] or {}).get('sha256'), worker_cpu=a['worker_cpu'],
                                     checker_cpu=a.get('checker_cpu'), total_cpu=a.get('total_cpu'), replay=a.get('replay'),
                                     load=a['load'], fits_10s=a.get('fits_10s')),
                         s19_02=dict(result=b['result'], route=b.get('route'), digests_in_row=hexre.findall(json.dumps(b)),
                                     worker_cpu=b['worker_cpu'], checker_cpu=b.get('checker_cpu'), total_cpu=b.get('total_cpu'),
                                     replay=b.get('replay'), load=b['load'], fits_10s=b.get('fits_10s'))))
    assert [x['k20_20']['event_sha256'] for x in side] == [h30, h30, None]
    assert all(not x['s19_02']['digests_in_row'] and x['s19_02']['fits_10s'] for x in side)
    assert all(x['s19_02']['route'] == 'construct' == x['k20_20']['route'] for x in side[:2])
    # the S19-02 calls' own per-call file sets (measured after the call)
    t02 = [r for r in json.loads(raw('t24-02-positions-table/positions.json'))['table'] if r['source'] == h30]
    assert sorted(r['position'] for r in t02) == [f's19-02-quiet/runs.jsonl line {i} $' for i in (21, 22, 23)]
    own = json.loads(raw('t24-07-digest-limits/limits.json'))['own_records']
    files = {r['position']: dict(roles=r['roles'], own_record=own[r['position']]['kind']) for r in t02}
    assert all(f['roles']['cnf'] == h30 for f in files.values()) and len({json.dumps(f['roles']) for f in files.values()}) == 1
    t08 = {p['position']: p for p in json.loads(raw('t24-08-position-provenance/provenance.json'))['positions']}
    for p in files:
        assert t08[p]['input'] == 'pre-call table and check' and t08[p]['original_class'] == 'neither: table + check'

    # partition: S24-08 classes plus every K20-20 digest
    best = {}
    for p in ('s24-04-remaining-scope/scope.json', 's24-03-input-rows/input_rows.json'):
        for h, r in json.loads(raw(p))['originals'].items():
            best[h] = r['best']
    assert len(best) == 286
    timed = {p['source'] for p in t08.values()}
    assert len(timed) == 215 and timed <= ledger.keys()

    def parts(promote, scope):
        out = {}
        for lab in ('producing row', 'table + check'):
            v = Counter(ledger[h]['verdict'] for h in scope
                        if ('producing row' if (h in promote and best.get(h) == 'table + check') else best.get(h)) == lab)
            out[lab] = dict(total=sum(v.values()), SAT=v['SAT'], UNSAT=v['UNSAT'])
        return out
    digests = {r['digest'] for r in rows if r['digest']}
    qual = {r['digest'] for r in rows if r['digest'] and r['fits_10s']}
    moved = {h: [x for x, y in w6.items() if y == h][0] for h in digests if best.get(h) == 'table + check'}
    assert sorted(moved.values()) == ['02583', '02830', '02871', '02895']
    unchanged = {[x for x, y in w6.items() if y == h][0]: best.get(h, 'witness digest (R24-08)') for h in digests - moved.keys()}
    partition = {}
    for name, scope in (('all_312', ledger.keys()), ('timed_215', timed)):
        partition[name] = dict(before=parts(set(), scope), qualifying_events=parts(qual, scope), all_events=parts(digests, scope))
    assert partition['all_312']['all_events']['producing row'] == dict(total=70, SAT=44, UNSAT=26)
    assert partition['all_312']['all_events']['table + check'] == dict(total=10, SAT=1, UNSAT=9)
    assert partition['timed_215']['all_events']['producing row'] == dict(total=7, SAT=6, UNSAT=1)
    assert partition['timed_215']['all_events']['table + check'] == dict(total=4, SAT=1, UNSAT=3)

    # controls on in-memory copies of the K20-20 log
    def swap(a, b, mode):
        c = copy.deepcopy(k)
        ea, eb = c[a - 1]['exit']['last_event'], c[b - 1]['exit']['last_event']
        c[a - 1]['exit']['last_event'] = eb
        if mode == 'both':
            c[b - 1]['exit']['last_event'] = ea
        if 'final' not in (eb or {}):
            c[a - 1]['exit']['cls'] = 'deadline'
            c[a - 1]['result'] = 'deadline'
        return c

    def run_checks(c):
        out = {}
        for i in (21, 22):
            try:
                x = classify(c[i - 1])
            except AssertionError:
                x = dict(cls='inconsistent', digest=None, problems=['class fields disagree'])
            out[i] = x
        sup = {x['digest'] for x in out.values() if x['digest']}
        return dict(lines={str(i): dict(cls=x['cls'], digest_supported=bool(x['digest']), problems=x.get('problems', []))
                           for i, x in out.items()}, supports_02830=h30 in sup)
    controls = {
        'original copy': run_checks(copy.deepcopy(k)),
        'line 21 and line 5 (02582) events swapped': run_checks(swap(21, 5, 'both')),
        'line 21 and line 22 events swapped (same source)': run_checks(swap(21, 22, 'both')),
        'line 21 and 22 given line 23 (deadline) event': run_checks([swap(21, 23, 'one')[0:21][-1] if j == 20 else x
                                                                    for j, x in enumerate(swap(22, 23, 'one'))]),
        'line 21 given line 10 (02583, SAT) event': run_checks(swap(21, 10, 'one')),
    }
    assert controls['original copy']['supports_02830']
    c5 = controls['line 21 and line 5 (02582) events swapped']['lines']['21']
    assert not c5['digest_supported'] and 'digest differs from W6 / AG1 for this id' in c5['problems']
    # line 22 alone still supports 02830
    assert controls['line 21 and line 5 (02582) events swapped']['supports_02830']
    assert controls['line 21 and line 22 events swapped (same source)']['lines']['21']['problems'] == ['worker_cpu differs from the event cpu']
    assert not controls['line 21 and line 22 events swapped (same source)']['supports_02830']
    assert not controls['line 21 and 22 given line 23 (deadline) event']['supports_02830']
    p10 = controls['line 21 given line 10 (02583, SAT) event']['lines']['21']['problems']
    assert 'digest differs from W6 / AG1 for this id' in p10 and 'answer differs from the verdict' not in p10
    # line 22 alone still supports 02830 when line 21 is corrupted: the correction rests on two independent rows
    assert controls['line 21 given line 10 (02583, SAT) event']['supports_02830']

    review = json.loads(raw('cnf-opus-dec24-evening-review/audit.json'))['input_rows']
    agree = dict(events=sorted(e['position'] for e in review['events']) == sorted(f"k20-20-exit-records/runs.jsonl line {r['line']} $" for r in finals),
                 deadlines=review['deadlines'] == 29,
                 counts=review['counts']['all_312']['all_events'] == partition['all_312']['all_events']
                 and review['counts']['timed_215']['all_events'] == partition['timed_215']['all_events'],
                 qualifying_02830=sorted(review['qualifying_02830']) == sorted(files))
    assert all(agree.values()), agree
    k_doc = blob(K20, 'research/opus-results/2026-12-20-K20-20-exit-records.md').decode()
    doc_claim = '| final | **9** | 0 | — |' in k_doc

    out = dict(code=proof, rows=rows, tally=dict(tally, final_with_sigxcpu=sigx),
               k20_20_doc_claims_return_code_0_for_all_finals=doc_claim,
               case_02830=dict(source=h30, verdict='UNSAT', lines=side, s19_02_file_sets=files),
               moved_to_producing_row=dict(sorted((v, h) for h, v in moved.items())),
               digest_rows_unchanged=dict(sorted(unchanged.items())), partition=partition, controls=controls,
               evening_review_agrees=agree)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'check.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(tally=out['tally'], moved=out['moved_to_producing_row'], unchanged=unchanged,
                          partition=partition, controls={k_: v['supports_02830'] for k_, v in controls.items()},
                          doc_claim=doc_claim, agree=agree), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
