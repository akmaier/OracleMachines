"""Bind every matched run's artifact to the original CNF; retain certificates for the review."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,tarfile
from experiments.claude_x207_replay_v8 import replay
from verifier.verify_model import read_dimacs

def main(w):
    work=w/'paired-work'
    certs=work/'certs'
    rows=list(map(json.loads,(w/'paired/run.jsonl').open()))
    inventory=[]
    for r in rows:
        for arm in ('v7k22','v7k23'):
            trial=r[arm]
            if trial['result']!='certified':
                continue
            tag=r['neutral']+r['run']+'__'+arm
            src=certs/(tag+'.cnf')
            raw=src.read_bytes()
            assert sha256(raw).hexdigest()==r['sha256']
            assert raw==(work/'src'/(r['neutral']+'.cnf')).read_bytes()
            checked=replay(certs,tag,verifier='verifier/verify_certificate_v11.py')
            assert checked==trial['replay'] and checked in ('cert:ok','model:ok')
            art=certs/(tag+('.model.json' if checked=='model:ok' else '.cert.json'))
            obj=json.loads(art.read_bytes())
            assert obj['cnf_sha256']==r['sha256']
            if checked=='model:ok':
                true=set(obj['true'])
                assert all(any((v>0)==(abs(v) in true) for v in c) for c in read_dimacs(raw))
            inventory.append(dict(tag=tag,sha256=r['sha256'],evidence=sha256(art.read_bytes()).hexdigest(),checked=checked))
    with tarfile.open(w/'paired-evidence.tar.gz','w:gz') as archive:
        for row in inventory:
            for f in sorted(certs.glob(row['tag']+'.*')):
                archive.add(f,arcname=f.name)
    print(json.dumps(inventory,indent=1))
if __name__=='__main__':
    main(Path(sys.argv[1]))
