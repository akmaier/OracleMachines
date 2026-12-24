"""R24-06: the four historical AG1 model reports (02535, 03116, 03171, 03189).
Inputs (read only): the AG1 producer experiments/claude_ag1_complement_ledger.py at its result commit 7efa77aa1 (the
pinned revision; ledger and summary asserted equal to HEAD); the named records for the four inputs: AG1's ledger.jsonl
rows and summary.json, W6's table rows, I22-05's rows, P24-08's categories (pinned); as the retained positive example a
K20-21 model row with E21-01's k20-21.tar.gz.
  code       where the producer writes each model it checked, what the child process prints, and whether any code
             path records the location, records a digest, embeds the model, or deletes the file;
  records    the same detector on every named record of the four inputs: full digests other than the input's (a model
             digest), embedded assignments ('true' lists or 'model' objects), and file references (strings naming a
             .model.json, a temporary directory, or a WORK/certs tag);
  positive   the detector on a K20-21 model row: its witness_sha256 must resolve to deposited bytes whose cnf_sha256 is
             the input; the same row with that field removed must give nothing (control);
  deletion   'no recorded path' is kept apart from 'deleted': the code never removes the directory, and no record
             states whether it still exists; no host search is made.
No solver, producer or checker is run.
Output: experiments/results/r24-06-ag1-models/models.json
Run from the repository root: python3 -m experiments.claude_r24_06_ag1_models
Written by Opus (Claude Opus 5.5) for todo.md task R24-06.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = Path('experiments/results/r24-06-ag1-models')
REV = '7efa77aa1'
PRODUCER = 'experiments/claude_ag1_complement_ledger.py'
IDS = ('02535', '03116', '03171', '03189')
P8 = ('p24-08-unknowns/unknowns.json', '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b')
CODE = {
    'offline model written': "td = Path(tempfile.mkdtemp())\n        (td / 'z.cnf').write_bytes(raw)\n        (td / 'z.model.json').write_text(",
    'offline model checked': "ok = VM.verify(td / 'z.model.json')[0]",
    'offline child prints': "print(json.dumps(dict(result='SAT' if ok else 'model rejected', checked=ok, wall=wall)))",
    'route model written': "(td / 'm.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))",
    'route temp directory': "td = Path(tempfile.mkdtemp())",
    'route child prints': "return out(result='SAT' if ok else 'model rejected', checked=ok)",
    'totalizer stage writes into the same directory': "r = AF12.structural(raw, h, td, 't', lambda **kw: said.append(kw))",
    'parent keeps only the last event': "return dict(ev[-1], child_cpu=cpu)",
    'portfolio work files': "nm = f\"{it['id']}__{a}\"",
}
DELETERS = ('rmtree', 'unlink', 'TemporaryDirectory', 'os.remove', '.rmdir', 'cleanup')
HEX = re.compile(r'[0-9a-f]{64}')
FILE = re.compile(r'(\.model\.json|/tmp|tmp[0-9a-z_]{6,}|mkdtemp|/T/|/certs/|__v7k)')


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def detect(rec, source, known_inputs):
    """model digests, embedded models and file references in one record"""
    found = dict(model_digest=[], embedded_model=[], file_reference=[])

    def walk(o, p):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == 'true' and isinstance(v, list) and all(isinstance(x, int) for x in v):
                    found['embedded_model'].append(p + '.true')
                elif k == 'model' and isinstance(v, (dict, list)):
                    found['embedded_model'].append(p + '.model')
                walk(v, f'{p}.{k}')
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{p}[{i}]')
        elif isinstance(o, str):
            for d in HEX.findall(o):
                if d != source and d not in known_inputs:
                    found['model_digest'].append(dict(path=p, digest=d))
            if FILE.search(o):
                found['file_reference'].append(dict(path=p, value=o if len(o) < 140 else o[:137] + '...'))
    walk(rec, '$')
    return found


def main():
    code = git('show', f'{REV}:{PRODUCER}')
    lines = {k: code[:code.index(s)].count('\n') + 1 for k, s in CODE.items() if s in code}
    assert lines.keys() == CODE.keys(), set(CODE) - set(lines)
    deleters = {d: d in code for d in DELETERS}
    assert not any(deleters.values())
    for p in ('ag1-complement-ledger/ledger.jsonl', 'ag1-complement-ledger/summary.json'):
        assert git('show', f'{REV}:{R}/{p}', text=False) == (R / p).read_bytes(), p
    b = (R / P8[0]).read_bytes()
    assert sha256(b).hexdigest() == P8[1]
    p8 = {m['id']: m for m in json.loads(b)['misses'] if m['id'] in IDS}
    assert len(p8) == 4
    ledger = {r['id']: r for r in map(json.loads, (R / 'ag1-complement-ledger/ledger.jsonl').read_text().splitlines())}
    summary = json.loads((R / 'ag1-complement-ledger/summary.json').read_bytes())
    w6 = {r['id']: r for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    i05 = {r['source']: r for r in json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']}
    known = {r['bytes_sha256'] for r in w6.values()}
    inputs = []
    for i in IDS:
        row = ledger[i]
        src = row['sha256']
        assert src == p8[i]['source'] == w6[i]['bytes_sha256'] and row['truth'] is True
        named = {'AG1 ledger row': row, 'AG1 summary (entries naming the id)': [x for x in summary.get('remainder', []) if x[0] == i],
                 'W6 table row': w6[i], 'I22-05 row': i05.get(src), 'P24-08 entry': p8[i]}
        det = {k: detect(v, src, known) for k, v in named.items() if v is not None}
        models = {'offline z3': dict(result=row['offline']['result'], checked=row['offline'].get('checked'),
                                     written='tempfile.mkdtemp()/z.model.json', recorded_fields=sorted(row['offline']))}
        for route, v in row['isolated'].items():
            if v['result'] == 'SAT' or v['result'].startswith('matching:model'):
                models[f'isolated {route}'] = dict(result=v['result'], checked=v.get('checked'),
                                                   written='tempfile.mkdtemp()/' + ('m.model.json' if route == 'matching' else 't.* (AF12 structural stage)'),
                                                   recorded_fields=sorted(v))
        inputs.append(dict(
            id=i, source=src, name=row['name'], category=p8[i]['category'], models=models,
            input_path_recorded=row['path'], i22_05=dict(stage=i05[src]['stage'], refs=len(i05[src]['refs'])) if src in i05 else None,
            detector=det,
            model_digest=sum(len(d['model_digest']) for d in det.values()),
            embedded_model=sum(len(d['embedded_model']) for d in det.values()),
            model_file_reference=[x for d in det.values() for x in d['file_reference'] if not x['value'].endswith(f'{i}.cnf')],
            portfolio=dict((a, v['result']) for a, v in row['portfolio'].items())))
    assert all(x['model_digest'] == 0 and x['embedded_model'] == 0 and not x['model_file_reference'] for x in inputs)
    # retained positive example: a K20-21 model row and its deposited model
    k21 = json.loads((R / 'k20-21-r1908-fresh/run.json').read_bytes())['rows']
    pos = next(r for r in k21 if r['replay'] == 'model:ok')
    man = {m['name']: m['sha256'] for m in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())}
    psrc = man[pos['name']]
    with tarfile.open(R / 'e21-01-timer-deposit/k20-21.tar.gz') as t:
        tar = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
    d = detect(pos, psrc, set(man.values()))
    assert [x['path'] for x in d['model_digest']] == ['$.witness_sha256']
    body = tar[d['model_digest'][0]['digest']]
    assert sha256(body).hexdigest() == pos['witness_sha256']
    m = json.loads(body)
    assert m['format'] == 'oracle-model-1' and m['cnf_sha256'] == psrc
    control = detect({k: v for k, v in pos.items() if k != 'witness_sha256'}, psrc, set(man.values()))
    assert not any(control.values())
    positive = dict(row=f"{R}/k20-21-r1908-fresh/run.json name {pos['name']} run {pos['run']}", source=psrc,
                    detected=d, deposit=f'{R}/e21-01-timer-deposit/k20-21.tar.gz!{pos["witness_sha256"]}',
                    deposit_bytes_match=True, model_cnf_sha256_is_input=True,
                    control_without_witness_sha256=control)
    out = dict(
        revision=REV, producer=PRODUCER, code_lines=lines, code=CODE,
        deletion_in_code=deleters,
        reading=dict(
            recorded_path='none: the temporary directory is created inside the child and never printed; the parent keeps '
                          'only the last event (result, checked, wall or cpu) plus child_cpu',
            recorded_digest='none: no record of the four inputs holds a full digest other than the input\'s',
            embedded_model='none: no record holds an assignment',
            deletion='not shown: the producer has no removal call (rmtree, unlink, TemporaryDirectory, os.remove, '
                     'rmdir, cleanup), so the files were left in the system temporary directory; no record says '
                     'whether they still exist, and no host search was made'),
        inputs=inputs, positive_example=positive)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'models.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(code_lines=lines, deletion_in_code=deleters,
                          inputs={x['id']: dict(models={k: v['result'] for k, v in x['models'].items()},
                                                digest=x['model_digest'], embedded=x['embedded_model'],
                                                refs=len(x['model_file_reference'])) for x in inputs},
                          positive=positive['detected']['model_digest']), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
