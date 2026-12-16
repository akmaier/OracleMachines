"""Replay the immediate-parent comparison on four preselected X253 strata."""
from pathlib import Path
import random,json,hashlib,sys
from experiments import claude_ac2_x257_parent as test
from experiments import claude_x253_heldout13 as panel
from experiments import claude_x207_replay_v8 as verifier

def main(dest):
    rows=[json.loads(l) for l in open('experiments/results/ac2-x257-parent/run.jsonl')]
    selected=[next(r for r in rows if r['run']=='' and r['v7k23'].get('answer') is True and r['id'].startswith(f'random3__{n}_')) for n in (164, 200)]
    selected+= [next(r for r in rows if r['id']==sid) for sid in ('random3__164_15','random3__200_1')]
    assert len({r['id'] for r in selected})==4
    dest.mkdir(exist_ok=True)
    for pos,r in enumerate(selected):
        n,i=map(int,r['id'].split('__')[1].split('_'))
        rng=random.Random(f'x253:rand:{n}:{i}')
        source=panel.dimacs([tuple(v if rng.random()<0.5 else -v for v in rng.sample(range(1,n+1),3)) for _ in range(round(n*{164:4.,200:4.26}[n]))])
        assert hashlib.sha256(source).hexdigest()==r['sha256']
        path=dest/f'input{pos}.cnf'
        path.write_bytes(source)
        out={}
        for j,arm in enumerate(list(test.ARMS)[::1 if pos%2==0 else -1]):
            name=f'out{pos}_{j}'
            trial=test.call(arm,path,dest,name)
            if trial['result']=='certified':
                verify=verifier.replay(dest,name,verifier='verifier/verify_certificate_v11.py')
                assert (dest/(name+'.cnf')).read_bytes()==source
                assert verify in ('cert:ok','model:ok') and trial['answer']==(verify=='model:ok')
                trial['replay']=verify
            else:
                assert trial['result'] in ('timeout','abstain','declined'),trial
            out[arm]=trial
        print(json.dumps(dict(id=r['id'],sha256=r['sha256'],arms=out)),flush=True)
if __name__=='__main__':
    main(Path(sys.argv[1]))
