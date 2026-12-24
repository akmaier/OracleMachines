"""S24-07: the two former 'in-run check only' labels, 02780 and abd18d3ca409479a.
Inputs (read only): L22-04's selection, I22-05's index, R24-08's reconcile and P24-08's misses (pinned); a named list of
records, each with its first commit:
  original  the tables that name the full input digest before the run (W6, AG1 ledger, R19-08 manifest) and the
            deposits that hold the bytes (E21-01's bundles, members hashed here);
  answer    the execution record that holds the witness digest (K20-21) and the deposit that holds the witness bytes;
  replay    later records of an independent check: E21-02 (the deposit, extracted, checked in a separate process),
            F21-03, the Dec 23 noon replay, the Dec 24 morning and noon reviews;
  timing    the producing log rows that L22-04 times, with their result commit.
Negative control: 02186, the first of P24-08's 22 inputs without a checked file. No producer, solver or checker is run.
Output: experiments/results/s24-07-in-run-labels/labels.json
Run from the repository root: python3 -m experiments.claude_s24_07_in_run_labels
Written by Opus (Claude Opus 5.5) for todo.md task S24-07.
"""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = Path('experiments/results/s24-07-in-run-labels')
PINS = {'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3'}
SRC = {'02780': '6cb42167a49859c90fa7b2d4917aa0f2e71bf7f72b4171a26d2c57ffdde1672a',
       'abd18d3ca409479a': 'abd18d3ca409479a6d9d2602af3713189228f4b90351db5de399db0e6b1ed667'}
CONTROL = '02186'
TABLES = {'W6 table': 'x251-php-table/w6/run.jsonl', 'AG1 ledger': 'ag1-complement-ledger/ledger.jsonl',
          'R19-08 manifest': 'r19-08-skyscrapers9/manifest.json'}
BUNDLES = ('e21-01-timer-deposit/k20-22-y2018.tar.gz', 'e21-01-timer-deposit/k20-21.tar.gz')
EXEC = 'k20-21-r1908-fresh/run.json'
REPLAYS = {'E21-02 deposit validation': 'e21-02-timer-validate/run.json', 'F21-03 sample diff': 'f21-03-sample-diff/run.json',
           'Dec 23 noon replay': 'cnf-opus-dec23-noon-review/replay.json',
           'Dec 24 morning review': 'cnf-opus-dec24-morning-review/audit.json',
           'Dec 24 noon review': 'cnf-opus-dec24-noon-review/audit.json'}
E21_02 = ('experiments/claude_e21_02_timer_validate.py', '04e05d368', (
    "blob = (DEP / f'{name}.tar.gz').read_bytes()",
    "with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:",
    "pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')], capture_output=True, text=True)",
    "witness_execution_digest=wit_exec, check_now=v, recorded=e['recorded_replay'], agree=agree,"))
L22_04 = ('experiments/claude_l22_04_selection_reconcile.py', (
    "verified = 'replayed' if rep else 'in-run check only' if inrun else 'none'",
    "rep = {(x['run'], x['call']): x['timeout'] for x in wit if replayed(x['result'])}"))


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def first(p):
    h, t = git('log', '--diff-filter=A', '--format=%h|%cI', '--', str(R / p)).strip().splitlines()[-1].split('|')
    return dict(commit=h, date=t)


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)


def paths(o, needle, at=()):
    """tuples of keys / indexes down to every string (or key) containing the needle"""
    if isinstance(o, dict):
        for k, v in o.items():
            if needle in str(k):
                yield at + (k,)
            else:
                yield from paths(v, needle, at + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from paths(v, needle, at + (i,))
    elif isinstance(o, str) and needle in o:
        yield at


def fmt(t):
    return '$' + ''.join(f'[{k}]' if isinstance(k, int) else f'.{k}' for k in t)


def node(o, t):
    for k in t:
        o = o[k]
    return o


def main():
    sel = {r['source']: r for r in load('l22-04-selection-reconcile/selection.json')['rows']}
    l22 = first('l22-04-selection-reconcile/selection.json')
    code = git('show', f"{git('log', '-1', '--format=%h', '--', L22_04[0]).strip()}:{L22_04[0]}")
    assert all(s in code for s in L22_04[1])
    ix = {r['source']: r for r in pinned('i22-05-aggregate-index/index.json')['rows']}
    r8 = pinned('r24-08-portable-reconcile/reconcile.json')
    misses = pinned('p24-08-unknowns/unknowns.json')['misses']
    ctrl, = [m for m in misses if m['id'] == CONTROL]
    assert ctrl['category'] == 'unavailable (no checked file)'
    e202 = git('show', f'{E21_02[1]}:{E21_02[0]}')
    assert all(s in e202 for s in E21_02[2])
    assert first(REPLAYS['E21-02 deposit validation'])['date'] > git('log', '-1', '--format=%cI', E21_02[1]).strip()

    members = {}
    for b in BUNDLES:
        with tarfile.open(fileobj=io.BytesIO((R / b).read_bytes()), mode='r:gz') as t:
            for m in t.getmembers():
                data = t.extractfile(m).read()
                assert sha256(data).hexdigest() == m.name
                members[m.name] = b
    recs = {p: load(p) for p in [*TABLES.values(), EXEC, *REPLAYS.values()]}
    dates = {p: first(p) for p in [*TABLES.values(), *BUNDLES, EXEC, *REPLAYS.values()]}

    def evidence(src, wit):
        out = dict(original=[], answer=[], replay=[])
        for name, p in TABLES.items():
            hit = list(paths(recs[p], src))
            if hit:
                out['original'].append(dict(record=f'{name} ({R}/{p})', **dates[p], where=[fmt(h) for h in hit[:2]], kind='full digest named'))
        for d in (src, wit):
            if d in members:
                out['original' if d == src else 'answer'].append(dict(record=f'{R}/{members[d]}!{d[:16]}…', **dates[members[d]],
                                                                     kind='bytes deposited (member hashed here)'))
        if wit:
            hit = list(paths(recs[EXEC], wit))
            if hit:
                out['answer'].append(dict(record=f'K20-21 execution record ({R}/{EXEC})', **dates[EXEC], where=[fmt(h) for h in hit],
                                          kind='witness digest written by the call'))
        for name, p in REPLAYS.items():
            o = recs[p]
            hits = [h for d in (src, wit) if d for h in paths(o, d)]
            outcome = []
            for h in hits:
                parent = node(o, h[:-1])
                if isinstance(parent, dict) and not any(isinstance(parent.get(k), str) for k in ('check_now', 'v11_out', 'verifier')):
                    parent = node(o, h[:-2]) if len(h) > 1 else parent
                for k in ('check_now', 'v11_out', 'verifier'):
                    if isinstance(parent, dict) and k in parent:
                        outcome.append(f"{k}={parent[k]}")
            if hits:
                out['replay'].append(dict(record=f'{name} ({R}/{p})', **dates[p], positions=len(hits),
                                          outcomes=sorted(set(outcome))))
        for k in out:
            out[k].sort(key=lambda e: e['date'])
        return out

    labels = {}
    for name, src in SRC.items():
        refs = ix[src]['refs']
        wit = next((x['roles'].get('model.json') or x['roles'].get('cert.json') for x in refs
                    if x['status'] == 'success'), None)
        ev = evidence(src, wit)
        timed = [dict(run=x['run'], call=x['call'], status=x['status'], result=x['result']) for x in refs]
        labels[name] = dict(
            source=src, verdict=sel[src]['verdict'], witness=wit,
            l22_04=dict(verified=sel[src]['verified'], timing=sel[src]['timing'], timing_sources=sel[src]['timing_sources'],
                        committed=l22, basis='I22-05 result strings: every witness ref reads "recorded success"'),
            r24_08=r8['originals'][src], i22_05_refs=timed, evidence=ev,
            earliest={k: (v[0]['date'], v[0]['record']) if v else None for k, v in ev.items()})
        assert all(x['result'] == 'recorded success' for x in refs if x['status'] == 'success')
        first_replay = ev['replay'][0]
        assert first_replay['record'].startswith('E21-02') and first_replay['date'] < l22['date']
    y = load('k20-22-replay-cpu/run.json')['y2018']['rows']
    j, = [j for j, r in enumerate(y) if r['id'] == '02780']
    labels['02780']['timing'] = dict(
        run='K20-22 (y2018)', position=f'{R}/k20-22-replay-cpu/run.json $.y2018.rows[{j}]',
        result_commit=first('k20-22-replay-cpu/run.json'),
        row={k: v for k, v in y[j].items() if k in ('result', 'route', 'cpu', 'checker_cpu', 'replay', 'load')},
        other='Y20-18 02780 timed out (no file)')
    k21 = load(EXEC)['rows']
    labels['abd18d3ca409479a']['timing'] = dict(
        run='K20-21', result_commit=first(EXEC),
        rows=[dict(position=f'{R}/{EXEC} $.rows[{i}]', **{k: r.get(k) for k in ('run', 'result', 'cpu', 'checker_cpu', 'replay')})
              for i, r in enumerate(k21) if r.get('name') == 'abd18d3ca409479a'])
    assert len(labels['abd18d3ca409479a']['timing']['rows']) == 3

    csrc = ctrl['source']
    cev = evidence(csrc, None)
    control = dict(id=CONTROL, source=csrc, truth=ctrl['truth'], category=ctrl['category'], i22_05_refs=ctrl['index_refs'],
                   in_i22_05=csrc in ix, in_l22_04=csrc in sel, evidence=cev,
                   earliest={k: (v[0]['date'], v[0]['record']) if v else None for k, v in cev.items()})
    assert cev['original'] and not cev['answer'] and not cev['replay']

    out = dict(labels=labels, control=control, reading=dict(
        relabel='both inputs had a successful independent check of the deposited answer from the committed bundle on '
                'Dec 21 17:18 (E21-02), a day before L22-04 labelled them in-run only (Dec 22 21:23); L22-04 read only '
                'I22-05\'s result strings, which record the producing run\'s own replay',
        dates='the evidence dates (tables Dec 16 / Dec 19, answer digest Dec 20 for K20-21, bytes Dec 21, replay Dec 21) '
              'say when a record was committed; the timing belongs to the producing calls (K20-22 Dec 20 15:11, K20-21 '
              'Dec 20 15:27) and is not moved by a later replay',
        control='02186: the full digest is named in W6 and AG1 before any run, but no answer bytes and no replay exist '
                'in the named records'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'labels.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict({k: dict(earliest=v['earliest'], l22_04=v['l22_04']['verified'], timing=v['timing'])
                           for k, v in labels.items()}, control=control['earliest']), indent=1))


if __name__ == '__main__':
    main()
