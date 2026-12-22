"""K22-02: positive and negative controls reconciled per checker in each J22-10 omission copy.
Read-only accounting over K22-01's full captures (verdicts.json: every verifier call of H22-11's check in the 16 copies,
with complete stdout, stderr and exit) and J22-10's stored records (diagnostics.json: last stdout line, stderr tail).
Model calls (H22-11's MODEL one-liner around verify_model) and certificate calls (verify_certificate_v11.py) are counted
separately. Every negative gets one cause:
  wrapper failure        H22-11's check stopped before any verifier call (no record exists);
  unavailable checker    the verifier could not load: ModuleNotFoundError / ImportError, or its script is absent (exit 2);
  missing proof          the verifier ran and stopped on an absent .rup (FileNotFoundError);
  digest mismatch        an explicit rejection (K22-01's strict parser) with reason 'cnf hash mismatch';
  explicit invalid proof an explicit rejection with any other reason;
  other unknown / accepted negative.
Per copy and checker: the raw total (H22-11's 'ok': not accepted) and the defensible total: explicit rejections whose own
witness's positive replay was accepted by the same checker in the same copy. The same cause rules are applied to
J22-10's stored tails, and where they cannot decide (or decide differently) that is listed.
Output: experiments/results/k22-02-control-reconcile/reconcile.json.
Run from the repository root: python3 -m experiments.claude_k22_02_control_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task K22-02.
"""
from collections import Counter
import json
from pathlib import Path
import re

from experiments.claude_k22_01_verdict_parser import parse_stored

K01 = Path('experiments/results/k22-01-verdict-parser/verdicts.json')
J10 = Path('experiments/results/j22-10-control-diagnostics/diagnostics.json')
OUT = Path('experiments/results/k22-02-control-reconcile')
CAUSES = ('digest mismatch', 'explicit invalid proof', 'unavailable checker', 'missing proof', 'other unknown', 'accepted negative')


def cause(verdict, rc, stdout, stderr):
    if verdict == 'accept':
        return 'accepted negative'
    if verdict == 'reject':
        reason = stdout.strip().removeprefix('REJECT: ')
        return 'digest mismatch' if reason == 'cnf hash mismatch' else 'explicit invalid proof'
    if re.search(r'ModuleNotFoundError|ImportError|No module named', stderr) or (rc == 2 and "can't open file" in stderr):
        return 'unavailable checker'
    if re.search(r"FileNotFoundError: \[Errno 2\] No such file or directory: '[^']*\.rup'", stderr):
        return 'missing proof'
    return 'other unknown'


def stored_cause(kind, rc, last, err):
    """the same rules on a stored record; None when the tail cannot decide"""
    v, _ = parse_stored(kind, rc, last, err)
    if v.startswith('reject'):
        return cause('reject', rc, last, '')
    if v.startswith('accept'):
        return 'accepted negative'
    if re.search(r'ModuleNotFoundError|ImportError|No module named', err):
        return 'unavailable checker'
    if rc == 2 and "can't open file" in err:
        return 'unavailable checker'
    if re.search(r"No such file or directory: '[^']*\.rup'", err) and 'FileNotFoundError' in err or re.search(r"rrno 2\] No such file or directory: '[^']*\.rup'", err):
        return 'missing proof'
    return None


def main():
    k01 = json.loads(K01.read_bytes())
    j10 = {r['copy']: r for r in json.loads(J10.read_bytes())['copies']}
    copies, undecided = [], []
    for r in k01['copies']:
        row = dict(copy=r['copy'], check_completed=r['check_completed'])
        if not r['check_completed']:
            row.update(wrapper_failure=True, error=r['error'], per_checker=None)
            copies.append(row)
            continue
        pos_ok = {p['witness']: p['verdict'] == 'accept' for p in r['positives']}
        stored = j10[r['copy']]['controls']
        per = {}
        for kind in ('model', 'cert'):
            pos = [p for p in r['positives'] if p['kind'] == kind]
            neg = [(n, s) for n, s in zip(r['negatives'], stored) if n['kind'] == kind]
            causes = [cause(n['verdict'], n['rc'], n['stdout'], n['stderr']) for n, _ in neg]
            sc = [stored_cause(kind, s['rc'], s['last'], s['err_tail']) for _, s in neg]
            for (n, s), c, x in zip(neg, causes, sc):
                if x != c:
                    undecided.append(dict(copy=r['copy'], kind=kind, control=n['role'], witness=n['witness'], source_from=n['source_from'],
                                          full_capture=c, stored=x, stored_err_tail=s['err_tail'], stored_last=s['last']))
            defensible = [n for (n, _), c in zip(neg, causes) if c in ('digest mismatch', 'explicit invalid proof') and pos_ok[n['witness']]]
            per[kind] = dict(
                positives=len(pos), positives_accepted=sum(p['verdict'] == 'accept' for p in pos),
                positive_failure_causes=dict(Counter(cause('reject' if p['verdict'] == 'reject' else p['verdict'], p['rc'], p['stdout'], p['stderr'])
                                                     for p in pos if p['verdict'] != 'accept')),
                negatives=len(neg), raw_total=sum(n['h22_11_counted_ok'] for n, _ in neg),
                causes={c: causes.count(c) for c in CAUSES if causes.count(c)},
                by_control={ctl: dict(Counter(c for (n, _), c in zip(neg, causes) if n['role'] == ctl)) for ctl in sorted({n['role'] for n, _ in neg})},
                defensible_total=len(defensible),
                stored_causes=dict(Counter(str(x) for x in sc)))
        row.update(wrapper_failure=False, per_checker=per,
                   raw_total=sum(v['raw_total'] for v in per.values()), defensible_total=sum(v['defensible_total'] for v in per.values()))
        copies.append(row)
    done = [c for c in copies if c['check_completed']]
    om = [c for c in done if c['copy'] != 'full copy']
    tot = lambda rows, kind, key: sum(c['per_checker'][kind][key] for c in rows)
    all_causes = Counter()
    for c in done:
        for kind in ('model', 'cert'):
            all_causes.update({(kind, k): v for k, v in c['per_checker'][kind]['causes'].items()})
    summ = dict(
        copies=len(copies), wrapper_failures=sorted(c['copy'] for c in copies if c['wrapper_failure']),
        table={c['copy']: None if c['wrapper_failure'] else
               {k: dict(pos=f"{v['positives_accepted']}/{v['positives']}", raw=v['raw_total'], defensible=v['defensible_total'], causes=v['causes'])
                for k, v in c['per_checker'].items()} for c in copies},
        full_copy=dict(raw=done[0]['raw_total'], defensible=done[0]['defensible_total']),
        omissions=dict(copies_completed=len(om), raw=sum(c['raw_total'] for c in om), defensible=sum(c['defensible_total'] for c in om),
                       model=dict(raw=tot(om, 'model', 'raw_total'), defensible=tot(om, 'model', 'defensible_total')),
                       cert=dict(raw=tot(om, 'cert', 'raw_total'), defensible=tot(om, 'cert', 'defensible_total'))),
        causes_all_completed={f'{k} / {c}': v for (k, c), v in sorted(all_causes.items())},
        explicit_invalid_proof_negatives=sum(v for (k, c), v in all_causes.items() if c == 'explicit invalid proof'),
        stored_records=dict(n=sum(c['per_checker'][k]['negatives'] for c in done for k in ('model', 'cert')),
                            agree_with_full_capture=sum(c['per_checker'][k]['negatives'] for c in done for k in ('model', 'cert')) - len(undecided),
                            undecided_or_different=len(undecided),
                            undecided_by=dict(Counter(f"{u['full_capture']} -> {u['stored']}" for u in undecided))),
        stored_cannot_establish=[
            'that a rejection was the only stdout line: J22-10 keeps the last line only, so all digest-mismatch rejections are consistent but unconfirmed (K22-01)',
            'the cause of a failure whose stderr tail (100 characters) has lost the exception name or path, listed under undecided',
            'which positive and which negative ran against the same checker files: H22-11 / I22-11 store no per-call checker path or digest; '
            'the pairing here rests on the copy layout rebuilt by J22-10 / K22-01',
            'rejection of a logically invalid proof: every explicit rejection is a cnf hash mismatch, decided before the proof is read '
            '(verify_certificate.verify and verify_model.verify check the digest first); no control supplies a bound source with an invalid proof',
            'I22-11 stored only outcome classes and changed-control counts per omission, no diagnostics at all'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reconcile.json').write_text(json.dumps(dict(summary=summ, copies=copies, undecided=undecided), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
