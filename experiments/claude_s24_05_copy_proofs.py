"""S24-05: proof provenance on the six cross-run copies (R24-05 / R24-08 'copy of another execution's witness').
Inputs (read only): I22-05's index and R24-05's witness_logs.json (pinned) for the six references; the Dec 16 noon
proof-audit.jsonl and proofs/<id>.cnf, <id>.rup.gz with random_proofs.py (a1bc459f9); D17-11's run.json and module
(4db3d0e6a); D17-P11's summary.json and module (617fe686f); G22-11's run.json, deposit.json and bundles.tar.gz
(5699471d8). Snippets asserted at those commits.
  compare    per input, independently: the original (proofs/<id>.cnf, the bundle's cnf, the audit's sha256, I22-05's
             source), the uncompressed proof (gunzip of the noon .rup.gz, the bundle's rup, the audit's proof_sha256,
             D17-P11's proof_sha256), and the certificate wrapper (the bundle's cert.json, rebuilt byte for byte from the
             writer's code: it holds the input digest and a proof file name, no proof digest);
  names      which files each execution names, and with which digests;
  controls   the unchanged verify_certificate_v11 on copies in a temporary directory: the d1711 bundle as deposited;
             a missing wrapper; a borrowed wrapper of another input; the d1711 wrapper over the noon proof bytes.
No producer or solver is run.
Output: experiments/results/s24-05-copy-proofs/copy_proofs.json
Run from the repository root: python3 -m experiments.claude_s24_05_copy_proofs
Written by Opus (Claude Opus 5.5) for todo.md task S24-05.
"""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = Path('experiments/results/s24-05-copy-proofs')
NOON = 'cnf-opus-dec16-noon'
BUNDLE = 'g22-11-aj5-replication/bundles.tar.gz'
PINS = {'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'r24-05-witness-logs/witness_logs.json': '00819f41b0c7131d096ef1833fd134d696aa308eb3fcceb5a9abee494ed8bc36'}
IDS = ('random3__164_15', 'random3__200_22', 'random3__200_24')
WRITERS = {
    'cnf-opus-dec16-noon': (f'{R}/{NOON}/random_proofs.py', 'a1bc459f9', (
        "(dest / (sid+'.rup.gz')).write_bytes(gzip.compress(proof,mtime=0))", "(dest / (sid+'.cnf')).write_bytes(raw)",
        "return dict(id=sid, sha256=digest, proof_sha256=hashlib.sha256(proof).hexdigest(), lines=len(lines),")),
    'd1711': ('experiments/claude_d17_11_mutations.py', '4db3d0e6a', (
        "lines = [[int(x) for x in ln.split()[:-1]] for ln in gzip.decompress((NOON / 'proofs' / 'random3__164_15.rup.gz').read_bytes()).decode().splitlines() if ln.strip() and not ln.startswith('c')]",
        "(work / f'unsat_{tag}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\\n' for c in pl))",
        "(work / f'unsat_{tag}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'unsat_{tag}.rup')))",
        "out[f'unsat_{tag}'] = dict(cnf_sha256=h, lines=len(pl), **check_cert(work / f'unsat_{tag}.cert.json'))")),
    'd17p11': ('experiments/claude_d17_p11_ac1.py', '617fe686f', (
        "rup = gzip.decompress((P / f'{i}.rup.gz').read_bytes())", "(work / f'{i}.rup').write_bytes(rup)",
        "(work / f'{i}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='rup', proof=f'{i}.rup')))",
        "C.append(dict(id=i, sha256=hashlib.sha256(raw).hexdigest(), proof_sha256=hashlib.sha256(rup).hexdigest(),")),
}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def h(b):
    return sha256(b).hexdigest()


def v11(cert):
    pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(cert)], capture_output=True, text=True)
    err = pr.stderr.strip().splitlines()
    return dict(exit=pr.returncode, stdout=pr.stdout.strip()[:120], exception=err[-1].split(':')[0] if err else None)


def main():
    for who, (path, rev, snips) in WRITERS.items():
        code = git('show', f'{rev}:{path}')
        assert all(s in code for s in snips), who
        assert git('log', '-1', '--format=%h', '--', path).strip() == rev, who
    ix = pinned('i22-05-aggregate-index/index.json')
    r5 = pinned('r24-05-witness-logs/witness_logs.json')
    copies = [(run, row) for run in ('d1711', 'd17p11', 'g22-11-aj5-replication') for row in r5['runs'][run]['rows']
              if row['bound_roles']]
    assert len(copies) == 6
    refs = {(x['run'], x['call']): (r['source'], x) for r in ix['rows'] for x in r['refs']}
    audit = {r['id']: r for r in map(json.loads, (R / NOON / 'proof-audit.jsonl').read_text().splitlines())}
    p11 = {c['id']: c for c in json.loads((R / 'd17-p11-ac1/summary.json').read_text())['C']}
    m11 = json.loads((R / 'd17-11-mutations/run.json').read_text())
    dep = {e['source']: e for e in json.loads((R / 'g22-11-aj5-replication/deposit.json').read_text())['entries']}
    with tarfile.open(R / BUNDLE) as t:
        obj = {m.name: t.extractfile(m).read() for m in t.getmembers()}

    inputs = {}
    for i in IDS:
        cnf = (R / NOON / 'proofs' / f'{i}.cnf').read_bytes()
        gz = (R / NOON / 'proofs' / f'{i}.rup.gz').read_bytes()
        proof = gzip.decompress(gz)
        e = dep[i]
        bc, bw, bp = (obj[e['files'][k]['sha256']] for k in ('cnf', 'cert.json', 'rup'))
        wrapper = json.loads(bw)
        writer = 'd1711' if e['witness'].startswith('SCRATCH/d1711/') else 'd17p11'
        stem = e['files']['cert.json']['name'][:-len('.cert.json')]
        rebuilt = json.dumps(dict(format='oracle-cert-1', cnf_sha256=h(cnf), kind='rup', proof=f'{stem}.rup')).encode()
        a = audit[i]
        inputs[i] = dict(
            original=dict(noon_cnf=h(cnf), bundle_cnf=h(bc), audit_sha256=a['sha256'], equal=h(cnf) == h(bc) == a['sha256']),
            proof=dict(noon_gunzip=h(proof), noon_gzip_file=h(gz), bundle_rup=h(bp), audit_proof_sha256=a['proof_sha256'],
                       d17p11_proof_sha256=p11.get(i, {}).get('proof_sha256'), bytes=len(proof),
                       equal=h(proof) == h(bp) == a['proof_sha256'] and p11.get(i, {}).get('proof_sha256') in (None, h(proof)),
                       lines_audit=a['lines'], lines_d1711=m11['unsat_valid']['lines'] if writer == 'd1711' else None),
            wrapper=dict(sha256=h(bw), bytes=len(bw), fields=sorted(wrapper), proof_named=wrapper['proof'],
                         cnf_sha256_is_input=wrapper['cnf_sha256'] == h(cnf),
                         holds_a_proof_digest=any(len(str(v)) == 64 and v != h(cnf) for v in wrapper.values()),
                         rebuilt_from_writer_code_equal=rebuilt == bw, writer=writer, found_at=e['witness']))
        x = inputs[i]
        assert x['original']['equal'] and x['proof']['equal'] and x['wrapper']['rebuilt_from_writer_code_equal']
        assert x['wrapper']['cnf_sha256_is_input'] and not x['wrapper']['holds_a_proof_digest']
    refs6 = []
    for run, row in copies:
        src, x = refs[(run, row['call'])]
        i = next(k for k in IDS if inputs[k]['original']['noon_cnf'] == src)
        assert x['roles']['rup'] == inputs[i]['proof']['noon_gunzip'] and x['roles']['cert.json'] == inputs[i]['wrapper']['sha256']
        refs6.append(dict(run=run, call=row['call'], input=i, bound=row['bound_roles'], unbound=row['unbound_roles'],
                          evidence=x['evidence'], result=x['result']))

    names = {
        'cnf-opus-dec16-noon (Dec 16, a1bc459f9)': dict(
            writes='DEST/<id>.rup.gz (gzip of the proof), DEST/<id>.cnf; committed as proofs/',
            record='proof-audit.jsonl: id, sha256 (input), proof_sha256 (uncompressed proof), lines, checked',
            wrapper=None),
        'D17-11 (Dec 19, 4db3d0e6a)': dict(
            writes='WORK/unsat_valid.{cnf,rup,cert.json} from proofs/random3__164_15.*; the proof re-serialized line by line',
            record='d17-11-mutations/run.json unsat_valid: cnf_sha256, lines, returncode, output; no proof or wrapper digest',
            wrapper='oracle-cert-1 naming unsat_valid.rup'),
        'D17-P11 (Dec 19, 617fe686f)': dict(
            writes='WORK/<id>.{cnf,rup,cert.json} for random3__200_22 and random3__200_24; the proof gunzipped unchanged',
            record='d17-p11-ac1/summary.json C: id, sha256, proof_sha256, proof_matches_audit, checker sha256, returncode; '
                   'no wrapper digest',
            wrapper='oracle-cert-1 naming <id>.rup'),
        'G22-11 (Dec 22, 5699471d8)': dict(
            writes='bundles.tar.gz: the files it found under SCRATCH/d1711 and SCRATCH/d17p11, named by digest',
            record='deposit.json: witness path, file names, size and sha256 of each, measured when found',
            wrapper='copies; writes none'),
    }

    # controls with the unchanged checker
    controls = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        e = dep['random3__164_15']
        put = lambda d, name, b: (d.mkdir(exist_ok=True), (d / name).write_bytes(b))
        d = td / 'deposited'
        for k in ('cnf', 'cert.json', 'rup'):
            put(d, e['files'][k]['name'], obj[e['files'][k]['sha256']])
        controls['d1711 bundle as deposited'] = v11(d / 'unsat_valid.cert.json')
        d = td / 'missing'
        put(d, 'unsat_valid.cnf', obj[e['files']['cnf']['sha256']])
        put(d, 'unsat_valid.rup', obj[e['files']['rup']['sha256']])
        controls['missing wrapper (cnf and proof only)'] = v11(d / 'unsat_valid.cert.json')
        d = td / 'borrowed-other'
        o = dep['random3__200_24']
        put(d, 'random3__200_24.cnf', obj[o['files']['cnf']['sha256']])
        put(d, 'random3__200_24.rup', obj[o['files']['rup']['sha256']])
        put(d, 'random3__200_24.cert.json', obj[dep['random3__200_22']['files']['cert.json']['sha256']])
        put(d, 'random3__200_22.rup', obj[o['files']['rup']['sha256']])
        controls['borrowed wrapper of another input (200_22 wrapper over 200_24 files)'] = v11(d / 'random3__200_24.cert.json')
        d = td / 'borrowed-same'
        put(d, 'unsat_valid.cnf', (R / NOON / 'proofs' / 'random3__164_15.cnf').read_bytes())
        put(d, 'unsat_valid.rup', gzip.decompress((R / NOON / 'proofs' / 'random3__164_15.rup.gz').read_bytes()))
        put(d, 'unsat_valid.cert.json', obj[e['files']['cert.json']['sha256']])
        controls['d1711 wrapper over the noon cnf and gunzipped noon proof'] = v11(d / 'unsat_valid.cert.json')
    c = list(controls.values())
    assert c[0]['exit'] == 0 and c[3]['exit'] == 0 and c[1]['exit'] != 0 and c[2]['exit'] != 0

    out = dict(inputs=inputs, references=refs6, names=names, controls=controls, reading=dict(
        proof='the uncompressed proof bytes of all three inputs equal the noon proof_sha256 written by the call that '
              'found them (random_proofs.py, Dec 16): the binding R24-05 counted is real and is the only one',
        original='the input bytes agree across the noon proofs/, the bundle and the audit',
        wrapper='each wrapper is the 4-field oracle-cert-1 JSON that D17-11 or D17-P11 wrote three days later; it is '
                'rebuilt byte for byte from the input digest and a file name, holds no proof digest, and its digest '
                'was first recorded by G22-11 when it found the file (Dec 22)',
        checker='v11 accepts the wrapper over the noon proof and rejects a wrapper of another input; with the wrapper '
                'missing it exits non-zero like a rejection, so an exit code alone cannot separate the two'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'copy_proofs.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(inputs={k: dict(original=v['original']['equal'], proof=v['proof']['equal'],
                                          wrapper=(v['wrapper']['writer'], v['wrapper']['rebuilt_from_writer_code_equal']))
                                  for k, v in inputs.items()}, controls=controls), indent=1))


if __name__ == '__main__':
    main()
