"""Recheck immutable input bytes, models and proofs without rerunning the portfolios."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'verifier'))
import verify_model
import verify_certificate_v11

DATA = HERE/'evidence'


def unpack(name):
    return gzip.decompress((DATA/(name+'.gz')).read_bytes())


def check():
    records = [json.loads(s) for s in (HERE/'runs.jsonl').read_text().splitlines()]
    assert len(records)==len({(r['panel'],r['sha256'],r['arm']) for r in records})==26
    counts = Counter()
    by_panel = {}
    control_h = next(r['sha256'] for r in records if r['original_label']=='00ee162b0ea2544e')
    control = unpack(control_h+'.cnf')
    assert hashlib.sha256(control).hexdigest()==control_h
    for r in records:
        raw = unpack(r['sha256']+'.cnf')
        assert hashlib.sha256(raw).hexdigest()==r['sha256']
        panel = by_panel.setdefault(r['panel'],{})
        panel.setdefault(r['arm'],[])
        if r['result']=='timeout':
            assert r['exit_code'] in {-9,-24,137,152}
            counts['timeout_receipts']+=1
            continue
        assert r['result']=='verified' and r['exit_code']==0
        assert abs(r['worker_cpu'] + r['check_cpu'] - r['total_cpu']) < 0.0002
        assert r['within_ten_with_check'] == (r['total_cpu'] <= 10)
        prefix = r['sha256'][:16]+'_'+r['panel']+'_'+r['arm']
        ext = '.model.json' if r['truth'] else '.cert.json'
        cert = json.loads(unpack(prefix+ext))
        assert cert['cnf_sha256']==r['sha256']
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            path = d/(prefix+ext)
            path.write_text(json.dumps(cert))
            src = d/(prefix+'.cnf')
            src.write_bytes(raw)
            if r['truth']:
                assert verify_model.verify(path)[0]
                cert['true']=[]
                path.write_text(json.dumps(cert))
                ok, why = verify_model.verify(path)
                assert not ok and 'falsified' in why
                counts['models']+=1
                counts['false_models_rejected']+=1
            else:
                assert cert['kind']=='rup' and cert['proof']==prefix+'.rup'
                proof = unpack(cert['proof'])
                assert proof.strip()==b'0'
                (d/cert['proof']).write_bytes(proof)
                assert verify_certificate_v11.verify(path)[0]
                src.write_bytes(control)
                cert['cnf_sha256']=control_h
                path.write_text(json.dumps(cert))
                ok, why = verify_certificate_v11.verify(path)
                assert not ok and 'hash' not in why.lower(),why
                counts['proofs']+=1
                counts['false_refutations_rejected']+=1
        counts['accepted_within_10_including_check']+=r['within_ten_with_check']
        if r['within_ten_with_check']:
            panel[r['arm']].append(r['original_label'])
    return dict(records=len(records),distinct_sources=len({r['sha256'] for r in records}),
                checks=dict(counts),accepted_sources=by_panel)


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
