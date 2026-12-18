"""Replay the reported AS10 panel and the five AR6 first-run differences."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / 'experiments/results'
sys.path.insert(0, str(ROOT))
from experiments import claude_ac17_lineages as ac17
from experiments import claude_ak12_graceful_cycles as ak12
from experiments import claude_am4_knights_tour as am4
from experiments import claude_an11_magic as an11
from experiments import claude_ap4_nonogram as ap4
from experiments import claude_ar6_v7k24 as ar6
from experiments import claude_as10_up_front_100k as as10


def rows(panel):
    return [json.loads(s) for s in (RESULTS/panel/'run.jsonl').read_text().splitlines()]


def decisions(row, arms):
    answers = []
    for arm in arms:
        entry = row[arm]
        if entry['result'] == 'timeout':
            answers.append(False)
        else:
            assert entry['result'] == 'certified' and entry['answer'] is row['truth']
            assert entry['replay'] == ('model:ok' if entry['answer'] else 'cert:ok')
            answers.append(True)
    return tuple(answers)


def selected():
    base, cand = 'v7k23', 'v7k24'
    ar = rows('ar6-v7k24')
    first = {r['name']: r for r in ar if r['run']==''}
    assert len(first)==sum(r['run']=='' for r in ar)==134
    diff = {k for k,r in first.items() if len(set(decisions(r,(base,cand))))==2}
    assert len(diff)==5
    paired = Counter(decisions(r,(base,cand)) for r in first.values())
    for name in diff:
        assert {r['run'] for r in ar if r['name']==name}=={'','_r0','_r1'}
    assert len(ar)==len(first)+2*len(diff)
    stable = [name for name in sorted(diff) if all(decisions(r,(base,cand))==(False,True)
              for r in ar if r['name']==name)]
    large = rows('as10-up-front-100k')
    names = {r['name'] for r in large}
    assert len(large)==3*len(names)==18
    for name in names:
        assert {r['run'] for r in large if r['name']==name}=={0,1,2}
    pairs = Counter(decisions(r,(base,'v7k25g')) for r in large)
    return diff, names, dict(ar6_initial={str(k):v for k,v in paired.items()}, ar6_stable=stable,
                             as10_archived_pairs={str(k):v for k,v in pairs.items()})


def regenerate(work, names):
    paths = {}
    for family, directory, mod in [('ak12','ak12-graceful-cycles',ak12),('am4','am4-knights-tour',am4),
                                   ('an11','an11-magic',an11),('ap4','ap4-nonogram',ap4)]:
        manifest = json.loads((RESULTS/directory/'manifest.json').read_bytes())
        by_hash = {r['canonical_sha256']: r for r in manifest}
        for meta, cnf in mod.instances():
            ch = hashlib.sha256(ac17.dimacs(cnf)).hexdigest()
            row = by_hash[ch]
            if row['name'] not in names:
                continue
            raw = ac17.dimacs(ac17.blind(cnf, f'{family}:blind:{ch}'))
            h = hashlib.sha256(raw).hexdigest()
            assert h == row['sha256']
            p = work/(h+'.cnf')
            p.write_bytes(raw)
            paths[row['name']] = (p,row['truth'])
    magic = an11.magic(6)
    ch = hashlib.sha256(ac17.dimacs(magic)).hexdigest()
    raw = ac17.dimacs(ac17.blind(magic, f'aq8:blind:{ch}'))
    h = hashlib.sha256(raw).hexdigest()
    assert h[:16]==json.loads((RESULTS/'aq8-magic-lux/run.json').read_bytes())['source']
    p = work/(h+'.cnf')
    p.write_bytes(raw)
    paths['magic6'] = (p,True)
    assert paths.keys()==names
    return paths


def cpu_used():
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return u.ru_utime+u.ru_stime


def worker_limit():
    resource.setrlimit(resource.RLIMIT_CPU, (10,11))


def replay(work, source, arm, module, truth, panel):
    tag = source.stem[:16]+'_'+panel+'_'+arm
    folder = Path(tempfile.mkdtemp(prefix=tag+'_',dir=work))
    before = cpu_used()
    cmd = [sys.executable,'-W','ignore','-m',module,'one',str(source),'None',str(folder),tag]
    proc = subprocess.run(cmd,cwd=ROOT,preexec_fn=worker_limit,text=True,capture_output=True)
    worker = cpu_used()-before
    events = [json.loads(s) for s in proc.stdout.splitlines() if s.startswith('{')]
    final = next((e for e in events if 'final' in e),None)
    rec = dict(panel=panel,sha256=source.stem,arm=arm,truth=truth,worker_cpu=round(worker,4),
               exit_code=proc.returncode,artifact_dir=folder.name)
    if final is None:
        assert proc.returncode in {-9,-24,137,152}, proc.stderr[-250:]
        return dict(rec,result='timeout')
    assert proc.returncode==0 and final['final']=='certified' and final['answer'] is truth
    raw = (folder/(tag+'.cnf')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==source.stem and raw==source.read_bytes()
    kind = 'model' if truth else 'cert'
    file = folder/(tag+'.'+kind+'.json')
    assert json.loads(file.read_bytes())['cnf_sha256']==source.stem
    checker = 'verify_model.py' if truth else 'verify_certificate_v11.py'
    before = cpu_used()
    subprocess.run([sys.executable,str(ROOT/'verifier'/checker),str(file)],check=True,
                   capture_output=True)
    checking = cpu_used()-before
    return dict(rec,result='verified',route=final['route'],emission_cpu=final['cpu'],
                check_cpu=round(checking,4),total_cpu=round(worker+checking,4),
                within_ten_with_check=(worker+checking <= 10))


def main(work):
    diff, names, summary = selected()
    work.mkdir(parents=True,exist_ok=True)
    paths = regenerate(work,diff|names)
    print(json.dumps(summary),file=sys.stderr,flush=True)
    for panel, subset, arms in [('as10',names,as10.ARMS),('ar6',diff,ar6.ARMS)]:
        for i, label in enumerate(sorted(subset)):
            source, truth = paths[label]
            order = list(arms) if i%2==0 else list(reversed(arms))
            for arm in order:
                row = replay(work,source,arm,arms[arm],truth,panel)
                print(json.dumps(dict(original_label=label,**row)),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('--repeat-magic',action='store_true',
                        help='Repeat the remaining AR6 difference after the main replay.')
    args = parser.parse_args()
    if args.repeat_magic:
        source, = args.work.glob('d304bd01c7ab5982*.cnf')
        for i, arms in enumerate([('v7k24','v7k23'),('v7k23','v7k24')],1):
            for arm in arms:
                row = replay(args.work,source,arm,ar6.ARMS[arm],True,f'ar6r{i}')
                print(json.dumps(dict(original_label=source.stem[:16],**row)),flush=True)
    else:
        main(args.work)
