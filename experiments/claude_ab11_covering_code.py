"""AB11: covering codes as a small, independent exact-cover control.

Construction (external, textbook): a binary code C of length n covers radius r if every word of {0,1}^n is within Hamming
distance r of some codeword; it is perfect when the radius-r balls around codewords partition the space. Exact-cover
encoding with a candidate set K (one variable y_c per candidate centre c in K): for every word w, exactly one chosen centre
lies within distance r of w (an at-least-one clause over K ∩ B_r(w), empty if that set is empty, plus all pairwise
at-most-one clauses). SAT iff some subset of K has balls partitioning {0,1}^n, i.e. a perfect code inside K.
Before any encoding, every code used is verified exhaustively (every word's distance to the code computed), and its
uncovered words listed.
Instances (the larger pair (7, 1) and the counting control (5, 1) are frozen in protocol.json by `freeze` before `run`):
  (3, 1)  K = {000, 111}                       perfect repetition code: SAT
  (3, 1)  K = {000}                            the code after removing 111: word 111 is uncovered -> UNSAT
  (3, 1)  K = all 8 words                      SAT (any perfect code)
  (7, 1)  K = the [7, 4] Hamming code (16)     perfect: SAT (unique solution: all of K)
  (7, 1)  K = Hamming code minus one word      the removed word's ball (8 words) is uncovered -> UNSAT
  (7, 1)  K = all 128 words                    SAT
  (5, 1)  K = all 32 words                     balls of size 6 cannot partition 32 words -> UNSAT (counting)
Witnesses, each checked independently of the solver that found it:
  SAT    V89 CDCL model, decoded to the chosen centres, which are re-verified exhaustively to form an exact cover
  UNSAT  V89 CDCL refutation checked by v6's RUP checker (an empty at-least-one clause is the one-line refutation)
and the frozen v7j worker's verdict (10 s), its artifact checked by v4 / verify_model.
Reduction cost: 2^n words; |K| variables; per word 1 + C(|K ∩ B_r(w)|, 2) clauses (at most 1 + C(V(n, r), 2) with V the
ball volume), so 2^n (1 + C(V, 2)) clauses in the worst case.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ab11_covering_code freeze
  python3 -m experiments.claude_ab11_covering_code run WORK
Written by Opus (Claude Opus 5.5) for todo.md task AB11.
"""
from collections import Counter
from itertools import combinations, product
import hashlib
import json
from math import comb
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/ab11-covering-code')
PROTOCOL = OUT / 'protocol.json'


def words(n):
    return list(range(2 ** n))


def dist(a, b):
    return bin(a ^ b).count('1')


def hamming7():
    """The [7, 4] Hamming code: words whose syndrome under the parity-check matrix with columns 1..7 is zero."""
    return [w for w in words(7) if (lambda syn: syn == 0)(
        __import__('functools').reduce(lambda acc, i: acc ^ ((i + 1) if (w >> i) & 1 else 0), range(7), 0))]


def cover_report(n, r, C):
    unc = [w for w in words(n) if min((dist(w, c) for c in C), default=n + 1) > r]
    mult = Counter(sum(dist(w, c) <= r for c in C) for w in words(n))
    return dict(code_size=len(C), uncovered=[format(w, f'0{n}b') for w in unc], covered_exactly_once=mult.get(1, 0), max_multiplicity=max(mult))


def encode(n, r, K):
    var = {c: i + 1 for i, c in enumerate(K)}
    cnf = []
    for w in words(n):
        near = [var[c] for c in K if dist(w, c) <= r]
        cnf.append(tuple(near))
        cnf += [(-a, -b) for a, b in combinations(near, 2)]
    return cnf, var


def instances():
    H = hamming7()
    return [('n3_rep', 3, 1, [0b000, 0b111]), ('n3_rep_minus_111', 3, 1, [0b000]), ('n3_all', 3, 1, words(3)),
            ('n7_hamming', 7, 1, H), ('n7_hamming_minus_one', 7, 1, H[1:]), ('n7_all', 7, 1, words(7)), ('n5_all', 5, 1, words(5))]


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='AB11', start=[3, 1], larger_pair=[7, 1], counting_control=[5, 1],
                                        instances=[(name, n, r, len(K)) for name, n, r, K in instances()],
                                        hamming7=hamming7()), indent=1))
    print(PROTOCOL.read_text())


def run(work):
    from collections import Counter as C
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    import verify_certificate_v6 as V6
    proto = json.loads(PROTOCOL.read_text())
    assert proto['hamming7'] == hamming7()
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, n, r, K in instances():
        rep = cover_report(n, r, K)
        V = sum(comb(n, i) for i in range(r + 1))
        cnf, var = encode(n, r, K)
        raw = (f'p cnf {max(len(K), 1)} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
        row = dict(name=name, n=n, r=r, K=len(K), ball=V, cover=rep, perfect_possible_by_counting=(2 ** n) % V == 0,
                   variables=len(K), clauses=len(cnf), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                   worst_case_clauses=2 ** n * (1 + comb(V, 2)))
        if any(len(c) == 0 for c in cnf):
            row['witness'] = dict(kind='UNSAT', how='empty at-least-one clause (uncovered word)', checked=True)
        else:
            st = V89.cdcl([tuple(c) for c in cnf], C())
            if st[0] == 'SAT':
                chosen = [c for c in K if st[1].get(var[c])]
                ok = all(sum(dist(w, c) <= r for c in chosen) == 1 for w in words(n))
                row['witness'] = dict(kind='SAT', chosen=[format(c, f'0{n}b') for c in chosen], exact_cover_verified=ok, checked=ok)
            else:
                proof = [list(c) for c in st[1]]
                if not proof or proof[-1]:
                    proof.append([])
                ok, why = V6.check_rup(V6.V1.normalize([list(c) for c in cnf]), proof)
                row['witness'] = dict(kind='UNSAT', proof_lines=len(proof), checked=bool(ok))
        p = work / f'{name}.cnf'
        p.write_bytes(raw)
        if cnf and not any(len(c) == 0 for c in cnf):
            res = V7J.call_full('experiments.claude_x125_policy_v7i', p, 'None', work, f'{name}__v7j')
            c_, m_ = work / f'{name}__v7j.cert.json', work / f'{name}__v7j.model.json'
            art = None
            if c_.exists():
                pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_certificate_v4 as V4; ok, w = V4.verify(sys.argv[1]); sys.exit(0 if ok else 1)', str(c_)])
                art = ('UNSAT', pr.returncode == 0)
            elif m_.exists():
                pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, w = VM.verify(sys.argv[1]); sys.exit(0 if ok else 1)', str(m_)])
                art = ('SAT', pr.returncode == 0)
            row['v7j'] = dict(result=res['result'], route=res['route'], cpu=res['cpu'], artifact=art,
                              agrees=art is None or (art[1] and art[0] == row['witness']['kind']))
        rows.append(row)
        print(json.dumps(row), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(), rows=rows), indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
