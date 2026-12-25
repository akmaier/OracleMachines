"""F25-06: independent check of the backup locations nominated by F25-05.
1. Bytes. Every role location F25-05 nominates for a replacement (`role=digest@deposit!member`) is read from its
   deposit in the repository; its stored size and stored sha256 must equal E25-01's members.tsv, and its content
   sha256 (after gunzip where stored gzip) must equal the role digest.
2. Verifiers. The 212 replacements fall into nine mechanisms (which file is lost, where the set is read instead, and
   whether it is the same answer or another). For one example of each, the nominated bytes alone are written to a
   temporary directory and the original verifier named by the set's receipt is run as the receipts ran it:
     models        python3 -I verifier/verify_model.py w.model.json            (w.cnf, w.model.json)
     certificates  python3 -I verifier/<receipt verifier> w.cert.json        (w.cnf, w.cert.json, the proof file under
                   the name the certificate gives)
     proofs        check_saved.check(row) with the Dec 16 proof-audit row     (E25-02's runner, imported unchanged)
   The example for the alternate model mechanism is 02156. Each example is linked to the earlier full replay receipt
   of the same set (F25-05's receipt column) and, where one exists, to E25-02 / E25-03's earlier backup replay.
3. Missing role. For 02780 the option without the y2018 bundle holds neither its cnf nor its certificate; v11 is run
   on the certificate without its cnf and must not accept.
Any source that cannot be read or checker that is missing is reported. No producer or solver is run.
Outputs: experiments/results/f25-06-backup-check/{member_bytes.tsv, backup_check.json}
Run from the repository root: python3 -m experiments.claude_f25_06_backup_check
Written by Opus (Claude Opus 5.5) for todo.md task F25-06.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

from experiments import claude_e25_02_extra_losses as E2

R = Path('experiments/results')
OUT = R / 'f25-06-backup-check'
PINS = {'f25-05-recovery-locations/locations.tsv': '61aaa8406521e3c55974a8de7dd2ff30f3e1d8a3fc95db742d881db50c155b01',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'e25-03-g22-11-pairs/pairs.json': '8ae990703d292876f1151ab2b259e7421473425429b115e51e73826a8859f9c3',
        'e25-02-extra-losses/extra_losses.json': '01a23740aea05890e858bf95a72f04f6849d606ea3b04b82554eeb8f7615c089'}
CHECKERS = {'verifier/verify_model.py': 'cbd3f75df903ec5a5f289d695518aa8dd636a550fad59baf16bb7d886ec01d96',
            'verifier/verify_certificate_v4.py': 'b01d51eba0d477ff42b8f36e87ee9dc6912a14c61033127d8f2beb39cd3a4e09',
            'verifier/verify_certificate_v11.py': 'ad4b7c15670109a7912c0b840f4e15a4872712d86848551ccc5b294c678ca52b',
            'experiments/results/cnf-opus-dec16-noon/check_saved.py':
                'e160e7bd83b9f9f8598eb77219816e59ce3075c409e4e37911b40d1a402a8e34'}
MODULE_E25_02 = 'fada6f6c3276b9be475917b589bf2aa0f8f3025c4c1ed2b2a25f3b974259887f'
ROOT = Path.cwd().resolve()


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def tsv(b):
    head, *body = b.decode().splitlines()
    keys = head.split('\t')
    return [dict(zip(keys, line.split('\t'))) for line in body]


class Deposits:
    """Members read from the deposit files, each file opened once."""
    def __init__(self):
        self.cache = {}

    def member(self, deposit, member):
        p = Path(deposit)
        if member == '-':
            return p.read_bytes()
        if deposit not in self.cache:
            with tarfile.open(p, 'r|*') as t:
                self.cache[deposit] = {i.name: t.extractfile(i).read() for i in t if i.isfile()}
        return self.cache[deposit][member]


def clean(out, tmp):
    out = out.replace(str(Path(tmp).resolve()), '<tmp>').replace(tmp, '<tmp>')
    return re.sub(r'"(cpu|seconds|time|elapsed)": [0-9.e-]+', r'"\1": "(not kept)"', out)


def run_cert(roles, verifier):
    """verifier on w.cert.json in a directory holding the given roles; the proof is written under the certificate's
    own `proof` name, as the receipts ran it"""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        if 'cnf' in roles:
            (base / 'w.cnf').write_bytes(roles['cnf'])
        cert = roles['cert.json']
        (base / 'w.cert.json').write_bytes(cert)
        name = json.loads(cert).get('proof')
        if 'rup' in roles:
            assert isinstance(name, str) and '/' not in name
            (base / name).write_bytes(roles['rup'])
        p = subprocess.run([sys.executable, '-I', str(ROOT / verifier), 'w.cert.json'], cwd=tmp,
                           capture_output=True, text=True, timeout=600)
        out = clean((p.stdout + p.stderr).strip(), tmp)
    if p.returncode == 0 and (out == 'ACCEPT' or out.endswith('"failed": 0}')):  # v11 prints ACCEPT, v4 a summary
        res = 'accepted'
    elif 'FileNotFoundError' in out or 'No such file' in out:
        res = 'unavailable'
    else:
        res = 'not accepted'
    lines = out.splitlines()
    return dict(result=res, rc=p.returncode, output=[x[:200] for x in (lines[:1] + lines[1:][-1:])])


def mechanism(r):
    om = r['omitted']
    deps = sorted({x.split('@', 1)[1].split('!', 1)[0] for x in r['roles'].split()} - {om})
    src = ('y2018 bundle' if 'k20-22-y2018' in om else 'K20-21 bundle' if 'k20-21.tar' in om else
           'D21-01 objects' if 'd21-01-deposit' in om else 'G22-02 successes' if 'successes' in om else
           'paired-evidence bundle' if 'paired-evidence' in om else 'loose random3 cnf' if om.endswith('.cnf') else
           'loose random3 proof' if om.endswith('.rup.gz') else om)
    via = ', '.join(sorted({'D21-05 objects' if 'd21-05' in d else 'D21-01 objects' if 'd21-01' in d else
                            'G22-11 bundles' if 'g22-11' in d else 'G22-02 leftovers' if 'leftovers' in d else
                            'Dec 14 source witnesses' if 'dec14-review' in d else
                            'paired-evidence bundle' if 'paired-evidence' in d else
                            'loose random3 file' if '/proofs/' in d else d for d in deps}))
    if src.startswith('loose random3') and 'G22-11' in via:
        src = 'loose random3 cnf or proof'
    return f"{r['outcome']}: {src} -> {via}"


def main():
    assert sha256(Path(E2.__file__).read_bytes()).hexdigest() == MODULE_E25_02
    unavailable = [c for c, h in CHECKERS.items() if not Path(c).exists() or sha256(Path(c).read_bytes()).hexdigest()
                   != h]
    assert not unavailable, unavailable
    rows = [r for r in tsv(pinned('f25-05-recovery-locations/locations.tsv')) if r['outcome'] != 'no replacement']
    members = {(m['deposit'], m['member']): m for m in tsv(pinned('e25-01-backup-index/members.tsv'))}
    manifest = {e['id']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    proof_rows = {json.loads(s)['id']: json.loads(s) for s in pinned('cnf-opus-dec16-noon/proof-audit.jsonl')
                  .decode().splitlines()}
    noon = json.loads(pinned('cnf-opus-dec23-noon-review/replay.json'))['records']
    extra = json.loads(pinned('cnf-opus-dec24-noon-review/extra.json'))
    early = json.loads(pinned('cnf-opus-dec25-early-review/audit.json'))['checked_alternatives']
    pairs = json.loads(pinned('e25-03-g22-11-pairs/pairs.json'))
    e2 = json.loads(pinned('e25-02-extra-losses/extra_losses.json'))
    assert len(rows) == 212

    def receipt(link):
        f, path = link.split(' ', 1)
        if f == 'cnf-opus-dec23-noon-review/replay.json':
            return noon[re.fullmatch(r"\$\.records\['([0-9a-f]+)'\]", path).group(1)]
        if f == 'cnf-opus-dec24-noon-review/extra.json':
            return extra[int(re.fullmatch(r'\$\[(\d+)\]', path).group(1))]
        if f == 'cnf-opus-dec25-early-review/audit.json':
            return early[int(re.fullmatch(r'\$\.checked_alternatives\[(\d+)\]\.checked', path).group(1))]['checked']
        if f == 'cnf-opus-dec16-noon/proof-audit.jsonl':
            n = int(path.split()[-1])
            return json.loads(pinned(f).decode().splitlines()[n - 1])
        raise KeyError(link)

    # 1. bytes of every nominated location
    dep = Deposits()
    checked, failures, byte_rows = {}, [], []
    for r in rows:
        for x in r['roles'].split():
            role, rest = x.split('=', 1)
            digest, loc = rest.split('@', 1)
            deposit, member = loc.split('!', 1)
            if (deposit, member) in checked:
                continue
            m = members[(deposit, member)]
            try:
                b = dep.member(deposit, member)
            except (OSError, KeyError, tarfile.TarError) as e:
                failures.append(dict(location=loc, error=type(e).__name__))
                continue
            c = gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b
            ok = (len(b) == int(m['stored_bytes']) and sha256(b).hexdigest() == m['stored_sha256'] and
                  sha256(c).hexdigest() == m['content_sha256'] == digest)
            checked[(deposit, member)] = ok
            byte_rows.append([deposit, member, role, digest, str(len(b)), 'equal' if ok else 'DIFFERS'])
    assert not failures and all(checked.values()), failures

    # 2. one example per mechanism with the original verifier
    groups = defaultdict(list)
    for r in rows:
        groups[mechanism(r)].append(r)
    examples = []
    for mech, rs in sorted(groups.items()):
        if any(r['id'] == '02156' for r in rs):
            ex = next(r for r in rs if r['id'] == '02156')
        else:
            ex = sorted(rs, key=lambda r: (-len(r['roles'].split()), r['id'], r['omitted']))[0]
        roles = {}
        for x in ex['roles'].split():
            role, rest = x.split('=', 1)
            digest, loc = rest.split('@', 1)
            deposit, member = loc.split('!', 1)
            b = dep.member(deposit, member)
            roles[role] = gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b
            assert sha256(roles[role]).hexdigest() == digest
        rec = receipt(ex['receipt'])
        assert {k: sha256(v).hexdigest() for k, v in roles.items()} == rec.get('hashes', {
            'cnf': rec.get('sha256'), 'rup': rec.get('proof_sha256')})
        e = manifest[ex['id']]
        if 'model.json' in roles:
            verifier = 'verifier/' + rec.get('verifier', 'verify_model.py')
            out = E2.run('model', roles, verifier=verifier)
        elif 'cert.json' in roles:
            verifier = 'verifier/' + rec['verifier']
            out = run_cert(roles, verifier)
        else:
            verifier = e['set']['verifier']
            out = E2.run('proofs', roles, proof_rows[ex['id']], ex['id'], verifier)
        assert verifier in CHECKERS, verifier
        assert out['result'] == 'accepted', (mech, out)
        earlier = [f for f, doc in (('e25-02-extra-losses/extra_losses.json', e2),
                                    ('e25-03-g22-11-pairs/pairs.json', pairs)) if f'"{ex["id"]}"' in json.dumps(doc)]
        examples.append(dict(mechanism=mech, rows=len(rs), originals=len({r['id'] for r in rs}), example=ex['id'],
                             verdict=e['verdict'], omitted=ex['omitted'], set=ex['set'],
                             roles={x.split('=', 1)[0]: x.split('@', 1)[1] for x in ex['roles'].split()},
                             verifier=verifier, verifier_sha256=CHECKERS[verifier], result=out['result'],
                             output=out['output'], earlier_full_replay_receipt=ex['receipt'],
                             earlier_backup_replay=earlier))

    # 3. missing role control for 02780
    e = manifest['02780']
    roles = {k: x['sha256'] for k, x in e['set']['roles'].items()}
    holders = defaultdict(set)
    for (d, mname), m in members.items():
        holders[m['content_sha256']].add(d)
    y2018 = str(R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz')
    left = {k: sorted(holders[d] - {y2018}) for k, d in roles.items()}
    assert left == {'cnf': [], 'cert.json': []}
    cert_loc = e['set']['roles']['cert.json']
    cert = dep.member(cert_loc['deposit'], cert_loc['member'])
    assert sha256(cert).hexdigest() == roles['cert.json']
    missing = run_cert({'cert.json': cert}, e['set']['verifier'])
    assert missing['result'] != 'accepted'
    full = run_cert({'cnf': dep.member(e['set']['roles']['cnf']['deposit'], e['set']['roles']['cnf']['member']),
                     'cert.json': cert}, e['set']['verifier'])
    assert full['result'] == 'accepted'
    control = dict(id='02780', omitted=y2018, holders_left=left, certificate_without_cnf=missing,
                   both_roles_from_the_y2018_bundle=full,
                   result='no replacement location; v11 does not accept the certificate without its cnf')

    OUT.mkdir(parents=True, exist_ok=True)
    head = ['deposit', 'member', 'role', 'content_sha256', 'stored_bytes', 'size_and_digests']
    (OUT / 'member_bytes.tsv').write_text('\n'.join('\t'.join(x) for x in [head] + byte_rows) + '\n')
    result = dict(task='F25-06', inputs=PINS, checkers=CHECKERS, e25_02_module=MODULE_E25_02,
                  replacements=len(rows), locations_read=len(byte_rows),
                  locations_by_deposit=dict(Counter(r[0] for r in byte_rows)),
                  bytes='every nominated location equals members.tsv (stored size, stored sha256) and the role digest',
                  unavailable=dict(sources=failures, checkers=unavailable),
                  mechanisms=examples, missing_role_control=control)
    (OUT / 'backup_check.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(locations=len(byte_rows), mechanisms=[(x['mechanism'], x['rows'], x['example'],
                                                                 x['result']) for x in examples],
                          control=control['result']), indent=1))


if __name__ == '__main__':
    main()
