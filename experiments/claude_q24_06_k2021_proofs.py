"""Q24-06: evidence for K20-21's two UNSAT inputs (a2e7b37318bada8d, 992c071e4b8fe218; six certificate rows).
Inputs (read only): at da8e5cc9f the producer and the log (asserted equal to HEAD); E21-01's index and its k20-21 bundle;
I22-05's refs for the two inputs; D20-10's run.json and D20-05's index (the two committed records that carry the proof
digests before the K20-21 run: a history search for the full proof digests under experiments/results, first commits
650cd2768 and 563573fae); the producer's work directory on this host (SCRATCH/k2021, exact <tag>.* names only; never
deposited); the unchanged verifier/verify_certificate_v11.py.
  certificates  per row: the logged witness_sha256, the deposited certificate (E21-01, by that digest), the work file
                <tag>.cert.json; full digests, and the proof file each certificate names;
  proofs        per row: the deposited proof (E21-01 'digest first measured after the call', committed ea4a1c584 on
                December 21), the work file <tag>.rup (size, digest, mtime), and the earlier committed digest of the same
                bytes from T19-24's R19-08 rerun (D20-10 / D20-05, December 20, 14:05 / 14:07, before the K20-21 calls);
  check         verify_certificate_v11 on the deposited cnf + certificate + proof of each row, in a temporary directory;
  attribution   kept apart: certificate equality (log <-> deposit <-> work file), proof equality (deposit <-> work file
                <-> earlier record), and timing attribution (which call's bytes these are).
No solver or producer is run.
Output: experiments/results/q24-06-k2021-proofs/proofs.json
Run from the repository root: python3 -m experiments.claude_q24_06_k2021_proofs [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task Q24-06.
"""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_o23_01_proof_binding import ROOT

R = Path('experiments/results')
OUT = Path('experiments/results/q24-06-k2021-proofs')
REV = 'da8e5cc9f'
SCRATCH = Path('/private/tmp/claude-501/-Users-maier-Documents-code/d6e9f62c-1863-48a0-8d53-b7c9d8b37a0d/scratchpad')
LOG = 'k20-21-r1908-fresh/run.json'
SNIPPETS = [
    "wit = next((work / f'{tag}.{k}' for k in ('cert.json', 'model.json') if (work / f'{tag}.{k}').exists()), None)",
    "h = hashlib.sha256(wit.read_bytes()).hexdigest()",
    "shutil.copyfile(wit, objs / h)",
    "r['witness_sha256'] = h",
]
WRITER = ('experiments/claude_x201_v7k12.py', "p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))")
EARLIER = {'650cd2768': 'd20-10-t1924-links/run.json', '563573fae': 'd20-05-replay-index/index.json'}
E21_COMMIT = 'ea4a1c584'


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def when(c):
    return git('log', '-1', '--format=%cI', c).strip()


def stat(p):
    if not p.is_file():
        return None
    b = p.read_bytes()
    return dict(size=len(b), sha256=sha256(b).hexdigest(),
                mtime=datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))


def main(scratch=SCRATCH):
    work = Path(scratch) / 'k2021'
    assert git('show', f'{REV}:{R}/{LOG}', text=False) == (R / LOG).read_bytes()
    prod = git('show', f'{REV}:experiments/claude_k20_21_r1908_fresh.py')
    for s in SNIPPETS:
        assert s in prod, s
    assert '.rup' not in prod                    # the producer never names, hashes or copies the proof
    assert WRITER[1] in git('show', f'{REV}:{WRITER[0]}')
    log = json.loads((R / LOG).read_bytes())['rows']
    certs = [(i, r) for i, r in enumerate(log) if r.get('replay') == 'cert:ok']
    assert len(certs) == 6
    e21 = {x['tag']: x for x in json.loads((R / 'e21-01-timer-deposit/index.json').read_bytes())['k20_21']}
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    locs = {}
    refs = {}
    for r in i05:
        for x in r['refs']:
            for role, d in x['roles'].items():
                locs.setdefault(d, set()).update(x['deposits'].get(role, []))
            if r['source'][:16] in {r2['name'] for _, r2 in certs}:
                refs.setdefault(r['source'], []).append(dict(run=x['run'], call=x['call'], roles=x['roles']))
    store = valid.Store()

    def fetch(d):
        for loc in sorted(locs.get(d, ())):
            b = store.get(loc)
            if b is not None and sha256(b).hexdigest() == d:
                return b, loc
        return None, None
    earlier = {}
    for c, p in EARLIER.items():
        txt = git('show', f'{c}:{R}/{p}')
        earlier[c] = dict(path=p, committed=when(c), text=txt)
    rows = []
    for i, r in certs:
        tag = f"{r['name']}_{r['run']}"
        e = e21[tag]
        cert_d = r['witness_sha256']
        cb, cloc = fetch(cert_d)
        cj = json.loads(cb)
        assert e['files']['cert.json']['sha256'] == cert_d and cj['proof'] == f'{tag}.rup'
        rup_d = e['files']['rup']['sha256']
        rb, rloc = fetch(rup_d)
        nb, nloc = fetch(e['files']['cnf']['sha256'])
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / f'{tag}.cnf').write_bytes(nb)
            (t / f'{tag}.cert.json').write_bytes(cb)
            (t / cj['proof']).write_bytes(rb)
            p = subprocess.run([sys.executable, '-I', str(ROOT / 'verifier' / 'verify_certificate_v11.py'), f'{tag}.cert.json'],
                               cwd=tmp, capture_output=True, text=True, timeout=600)
        wc, wr = stat(work / f'{tag}.cert.json'), stat(work / f'{tag}.rup')
        before = [dict(commit=c, committed=v['committed'], path=v['path']) for c, v in sorted(earlier.items()) if rup_d in v['text']]
        rows.append(dict(
            at=f'{LOG} $.rows[{i}]', name=r['name'], run=r['run'], tag=tag, cnf_sha256=cj['cnf_sha256'],
            certificate=dict(logged=cert_d, deposited=dict(location=cloc, binding=e['files']['cert.json']['binding']),
                             work_file=wc, work_equals_logged=bool(wc and wc['sha256'] == cert_d), names_proof=cj['proof']),
            proof=dict(deposited=dict(sha256=rup_d, size=len(rb), location=rloc, binding=e['files']['rup']['binding'],
                                      deposit_commit=E21_COMMIT, deposit_committed=when(E21_COMMIT)),
                       work_file=wr, work_equals_deposit=bool(wr and wr['sha256'] == rup_d),
                       same_digest_committed_before_the_run=before),
            v11=dict(exit=p.returncode, stdout=(p.stdout.strip().splitlines() or [''])[-1][:80])))
    run_commit = when(REV)
    # per input: certificates distinct per call (they carry the tag), proofs identical across calls
    by_input = {}
    for n in sorted({x['name'] for x in rows}):
        xs = [x for x in rows if x['name'] == n]
        refs_n = next(v for k, v in refs.items() if k[:16] == n)
        by_input[n] = dict(
            calls=len(xs), distinct_certificates=len({x['certificate']['logged'] for x in xs}),
            distinct_proofs=len({x['proof']['deposited']['sha256'] for x in xs}),
            proof=xs[0]['proof']['deposited']['sha256'],
            other_deposited_refs=[dict(run=y['run'], call=y['call'], cert=y['roles'].get('cert.json', '')[:16],
                                       proof=y['roles'].get('rup', '')[:16]) for y in refs_n if y['run'] != 'K20-21'],
            proof_first_committed=min((b['committed'] for x in xs for b in x['proof']['same_digest_committed_before_the_run']), default=None))
    summary = dict(
        revision=REV, run_committed=run_commit, rows=len(rows), by_input=by_input,
        certificate_equality=dict(logged_equals_deposit=sum(1 for x in rows if x['certificate']['deposited']['location']),
                                  work_file_equals_logged=sum(x['certificate']['work_equals_logged'] for x in rows)),
        proof_equality=dict(deposit_equals_work_file=sum(x['proof']['work_equals_deposit'] for x in rows),
                            equal_to_digest_committed_before_the_run=sum(bool(x['proof']['same_digest_committed_before_the_run']) for x in rows),
                            work_file_mtimes=sorted({x['proof']['work_file']['mtime'] for x in rows if x['proof']['work_file']})),
        v11_accepts=sum(x['v11']['exit'] == 0 for x in rows),
        timing_attribution=('the log pins each certificate (witness_sha256), and each certificate names <tag>.rup; no '
                            'contemporaneous committed record pins the proof bytes of a K20-21 call: the producer never '
                            'hashes or copies the proof; E21-01 measured it after the call (December 21); the only proof '
                            'digests committed before the run belong to T19-24\'s rerun of the same inputs (December 20, '
                            '03:37); the work files have matching digests and mtimes inside the run but are local and not '
                            'tamper-evident; identical proof bytes across three calls and an earlier run make the bytes '
                            'reproducible, not attributable to one call'),
        search_boundary=['K20-21 log and producer at da8e5cc9f', 'E21-01 index and k20-21.tar.gz', 'I22-05 refs for the two inputs',
                         'history search for the two full proof digests under experiments/results (first hits 650cd2768 D20-10, '
                         '563573fae D20-05)', 'SCRATCH/k2021/<tag>.cert.json and <tag>.rup (the producer\'s WORK; ARCHIVE path '
                         'not recorded, and by the code it holds certificates only)'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'proofs.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*sys.argv[1:])
