"""R24-03: the K20-21 and AJ11 deposit checks of Q24-06 and Q24-07 without the producers' work files.
Inputs (read only): Q24-06's proofs.json and Q24-07's unverified.json (pinned; never rewritten); the unchanged Q24-06 and
Q24-07 modules; the K20-21 log, E21-01's index and k20-21.tar.gz; I22-05's refs and G22-02's leftovers.tar.gz for the two
AJ11 inputs; the unchanged checkers verifier/verify_model.py and verifier/verify_certificate_v11.py.
  rerun      Q24-06's and Q24-07's main() run unchanged with a fresh empty directory as scratch root, their output
             redirected to a temporary directory (the historical files are not touched); every leaf is compared with the
             historical output. Each differing field must be one of the listed host fields, each with its reason;
  deposits   every deposited file of the 12 K20-21 rows and of the AJ11 references for 02498 and 02902, fetched from the
             deposit: member name, recorded digest and sha256 of the bytes must agree; each witness's cnf_sha256 must
             equal the deposited input's digest; each K20-21 witness must equal the log's witness_sha256; each
             certificate's named proof must be deposited (K20-21: by E21-01's later mapping);
  status     a completed K20-21 call (log result certified) is kept apart from an AJ11 file left by a killed call
             (timeout leftover, no credit);
  check      the existing checker on each distinct deposited witness, in a temporary directory.
No solver or producer is run; nothing is regenerated. Checkers are run serially.
Output: experiments/results/r24-03-deposit-portable/deposits.json
Run from the repository root: python3 -m experiments.claude_r24_03_deposit_portable
Written by Opus (Claude Opus 5.5) for todo.md task R24-03.
"""
from collections import Counter
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments import claude_q24_06_k2021_proofs as q06
from experiments import claude_q24_07_x251_unverified as q07
from experiments.claude_o23_01_proof_binding import ROOT

R = Path('experiments/results')
OUT = Path('experiments/results/r24-03-deposit-portable')
HIST = {
    'Q24-06': (q06, 'q24-06-k2021-proofs/proofs.json', 'a553df95'),
    'Q24-07': (q07, 'q24-07-x251-unverified/unverified.json', '23e7eebc'),
}
# Fields that read the producers' work files on the host, with the reason each is left out of the portable check.
HOST = {
    'Q24-06': {
        'rows[*].certificate.work_file': 'size, digest and mtime of SCRATCH/k2021/<tag>.cert.json: a host file',
        'rows[*].certificate.work_equals_logged': 'compares that host file with the log',
        'rows[*].proof.work_file': 'size, digest and mtime of SCRATCH/k2021/<tag>.rup: a host file',
        'rows[*].proof.work_equals_deposit': 'compares that host file with the deposit',
        'summary.certificate_equality.work_file_equals_logged': 'count of the host comparison above',
        'summary.proof_equality.deposit_equals_work_file': 'count of the host comparison above',
        'summary.proof_equality.work_file_mtimes': 'mtimes of the host files',
    },
    'Q24-07': {
        'inputs[*].aj11_work_files': 'SCRATCH/aj11/<id>__<arm>.* listing, digests and index membership: host files',
        'summary.aj11_work_files': 'count of those host files',
        'summary.aj11_work_files_in_index': 'count of host files equal to an indexed digest',
        'inputs[*].w6_cert_files': 'SCRATCH/w6/certs*/<id>* listing: host files (empty historically too)',
        'summary.w6_cert_files': 'count of that listing',
    },
}


def leaves(o, p=''):
    if isinstance(o, dict) and o:
        for k, v in o.items():
            yield from leaves(v, f'{p}.{k}' if p else k)
    elif isinstance(o, list) and o:
        for i, v in enumerate(o):
            yield from leaves(v, f'{p}[{i}]')
    else:
        yield p, o


def pattern(p):
    return re.sub(r'\[\d+\]', '[*]', p)


def owner(p, host):
    """the host field a leaf path belongs to, if any"""
    pp = pattern(p)
    return next((h for h in host if pp == h or pp.startswith(h + '.') or pp.startswith(h + '[')), None)


def rerun(name):
    mod, path, prefix = HIST[name]
    hb = (R / path).read_bytes()
    assert sha256(hb).hexdigest().startswith(prefix)
    with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as empty:
        assert not any(Path(empty).iterdir())
        mod.OUT = Path(out)
        with contextlib.redirect_stdout(io.StringIO()):
            mod.main(empty)
        new = json.loads((Path(out) / Path(path).name).read_bytes())
        assert not any(Path(empty).iterdir())
    assert (R / path).read_bytes() == hb
    old = dict(leaves(json.loads(hb)))
    now = dict(leaves(new))
    host = HOST[name]
    diff, equal, excluded = Counter(), 0, Counter()
    for p in sorted(set(old) | set(now)):
        h = owner(p, host)
        if h is not None:
            excluded[h] += 1
            if old.get(p, '<absent>') != now.get(p, '<absent>'):
                diff[h] += 1
            continue
        assert p in old and p in now and old[p] == now[p], (name, p, old.get(p), now.get(p))
        equal += 1
    return dict(historical=dict(path=f'{R}/{path}', sha256_prefix=prefix), repository_leaves_equal=equal,
                host_fields={h: dict(reason=host[h], leaves=excluded[h], differing=diff[h]) for h in host},
                host_leaves_excluded=sum(excluded.values()), host_leaves_differing=sum(diff.values())), new


def check(cnf, role, body, proof=None):
    checker = 'verify_model.py' if role == 'model.json' else 'verify_certificate_v11.py'
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / 'w.cnf').write_bytes(cnf)
        (d / f'w.{role}').write_bytes(body)
        if proof is not None:
            (d / proof[0]).write_bytes(proof[1])
        p = subprocess.run([sys.executable, '-I', str(ROOT / 'verifier' / checker), f'w.{role}'], cwd=d,
                           capture_output=True, text=True, timeout=600)
    first = (p.stdout.strip().splitlines() or [''])[-1 if role == 'cert.json' else 0]
    return dict(checker=checker, exit=p.returncode, out=re.sub(r'"cpu": [0-9.e-]+', '"cpu": <cpu>', first)[:120])


def k2021():
    log = json.loads((R / q06.LOG).read_bytes())['rows']
    e21 = {x['tag']: x for x in json.loads((R / 'e21-01-timer-deposit/index.json').read_bytes())['k20_21']}
    with tarfile.open(R / 'e21-01-timer-deposit/k20-21.tar.gz') as t:
        tar = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
    assert all(sha256(b).hexdigest() == n for n, b in tar.items())
    rows, checked = [], {}
    for i, r in enumerate(log):
        tag = f"{r['name']}_{r['run']}"
        e = e21[tag]
        files = []
        for role, f in sorted(e['files'].items()):
            b = tar.get(f['sha256'])
            files.append(dict(role=role, recorded=f['sha256'], deposited=b is not None,
                              bytes_sha256=sha256(b).hexdigest() if b is not None else None, binding=f['binding']))
        assert all(x['deposited'] and x['bytes_sha256'] == x['recorded'] for x in files)
        wrole = 'model.json' if 'model.json' in e['files'] else 'cert.json'
        w = json.loads(tar[e['files'][wrole]['sha256']])
        src = e['original_sha256']
        assert e['files']['cnf']['sha256'] == src and src.startswith(r['name'])
        assert w['cnf_sha256'] == src and r['witness_sha256'] == e['files'][wrole]['sha256']
        proof = None
        if wrole == 'cert.json':
            assert w['proof'] == f'{tag}.rup' and 'rup' in e['files']
            proof = (w['proof'], tar[e['files']['rup']['sha256']])
        key = (src, e['files'][wrole]['sha256'], proof[1] if proof else None)
        if key not in checked:
            checked[key] = check(tar[src], wrole, tar[e['files'][wrole]['sha256']], proof)
        rows.append(dict(at=f'{R}/{q06.LOG} $.rows[{i}]', tag=tag, source=src, witness_role=wrole,
                         log_result=r['result'], log_replay=r['replay'], status='completed call (log result certified)',
                         witness_sha256=e['files'][wrole]['sha256'], witness_cnf_sha256_equals_source=True,
                         logged_witness_equals_deposit=True,
                         proof=None if proof is None else dict(named=w['proof'], sha256=e['files']['rup']['sha256'],
                                                                binding=e['files']['rup']['binding']),
                         files=files, check=checked[key]))
    assert len(rows) == 12 and all(r['check']['exit'] == 0 for r in rows)
    return rows, len(checked)


def aj11():
    store = valid.Store()
    out, checked = [], {}
    for r in json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']:
        if r.get('w6_id') not in ('02498', '02902'):
            continue
        for x in r['refs']:
            files = []
            body = {}
            for role, d in sorted(x['roles'].items()):
                locs = x['deposits'][role]
                b = store.get(locs[-1])
                body[role] = b
                files.append(dict(role=role, recorded=d, location=locs[-1], deposited=b is not None,
                                  member_name=locs[-1].rpartition('!')[2],
                                  bytes_sha256=sha256(b).hexdigest() if b is not None else None))
            assert all(f['deposited'] and f['bytes_sha256'] == f['recorded'] == f['member_name'] for f in files)
            w = json.loads(body['cert.json'])
            assert x['roles']['cnf'] == r['source'] and w['cnf_sha256'] == r['source']
            assert x['timeout'] and x['run'] == 'AJ11' and not w.get('proof')
            key = (r['source'], x['roles']['cert.json'])
            if key not in checked:
                checked[key] = check(body['cnf'], 'cert.json', body['cert.json'])
            out.append(dict(w6_id=r['w6_id'], call=x['call'], source=r['source'], stage=r['stage'],
                            status='timeout leftover (file after a killed call, no credit)', index_status=x['status'],
                            certificate=dict(format=w.get('format'), kind=w.get('kind'), names_proof=w.get('proof')),
                            witness_cnf_sha256_equals_source=True, files=files, check=checked[key]))
    assert len(out) == 4 and len(checked) == 2 and all(o['check']['exit'] == 0 for o in out)
    return out, len(checked)


def main():
    reruns = {}
    for name in HIST:
        reruns[name], _ = rerun(name)
    k_rows, k_checked = k2021()
    a_rows, a_checked = aj11()
    summary = dict(
        reruns={k: dict(repository_leaves_equal=v['repository_leaves_equal'],
                        host_leaves_excluded=v['host_leaves_excluded'], host_leaves_differing=v['host_leaves_differing'])
                for k, v in reruns.items()},
        k20_21=dict(rows=len(k_rows), by_role=dict(Counter(r['witness_role'] for r in k_rows)),
                    deposited_files=sum(len(r['files']) for r in k_rows),
                    deposited_files_digest_equal=sum(f['bytes_sha256'] == f['recorded'] for r in k_rows for f in r['files']),
                    distinct_inputs=len({r['source'] for r in k_rows}), distinct_bundles_checked=k_checked,
                    status=dict(Counter(r['status'] for r in k_rows)),
                    proof_binding=sorted({r['proof']['binding'] for r in k_rows if r['proof']})),
        aj11=dict(references=len(a_rows), inputs=len({r['source'] for r in a_rows}),
                  deposited_files=sum(len(r['files']) for r in a_rows),
                  deposited_files_digest_equal=sum(f['bytes_sha256'] == f['recorded'] for r in a_rows for f in r['files']),
                  distinct_bundles_checked=a_checked, status=dict(Counter(r['status'] for r in a_rows))),
        completed_vs_timeout='K20-21: 12 completed calls; AJ11: 4 references to files left by killed calls (no credit)')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'deposits.json').write_text(json.dumps(dict(summary=summary, reruns=reruns, k20_21=k_rows, aj11=a_rows),
                                                  indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
