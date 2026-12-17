"""Check the deposited evidence using the original input bytes. No search required."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'verifier'))
from verify_model import verify as verify_model


def check():
    rows = [json.loads(l) for panel in ('ag1','ac17') for l in (HERE / (panel+'.jsonl')).read_text().splitlines()]
    assert len(rows)==23 and len({(r['sha256'],r['arm']) for r in rows})==23
    counts = Counter()
    files = HERE / 'evidence'
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for row in rows:
            h = row['sha256']
            raw = gzip.decompress((files / (h+'.cnf.gz')).read_bytes())
            assert hashlib.sha256(raw).hexdigest()==h
            if row['result']=='timeout':
                counts['timeout_receipts']+=1
                continue
            assert row['result']=='certified' and row['answer'] is row['truth']
            (d/'case.cnf').write_bytes(raw)
            kind = 'model' if row['answer'] else 'cert'
            body = gzip.decompress((files / f"{h}_{row['arm']}.{kind}.json.gz").read_bytes())
            cert = json.loads(body)
            assert cert['cnf_sha256']==h
            path = d / f'case.{kind}.json'
            path.write_bytes(body)
            if kind=='model':
                assert verify_model(path)[0]
                cert['true']=[]
                path.write_text(json.dumps(cert))
                ok, why = verify_model(path)
                assert not ok and 'falsified' in why, why
                counts['false_models_rejected']+=1
            else:
                subprocess.run([sys.executable, str(ROOT/'verifier/verify_certificate_v11.py'),str(path)],
                               check=True,stdout=subprocess.DEVNULL)
            counts[kind]+=1
    return dict(counts)


if __name__=='__main__':
    print(json.dumps(check(), indent=2))
