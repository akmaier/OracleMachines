"""L22-07: the scope of the existing negative controls of the witness-verification chain (stored records only).
Sources (each read as stored; nothing is run): D20-05 verify.json negative_controls; D21-02 controls; D21-06 controls;
E21-03 controls; H22-07 real_controls; H22-11 checkout.controls and omission_control; K22-01's saved transcripts (as
classified by L22-06); K22-06 replays; the evening review's timeout replays; W1's checker-fix controls; the per-row
flags of the Dec 16 noon proof checks and I22-03 (sat_control_rejected, bare_empty_rejected); the Dec 17 review's
all_false_control fields and checks.json counts.
Each control is one row: source, file and path, its stored description, the stored response text (reason, checker
output, detail, stdout / stderr), and the evidence level: 'transcript' when a response text is stored, 'flag only' when
only a boolean, a word or a count is.
Class, from the RESPONSE text where one is stored (from the description only for flag-only rows, marked as such):
  incorrect binding        'cnf hash mismatch' (swapped, damaged or re-hashed source), or a failed count on a control
                           described as a swapped source (v4's '{"failed": 1}' carries no reason);
  missing file             FileNotFoundError, 'absent', 'No such file';
  unavailable checker      'No module named', "can't open file";
  digest check             the object store's own digest test ('does not match its digest'), before any checker;
  explicit rejection on an intact, correctly bound input
                           a documented rejection whose reason is about the witness itself (e.g. 'clause 1 falsified',
                           'groups must have pairwise disjoint variables'), on a control that is not a swap or damage;
  explicit rejection of the witness, source binding not recorded
                           the same kind of reason where no tracked source is bound by digest (for W1's crafted
                           certificates the binding is read from the tracked files: cnf_sha256 = sha256 of the .cnf);
  other failure            crash, timeout, wrong type;
  positive                 an acceptance (kept to show the pairing, not counted as a negative).
Output: experiments/results/l22-07-control-scope/scope.json.
Run from the repository root: python3 -m experiments.claude_l22_07_control_scope
Written by Opus (Claude Opus 5.5) for todo.md task L22-07.
"""
from collections import Counter
import json
from pathlib import Path
import re
from hashlib import sha256

R = Path('experiments/results')
OUT = R / 'l22-07-control-scope'
SWAP = re.compile(r'(swap|mismatch|damaged|flipped cnf|other source|cnf_from)', re.I)


def jl(p):
    return json.loads((R / p).read_bytes())


def classify(desc, resp, accepted=None):
    r = resp or ''
    if accepted is True or r.strip() in ('ACCEPT', 'None', '{"total": 1, "failed": 0}'):
        return 'positive'
    if 'hash mismatch' in r:
        return 'incorrect binding'
    if 'No module named' in r or "can't open file" in r:
        return 'unavailable checker'
    if 'FileNotFoundError' in r or 'No such file' in r or 'absent' in r:
        return 'missing file'
    if 'does not match its digest' in r:
        return 'digest check'
    if re.search(r'(Error|killed|crash|Traceback)', r):
        return 'other failure'
    if '"failed": 1' in r and SWAP.search(desc):
        return 'incorrect binding'
    if r and not SWAP.search(desc):
        return 'explicit rejection on an intact, correctly bound input'
    return 'unclassified'


def row(source, path, desc, resp, accepted=None, evidence='transcript', note=None, cls=None):
    c = cls or classify(desc, resp, accepted)
    return dict(source=source, path=path, description=desc, response=resp, evidence=evidence,
                cls=c + (' (by description)' if evidence == 'flag only' and c != 'positive' else ''), note=note)


def collect():
    out = []
    for k, v in jl('d20-05-replay-index/verify.json')['negative_controls'].items():
        out.append(row('D20-05', 'd20-05-replay-index/verify.json $.negative_controls', k, v['reason'][-160:], v['accepted']))
    for k, v in jl('d21-02-validate/run.json')['controls'].items():
        out.append(row('D21-02', 'd21-02-validate/run.json $.controls', k, v['reason'][-160:], v['accepted']))
    for k, v in jl('d21-06-y2018-audit/run.json')['controls'].items():
        out.append(row('D21-06', 'd21-06-y2018-audit/run.json $.controls', k, v['checker_out'], v['accepted'],
                       note='"damaged input": the source bytes were changed, so the response is a hash mismatch'))
    for k, v in jl('e21-03-replay-wrapper/run.json')['controls'].items():
        cls = 'other failure' if v['outcome'] in ('timeout', 'checker crash') else None
        out.append(row('E21-03', 'e21-03-replay-wrapper/run.json $.controls', k, v['detail'], None, cls=cls))
    for k, v in jl('h22-07-v4fast-protocol/run.json')['real_controls'].items():
        out.append(row('H22-07', 'h22-07-v4fast-protocol/run.json $.real_controls', k, (v['out'] + v['err']).strip()[-200:], v['exit'] == 0 and '"failed": 0' in v['out']))
    h = jl('h22-11-x253-portable/portable.json')
    for i, c in enumerate(h['checkout']['controls']):
        r = c['result']
        out.append(row('H22-11', f'h22-11-x253-portable/portable.json $.checkout.controls[{i}]',
                       f"{c['control']}: {c['witness']} <- {c.get('source_from')}", (r.get('last') or '') + (' | ' + r['err'] if r.get('err') else ''), r.get('accepted')))
    l6 = jl('l22-06-checker-identity/identity.json')
    for cp in l6['copies']:
        for i, n in enumerate(cp['negatives']):
            if n['verdict'] == 'reject':
                resp = 'cnf hash mismatch (documented rejection, L22-06)'
            elif n['stderr_class'] == 'checker unavailable':
                resp = 'No module named ... (stderr, L22-06: checker unavailable)'
            elif n['stderr_class'] == 'proof file missing':
                resp = 'FileNotFoundError ... .rup (stderr, L22-06: proof file missing)'
            else:
                resp = n['why']
            out.append(row('K22-01 / L22-06', f"l22-06-checker-identity/identity.json {cp['copy']} negatives[{i}]",
                           f"{n['role']}: {n['witness']} <- {n['source_from']}", resp))
    for i, r in enumerate(jl('k22-06-miss-inventory/inventory.json')['replays']):
        out.append(row('K22-06', f'k22-06-miss-inventory/inventory.json $.replays[{i}]', f"{r['input']} {r['verifier'].split('/')[-1]} {r['control']}",
                       r['last'], r['rc'] == 0))
    for inp, rp in jl('cnf-opus-dec22-evening-review/audit.json')['coverage']['timeout_replays'].items():
        for i, c in enumerate(rp['checks']):
            desc = f"{inp} certificate on {c['input']} ({c['verifier']})" + ('' if c['input'] == inp else ': swapped source')
            out.append(row('evening review', f'cnf-opus-dec22-evening-review/audit.json $.coverage.timeout_replays.{inp}.checks[{i}]', desc, c['response'], c['exit'] == 0))
    neg = R / 'w1-checker-fix/negative-controls'
    for i, c in enumerate(jl('w1-checker-fix/run.json')['controls']):
        cert, cnf = neg / c['name'], neg / c['name'].replace('.cert.json', '.cnf')
        bound = cert.exists() and cnf.exists() and json.loads(cert.read_bytes()).get('cnf_sha256') == sha256(cnf.read_bytes()).hexdigest()
        out.append(row('W1', f'w1-checker-fix/run.json $.controls[{i}]', f"{c['kind']}: {c['name']}", c['new_reason'], c['new'],
                       cls=None if c['new'] or bound else 'explicit rejection of the witness, source binding not recorded',
                       note=('binding read from the tracked files: the certificate\'s cnf_sha256 equals the sha256 of the .cnf beside it'
                             if bound else 'no tracked source bound by digest')))
    for src, path in (('Dec 16 noon', 'cnf-opus-dec16-noon/proof-checks.json'),):
        for i, c in enumerate(jl(path)):
            for f, desc, cls in (('sat_control_rejected', 'proof checked against a satisfiable subset of its source', 'incorrect binding'),
                                 ('bare_empty_rejected', 'bare empty-clause proof on its own source', 'explicit rejection on an intact, correctly bound input')):
                out.append(row(src, f'{path} [{i}].{f}', f"{c['id']}: {desc}", str(c[f]), evidence='flag only', cls=cls if c[f] else 'unclassified',
                               note='a subset is a different formula: the control tests that the proof is tied to its clauses' if f == 'sat_control_rejected' else None))
    for i, c in enumerate(jl('i22-03-rup-portable/portable.json')['baseline']['classifier']['rows']):
        for f, desc, cls in (('sat_control_rejected', 'proof checked against a satisfiable subset of its source', 'incorrect binding'),
                             ('bare_empty_rejected', 'bare empty-clause proof on its own source', 'explicit rejection on an intact, correctly bound input')):
            out.append(row('I22-03', f'i22-03-rup-portable/portable.json $.baseline.classifier.rows[{i}].{f}', f"{c['id']}: {desc}", str(c[f]),
                           evidence='flag only', cls=cls if c[f] else 'unclassified'))
    for f in ('ac17.jsonl', 'ag1.jsonl'):
        for n, line in enumerate((R / 'cnf-opus-dec17-review' / f).read_text().splitlines(), 1):
            o = json.loads(line)
            if 'all_false_control' in o:
                out.append(row('Dec 17 review', f'cnf-opus-dec17-review/{f} line {n}', f"{o['source']} {o['arm']}: all-false assignment on its own source",
                               o['all_false_control'], evidence='flag only', cls='explicit rejection on an intact, correctly bound input'))
    return out


def main():
    rows = collect()
    neg = [r for r in rows if r['cls'] != 'positive']
    by = Counter(r['cls'] for r in neg)
    ev = Counter((r['cls'], r['evidence']) for r in neg)
    src = Counter((r['source'], r['cls']) for r in neg)
    intact = [r for r in neg if r['cls'].startswith('explicit rejection')]
    dec17 = jl('cnf-opus-dec17-review/checks.json')
    summ = dict(
        controls=len(rows), positives=len(rows) - len(neg), negatives=len(neg),
        by_class=dict(by.most_common()), by_class_and_evidence={f'{a} / {b}': n for (a, b), n in sorted(ev.items())},
        by_source={f'{a}: {b}': n for (a, b), n in sorted(src.items())},
        unclassified=[(r['source'], r['description'], r['response']) for r in neg if r['cls'].startswith('unclassified')],
        intact_rejections_with_transcript=[dict(source=r['source'], description=r['description'], response=r['response']) for r in intact if r['evidence'] == 'transcript'],
        intact_rejections_flag_only=dict(Counter(r['source'] for r in intact if r['evidence'] == 'flag only')),
        dec17_checks_json_counts=dec17,
        evidence_rule='a class from a transcript needs the stored response text; flag-only rows are classed by their description and reported apart')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summ, controls=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
