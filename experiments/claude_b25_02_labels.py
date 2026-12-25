"""B25-02: check every SAT / UNSAT label in the A25-06 to A25-08 and Dec 25 early-review tables against full input digests
and checked witness roles.
Inputs (read only, pinned): the four reports (markdown tables) and their machine outputs (A25-06 single_file.json,
A25-07 missing.json, A25-08 trace.json, the early review's audit.json); U24-08's archive table (id -> full source digest
and verdict); I22-05's index and the Dec 14 index (witness roles and locations); the Dec 23 evening replay records.
  ground truth  for each original, its full input digest (U24-08) and every checked witness role: the Dec 23 evening
                replay's 252 records, the early review's six alternates, and the I22-05 references with a witness. Each
                witness is read from its deposit: a model (oracle-model, role model.json) means SAT and a certificate
                (oracle-cert, role cert.json) means UNSAT; its cnf_sha256 must equal the full input digest. All roles
                for one original must agree with each other and with U24-08's verdict;
  label cells   every markdown table row of the four reports, and worked-example headings ('SAT original: id'). An id is a five-digit archive id or a hex prefix of at
                least eight characters that names exactly one input. A label binds to ids in two ways only: 'id (SAT)'
                in one cell (the label covers the ids of that cell since the previous label), or a bare 'SAT' cell that
                covers the ids in the cells to its left. Ids elsewhere in the row are mentions, not labels;
  count cells   'SAT / UNSAT' counts in A25-06's per-file table and A25-07's omission table are recomputed per id;
  machine       every verdict field in the four machine outputs is checked against the same ground truth;
  controls      (1) the A25-07 report at 8641bf5c4 (before the early review's correction) must fail on exactly its
                abd18d3c and 992c071e cells, although its SAT and UNSAT totals equal the corrected ones; (2) a copy of the
                early-review table with the 02156 and 992c071e labels swapped must fail on both cells with equal totals.
No producer, solver or checker is run. No deposit is written.
Output: experiments/results/b25-02-labels/labels.json
Run from the repository root: python3 -m experiments.claude_b25_02_labels
Written by Opus (Claude Opus 5.5) for todo.md task B25-02.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess

R = Path('experiments/results')
D = Path('research/opus-results')
OUT = R / 'b25-02-labels'
REPLAY = R / 'cnf-opus-dec23-noon-review/replay.py'
DEC14 = 'experiments/results/cnf-opus-dec14-review/source-witnesses.tar.gz'
DOCS = ['2026-12-25-A25-06-single-file.md', '2026-12-25-A25-07-missing-file.md',
        '2026-12-25-A25-08-offline-guide.md', '2026-12-25-early-review.md']
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'k22-04-dec14-index/index.json': '15ccc3248d64fa99afde758957462cdf3380341171358eb196f84646fe309069',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'a25-06-single-file/single_file.json': '9428483138f2705b6419c12a5fb9099da0e1740264ea7fedb352b916308579f2',
        'a25-07-missing-file/missing.json': '400f7f830b4545a9a0da5540475e841aa0a82063e22c0adb34685cc827b62ad5',
        'a25-08-guide/trace.json': '8cac8e35f9e15390d06d4e31b2460419cf3433def0c8a1a6e7b374a1a7b99e87'}
LABEL = re.compile(r'\((SAT|UNSAT)\)')
ID = re.compile(r'(?<![0-9A-Za-z])(\d{5}|[0-9a-f]{8,64})(?![0-9A-Za-z])')


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


class Truth:
    def __init__(self, rp):
        archive = js('u24-08-archive-table/archive_table.json')['rows']
        self.verdict = {r['source']: r['verdict'] for r in archive}
        self.by_id = {r['id']: r['source'] for r in archive}
        self.name = {r['source']: r['id'] for r in archive}
        self.roles = defaultdict(dict)          # source -> witness digest -> (role, location)
        for r in js('i22-05-aggregate-index/index.json')['rows']:
            for x in r['refs']:
                for role, h in x['roles'].items():
                    if role in ('model.json', 'cert.json') and x.get('deposits', {}).get(role):
                        assert x['roles']['cnf'] == r['source']
                        self.roles[r['source']].setdefault(h, (role, x['deposits'][role][-1].replace(' (gzip)', '')))
        for t in js('k22-04-dec14-index/index.json')['trials']:
            if t['completed'] and t['original_sha256'] in self.verdict:
                role = 'model.json' if t['witness_format'].startswith('oracle-model') else 'cert.json'
                self.roles[t['original_sha256']].setdefault(t['witness_sha256'], (role, f"{DEC14}!{t['member']}"))
        replayed = js('cnf-opus-dec23-evening-review/audit.json')['verified']
        alts = js('cnf-opus-dec25-early-review/audit.json')['checked_alternatives']
        need = [(r['hashes']['cnf'], r['hashes']) for r in replayed] + [(a['source'], a['checked']['hashes']) for a in alts]
        for src, hashes in need:
            for role, h in hashes.items():
                if role in ('model.json', 'cert.json'):
                    assert self.roles[src][h][0] == role, (src, role)
        self.kind = {}                          # source -> SAT / UNSAT from the witness bytes
        self.witnesses = Counter()
        for src, ws in self.roles.items():
            kinds = set()
            for h, (role, loc) in ws.items():
                body = rp['payload'](loc)
                assert sha256(body).hexdigest() == h
                w = json.loads(body)
                assert w['cnf_sha256'] == src
                k = 'SAT' if role == 'model.json' else 'UNSAT'
                assert w['format'].startswith('oracle-model' if k == 'SAT' else 'oracle-cert'), (src, w['format'])
                kinds.add(k)
                self.witnesses[k] += 1
            assert len(kinds) == 1 and kinds == {self.verdict[src]}, src
            self.kind[src] = kinds.pop()
        prefixes = defaultdict(set)
        for src in self.verdict:
            for n in range(8, 17):
                prefixes[src[:n]].add(src)
        self.prefix = {p: s.pop() for p, s in prefixes.items() if len(s) == 1}

    def resolve(self, tok):
        if tok in self.by_id:
            return self.by_id[tok]
        if len(tok) == 64 and tok in self.verdict:
            return tok
        return self.prefix.get(tok[:16]) if len(tok) >= 8 else None

    def check(self, src, label):
        assert src in self.kind, src
        return self.kind[src] == label == self.verdict[src]


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def ids_in(truth, text):
    out = []
    for tok in ID.findall(text):
        src = truth.resolve(tok)
        if src and src not in out:
            out.append(src)
    return out


def label_cells(truth, name, text):
    """every bound (line, cell, id, source, label) in the tables of one report"""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        m = re.match(r'#+ .*?\b(SAT|UNSAT) original: (.*)', line)
        if m:                                   # worked-example headings ('Trace a SAT original: 02583')
            for src in ids_in(truth, m.group(2)):
                out.append(dict(file=name, line=n, cell=0, id=truth.name[src], source=src, label=m.group(1)))
        if not line.startswith('|') or set(line) <= set('|-: '):
            continue
        cs = cells(line)
        for i, c in enumerate(cs):
            start = 0
            for m in LABEL.finditer(c):
                for src in ids_in(truth, c[start:m.start()]):
                    out.append(dict(file=name, line=n, cell=i + 1, id=truth.name[src], source=src, label=m.group(1)))
                start = m.end()
            if c in ('SAT', 'UNSAT'):
                for j in range(i):
                    for src in ids_in(truth, cs[j]):
                        out.append(dict(file=name, line=n, cell=i + 1, id=truth.name[src], source=src, label=c))
    return out


def judge(truth, bound):
    bad = [b for b in bound if not truth.check(b['source'], b['label'])]
    return bad, dict(Counter(b['label'] for b in bound))


def counts(text, line_no):
    """the 'a / b' pair in one table row, or (0, 0) for a bare 0"""
    c = cells(text.splitlines()[line_no - 1])[-1]
    m = re.match(r'(\d+) / (\d+)', c)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0) if c == '0' else None


def named_file(line, files):
    """the deposit file named in the first cell of a table row (container hint plus a backticked name, '…' elided)"""
    if not line.startswith('| '):
        return None
    first = cells(line)[0]
    m = re.search(r'`([^`]+)`', first)
    hint = {'D21-01': 'd21-01-deposit/', 'D21-05': 'd21-05-y2018-deposit/', 'E21-01': 'e21-01-timer-deposit/',
            'Dec 14': 'cnf-opus-dec14-review/', 'Dec 17': 'cnf-opus-dec17-review/'}
    h = next((v for k, v in hint.items() if first.startswith(k)), None)
    if not (m and h):
        return None
    pre, _, post = m.group(1).partition('…')
    hit = [f for f in files if f.startswith(h) and f.split('/')[-1].startswith(pre) and f.endswith(post)]
    assert len(hit) == 1, (line, hit)
    return hit[0]


def main():
    rp = runpy.run_path(str(REPLAY))
    truth = Truth(rp)
    docs = {d: (D / d).read_text() for d in DOCS}
    report = {}
    for d, text in docs.items():
        bound = label_cells(truth, d, text)
        bad, totals = judge(truth, bound)
        assert not bad, bad
        report[d] = dict(cells=len(bound), originals=len({b['source'] for b in bound}), labels=totals,
                         bound=[{k: (v[:16] if k == 'source' else v) for k, v in b.items()} for b in bound])
    assert all(report[d]['cells'] for d in DOCS)

    # count cells, recomputed per id
    t7, miss = docs[DOCS[1]], js('a25-07-missing-file/missing.json')
    t6, single = docs[DOCS[0]], js('a25-06-single-file/single_file.json')['rows']
    files = [o['file'] for o in miss['omissions']]
    count_checks = []
    lost = {}
    for o in miss['omissions']:
        want = Counter(truth.verdict[truth.prefix[h]] for h in o['originals_lost_ids'])
        assert want == Counter(o['originals_lost'])
        lost[o['file']] = (want['SAT'], want['UNSAT'])
    per_file = defaultdict(set)
    for s in single:
        assert truth.check(s['source'], s['verdict'])
        assert ('model.json' in s['roles']) == (s['verdict'] == 'SAT')
        for f in s['complete_in']:
            per_file[f].add(s['source'])
    for d, text in ((DOCS[1], t7), (DOCS[0], t6)):
        for n, line in enumerate(text.splitlines(), 1):
            f = named_file(line, files)
            if not f:
                continue
            last = cells(line)[-1]
            if d == DOCS[1]:
                got = counts(text, n)
                assert got == lost[f], (n, got, lost[f])
            else:
                m = re.fullmatch(r'(\d+) \((\d+) / (\d+)\)', last)
                if not m:
                    continue
                c = Counter(truth.verdict[h] for h in per_file[f])
                got = (c['SAT'], c['UNSAT'])
                assert (len(per_file[f]), *got) == tuple(map(int, m.groups())), (n, f)
            count_checks.append(dict(file=d, line=n, deposit=f, sat=got[0], unsat=got[1]))
    assert len([c for c in count_checks if c['file'] == DOCS[1]]) == 10
    assert len([c for c in count_checks if c['file'] == DOCS[0]]) == 4

    # machine outputs
    machine = Counter()
    for s in single:
        machine['a25-06 sets'] += 1
    early = js('cnf-opus-dec25-early-review/audit.json')
    for r in early['details']:
        assert truth.check(r['source'], r['verdict']); machine['early-review details'] += 1
    for a in early['checked_alternatives']:
        assert truth.check(a['source'], a['checked']['label']); machine['early-review alternates'] += 1
    trace = js('a25-08-guide/trace.json')
    for k in ('sat', 'unsat'):
        assert truth.check(trace[k]['source'], trace[k]['verdict']); machine['a25-08 traces'] += 1

    # control 1: A25-07 before the early review's correction
    old = subprocess.run(['git', 'show', '8641bf5c4:research/opus-results/2026-12-25-A25-07-missing-file.md'],
                         capture_output=True, text=True, check=True).stdout
    bound = label_cells(truth, 'A25-07 at 8641bf5c4', old)
    bad, totals = judge(truth, bound)
    assert sorted(b['id'] for b in bad) == ['992c071e4b8fe218', 'abd18d3ca409479a']
    assert totals == report[DOCS[1]]['labels']
    c1 = dict(revision='8641bf5c4', failing=[dict(line=b['line'], id=b['id'], label=b['label'],
                                                 checked=truth.kind[b['source']]) for b in bad],
              totals_equal=True, totals=totals)
    # control 2: two labels swapped in a copy of the early-review table
    text = docs[DOCS[3]].splitlines()
    i = next(n for n, l in enumerate(text) if l.startswith('| 02156 | SAT |'))
    j = next(n for n, l in enumerate(text) if l.startswith('| `992c071e…` | UNSAT |'))
    text[i] = text[i].replace('| SAT |', '| UNSAT |', 1)
    text[j] = text[j].replace('| UNSAT |', '| SAT |', 1)
    bound = label_cells(truth, 'early review (copy, swapped)', '\n'.join(text))
    bad, totals = judge(truth, bound)
    assert sorted(b['id'] for b in bad) == ['02156', '992c071e4b8fe218'] and totals == report[DOCS[3]]['labels']
    c2 = dict(copy='early review with 02156 and 992c071e swapped', failing=[dict(line=b['line'], id=b['id'], label=b['label'])
                                                                         for b in bad], totals_equal=True)

    summary = dict(
        ground_truth=dict(originals_with_checked_witness=len(truth.kind), witnesses_read=dict(truth.witnesses),
                          agree_with_u24_08=True,
                          originals_without_witness_role=sorted(truth.name[s] for s in truth.verdict.keys() - truth.kind.keys())),
        label_cells={d: dict(cells=r['cells'], originals=r['originals'], labels=r['labels'], wrong=0) for d, r in report.items()},
        count_cells=len(count_checks), machine_verdicts=dict(machine),
        controls=dict(pre_correction_a25_07=c1, swapped_copy=c2))
    out = dict(summary=summary, cells=report, count_cells=count_checks)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'labels.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
