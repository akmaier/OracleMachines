"""Replay the 87 original-source certificates without running the research portfolio."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

RESULTS = Path('experiments/results')
REPORT = RESULTS / 'cnf-polarity-horn/report.json'
CERTIFICATES = RESULTS / 'cnf-nested-refutations/sources.json'


def rup_check(clauses, lemmas):
    """Check each clause addition by reverse unit propagation, ending at the empty clause."""
    if not lemmas or lemmas[-1] not in ((), []):
        return False
    db = [set(c) for c in clauses]
    for lemma in lemmas:
        if not isinstance(lemma, (list, tuple)) or any(type(l) is not int or l == 0 for l in lemma):
            return False
        clause = set(lemma)
        if any(-l in clause for l in clause):
            continue  # The negated lemma is already inconsistent.
        assigned = {-l for l in clause}
        while True:
            conflict = False
            for reason in db:
                if reason & assigned:
                    continue
                remaining = [l for l in reason if -l not in assigned]
                if not remaining:
                    conflict = True
                    break
                if len(remaining) == 1:
                    assigned.add(remaining[0])
                    break
            else:
                return False
            if conflict:
                break
        db.append(clause)
    return True


def verify(report_bytes, bundle):
    if (bundle['format'] != 'cnf-frontier-source-certificates-v1' or
            bundle['archive_sha256'] != sha256(report_bytes).hexdigest()):
        raise ValueError('Certificate bundle does not match the archive')
    report = json.loads(report_bytes)
    records = {r['case']: r for r in report['records']
               if r['mode'] == 'polarity' and not r['discovery']['summary']['closed']}
    checked = set()
    outcomes = Counter()
    for row in bundle['sources']:
        case = row['case']
        if type(case) is not int or case not in records or case in checked:
            raise ValueError(f'Unexpected or duplicated case {case}')
        source = report['cases'][case]['source']
        if 'true_labels' in row and 'proof' not in row:
            labels = row['true_labels']
            names = {abs(l) for c in source for l in c}
            if (not isinstance(labels, list) or any(type(v) is not int or v not in names for v in labels)
                    or len(labels) != len(set(labels))):
                raise ValueError(f'Malformed witness for {case}')
            on = set(labels)
            if not all(any((abs(l) in on) == (l > 0) for l in c) for c in source):
                raise ValueError(f'Witness violates case {case}')
            sat = True
        elif 'proof' in row and 'true_labels' not in row:
            if not rup_check(source, row['proof']):
                raise ValueError(f'Invalid refutation for {case}')
            sat = False
        else:
            raise ValueError(f'Missing or ambiguous certificate for {case}')
        if sat is not records[case]['answer']:
            raise ValueError(f'Checked certificate disagrees with archive on {case}')
        outcomes['SAT' if sat else 'UNSAT'] += 1
        checked.add(case)
    if checked != records.keys():
        raise ValueError('Missing source certificates')
    return dict(outcomes)


if __name__ == '__main__':
    print(json.dumps(verify(REPORT.read_bytes(), json.loads(CERTIFICATES.read_bytes())), sort_keys=True))
