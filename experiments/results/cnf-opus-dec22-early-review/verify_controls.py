"""Replay the seven saved subset comparisons from the repository root."""
from pathlib import Path
import json,shutil,itertools,concurrent.futures
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from experiments import claude_g22_08_portable_subset as g

def verify(w):
    wrap=w/'wrap.py'
    wrap.write_text(g.WRAP)
    j=json.loads((g.G03/'joint.json').read_text())
    d=json.loads((g.G03/'deps.json').read_text())
    base=[r['path'] for r in d['required']]
    groups=[x['files'] for x in j['groups'] if not x['removing_the_group']['ok']]
    assert len(base)==29 and list(map(len,groups))==[2,2]
    cases={'required':base, 'omit_first_pair':base+[groups[1][0]],'omit_second_pair':base+[groups[0][0]]}
    for i,pair in enumerate(itertools.product(*groups)):
        cases['pair_choice_'+str(i)]=base+list(pair)
    def run(item):
        key,paths=item
        arm=w/key
        for p in paths:
            (arm/p).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(p,arm/p)
        g.commit(arm)
        res=g.run_arm(arm,str(wrap))
        print(key,res['verdict'],(res.get('summary_sha256') or '-')[:12],flush=True)
        return key,dict(paths=len(paths),files=sorted(set(paths)-set(base)),verdict=res['verdict'],summary_sha256=res.get('summary_sha256'),reason=res.get('reason'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results=dict(pool.map(run,cases.items()))
    assert results == json.loads(Path(__file__).with_name('portable-controls.json').read_bytes())

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp))
