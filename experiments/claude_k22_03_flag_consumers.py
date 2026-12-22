"""K22-03: do any published counts depend on H22-11's misleading negative-control flags?
H22-11 counts a negative control as passing when the verifier did not accept ('ok': not accepted, 'controls_ok'); I22-11
and J22-10 build on it. At the pinned revision (the queue revision of the K22 batch) every tracked line that names
H22-11, I22-11, J22-10 or their outputs is listed with file and line (read with git show, nothing edited), from:
research notes and reviews, todo.md, the experiment modules, review audits and indexes, and the alphaXiv publication
records. Paper statements that use these counts without naming them are found through the published evidence list
(checks.json) and the counts it records.
Every statement that reports a control count or flag is then annotated: what it counts, on what basis (H22-11's flag,
J22-10's class, the stored last line, or an explicit verdict), and its value when K22-01's explicit rejection and K22-02's
working-positive requirement are imposed (numbers taken from their committed outputs).
Output: experiments/results/k22-03-flag-consumers/consumers.json.
Run from the repository root: python3 -m experiments.claude_k22_03_flag_consumers
Written by Opus (Claude Opus 5.5) for todo.md task K22-03.
"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

PIN = '2117d88db'
OUT = Path('experiments/results/k22-03-flag-consumers')
NAMES = re.compile(r'h22-11|h22_11|i22-11|i22_11|j22-10|j22_10|x253-portable|dependency-omission|control-diagnostics', re.I)
SCOPE = ['research', 'todo.md', 'publications', 'experiments/*.py', 'experiments/results/cnf-opus-dec22-*',
         'experiments/results/h22-12-index', 'experiments/results/i22-12-index', 'experiments/results/j22-12-index',
         'experiments/results/j22-11-semantic-compare', 'experiments/results/h22-11-x253-portable',
         'experiments/results/i22-11-dependency-omission', 'experiments/results/j22-10-control-diagnostics']
PAPER = 'publications/alphaxiv/2026-12-22-v30/oraclemachines.tex'


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def show(path):
    return git('show', f'{PIN}:{path}')


def role(path):
    if path.startswith('publications/'):
        return 'publication'
    if path == 'todo.md':
        return 'queue'
    if '-index/' in path or re.search(r'-[HIJ]22-12-index\.md$', path):
        return 'index (paths, commands)'
    if path.endswith('.py'):
        return 'code'
    if path.startswith('experiments/results/'):
        return 'result record'
    return 'research note / review'


# (file, unique substring at the pin, what it states, basis, value under explicit rejection + working positive, changes?)
STATEMENTS = [
    ('research/opus-results/2026-12-22-H22-11-x253-portable.md', '**15 / 15 not accepted.**',
     'full copy: all 15 negative controls pass', "H22-11's flag (not accepted)",
     '12 explicit digest-mismatch rejections, each with its positive accepted; 3 omitted proofs end in FileNotFoundError (missing proof, no verdict)', True),
    ('research/opus-results/2026-12-22-H22-11-x253-portable.md', 'all 15 controls',
     'disposable clone identical to the checkout, including all 15 controls', "H22-11's flag compared across locations",
     'the identity holds (same exits and lines); it is an identity of 12 rejections and 3 missing-proof failures, not of 15 rejections', True),
    ('experiments/results/h22-11-x253-portable/portable.json', '"controls_ok": true',
     "summary flag controls_ok with controls = 15", "H22-11's flag", 'as above: 12 / 15 explicit; the flag alone is not evidence of rejection', True),
    ('research/opus-results/2026-12-22-I22-11-dependency-omission.md', 'all 15 controls behave as expected',
     'full copy: the 15 controls behave as expected', "H22-11's flag", '12 explicit rejections + 3 missing proofs', True),
    ('research/opus-results/2026-12-22-I22-11-dependency-omission.md', 'In every verifier omission, all 15 controls were still recorded as "rejected"',
     'verifier omissions: all 15 controls recorded as rejected, which cannot separate a broken checker from a rejection',
     "H22-11's flag, stated as a gap", 'confirmed: 0 defensible certificate negatives in the 8 certificate-chain omissions, 0 of 15 without verify_model', False),
    ('research/opus-results/2026-12-22-morning-review.md', 'Twelve source swaps failed their hash checks',
     'H22-11 full copy: 12 hash-check failures, 3 missing-proof process failures', 'stored diagnostics (already separated)', 'unchanged: 12 + 3', False),
    ('research/opus-results/2026-12-22-noon-review.md', 'a broken checker can also fail every negative control',
     'qualitative caution', 'none (no count)', 'unchanged', False),
    ('research/opus-results/2026-12-22-afternoon-review.md', 'Twelve source swaps gave explicit hash mismatches',
     'full copy: 12 explicit, 3 missing-file exceptions', "stored last line (J22-10's record)", 'unchanged: K22-01 confirms all 12 with full capture', False),
    ('research/opus-results/2026-12-22-afternoon-review.md', 'The other **111** came from unavailable checkers',
     'omissions: 135 counted, 24 explicit digest mismatches, 111 unavailable', "stored last line and stderr tail (J22-10's record)",
     'unchanged: 24 explicit (all with a working model positive), 111 unknown', False),
    ('research/opus-results/2026-12-22-J22-10-control-diagnostics.md', '111',
     'J22-10: 111 negatives counted ok while the checker was unavailable', "J22-10's classes", 'unchanged: 111; its 36 semantic rejections are 36 explicit rejections', False),
    ('experiments/results/cnf-opus-dec22-afternoon-review/audit.py', 'category = "binding_rejection"',
     'review replay: binding_rejection when the stored last line is the hash-mismatch verdict, rc 1, empty stderr tail',
     'stored last line + exit + empty tail (not the flag)', 'unchanged counts (12; 24); the stored basis is consistent but unconfirmed alone, confirmed by K22-01', False),
    ('experiments/results/cnf-opus-dec22-afternoon-review/audit.py', 'assert c["check_exit"] == 0 and c["controls_ok_flag"]',
     "asserts H22-11's controls_ok in every completed copy", "H22-11's flag, asserted not counted", 'no count depends on it; it documents the misleading flag', False),
    ('publications/alphaxiv/2026-12-22-v30/checks.json', '"binding_rejection": 24',
     'omissions: binding_rejection 24, unavailable 111; full copy: binding_rejection 12, missing_proof 3, aborted 6, incomplete_with_exit_zero 9',
     "the review audit's categories", 'unchanged', False),
    ('publications/alphaxiv/2026-12-22-v30/publication.json', '"binding_rejection": 24', 'same counts as checks.json', "the review audit's categories", 'unchanged', False),
    (PAPER, 'The test harness credited all fifteen negative', 'harness credited all 15 (reported as harness behaviour)',
     "H22-11's flag, described as such", 'unchanged as a description; the paper does not use 15 as evidence', False),
    (PAPER, 'The checker explicitly rejected the twelve source swaps', '12 explicit rejections; 3 missing-file exceptions; only 12 are verdicts',
     'explicit verdict', 'unchanged: 12, each with an accepted positive', False),
    (PAPER, 'and credited all fifteen negative controls. Of these 135 calls, only',
     '9 copies exit 0 and credit 15 each; of 135 calls 24 explicit digest mismatches', 'explicit verdict vs flag', 'unchanged: 24 (defensible: 24)', False),
    (PAPER, 'required checker was unavailable. The harness counted any failure to',
     '111 unavailable; harness counted any failure as rejection', 'explicit vs flag', 'unchanged: 111', False),
    (PAPER, 'accept as a rejection. A positive replay failed in each of the nine',
     'a positive replay failed in each of the 9 copies', 'positive replays', 'unchanged: K22-02 finds the failing positive on the same checker in each', False),
]


def main():
    files = sorted(set(git('ls-tree', '-r', '--name-only', PIN, '--', *[s for s in SCOPE if '*' not in s]).split())
                   | {p for p in git('ls-tree', '-r', '--name-only', PIN, '--', 'experiments', 'experiments/results').split()
                      if re.fullmatch(r'experiments/[^/]+\.py|experiments/results/cnf-opus-dec22-[^/]+/[^/]+', p)})
    files = [f for f in files if not re.search(r'\.(gz|pdf|tar|xz|bz2|zip|png|cnf|rup)$', f) and 'k22-' not in f.lower()]
    ledger = []
    for f in files:
        try:
            text = show(f)
        except (subprocess.CalledProcessError, UnicodeDecodeError):
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if NAMES.search(line):
                ledger.append(dict(file=f, line=i, role=role(f), text=line.strip()[:240]))
    paper = show(PAPER).splitlines()
    evid = json.loads(show('publications/alphaxiv/2026-12-22-v30/checks.json'))['evidence']
    stmts = []
    for f, needle, what, basis, strict, changes in STATEMENTS:
        lines = show(f).splitlines()
        hits = [i for i, l in enumerate(lines, 1) if needle in l]
        assert len(hits) >= 1, (f, needle)
        stmts.append(dict(file=f, line=hits[0], all_lines=hits, quote=lines[hits[0] - 1].strip()[:300], states=what, basis=basis,
                          under_explicit_rejection_and_working_positive=strict, value_changes=changes, published=f.startswith('publications/')))
    k01 = json.loads(Path('experiments/results/k22-01-verdict-parser/verdicts.json').read_bytes())['summary']
    k02 = json.loads(Path('experiments/results/k22-02-control-reconcile/reconcile.json').read_bytes())['summary']
    cross = dict(full_copy=dict(flag=15, explicit=k01['full_copy']['negatives'].get('reject'), defensible=k02['full_copy']['defensible']),
                 omissions=dict(flag=k01['omissions_negatives']['counted_ok'], explicit=k01['omissions_negatives']['explicit_rejections'],
                                defensible=k02['omissions']['defensible']))
    assert cross == dict(full_copy=dict(flag=15, explicit=12, defensible=12), omissions=dict(flag=135, explicit=24, defensible=24))
    pub = [s for s in stmts if s['published']]
    summ = dict(pin=PIN, files_scanned=len(files), ledger_lines=len(ledger),
                ledger_by_role=dict(Counter(r['role'] for r in ledger)),
                ledger_files=dict(Counter(r['file'] for r in ledger)),
                paper_evidence_paths=[e['path'] for e in evid],
                paper_names_h22_11_i22_11_j22_10=any(NAMES.search(l) for l in paper),
                statements=len(stmts), published_statements=len(pub),
                published_values_changed=sum(s['value_changes'] for s in pub),
                statements_whose_value_changes=[f"{s['file']}:{s['line']}" for s in stmts if s['value_changes']],
                strict_vs_flag=cross)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'consumers.json').write_text(json.dumps(dict(summary=summ, statements=stmts, ledger=ledger), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
