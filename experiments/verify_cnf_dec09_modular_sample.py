"""Audit the local Boolean equations in V115's 34 regenerated V110 certificates.

Run with the directory produced by experiments.claude_v115_emit_more.
This replay checks the disjoint local groups used in this particular corpus.
"""
import argparse
from collections import Counter
import hashlib
from itertools import combinations, product
import json
from pathlib import Path

from verifier.verify_certificate import read_dimacs


def check_equations(clauses, certificate):
    modulus = certificate["q"]
    assert type(modulus) is int and modulus >= 2
    groups = certificate["groups"]
    source = {frozenset(clause) for clause in clauses}
    for group in groups:
        assert group and all(type(lit) is int and lit != 0 for lit in group)
        assert len(group) == len({abs(lit) for lit in group})
        assert frozenset(group) in source
        assert all(frozenset((-a, -b)) in source for a, b in combinations(group, 2))

    total = Counter()
    rhs = 0
    admissible = 0
    for term in certificate["terms"]:
        coefficients = {int(lit): coef for lit, coef in term["coef"].items()}
        constant, multiplier = term["c"], term["mult"]
        assert all(type(v) is int for v in [constant, multiplier, *coefficients.values()])
        index = term["index"]
        if term["kind"] == "edge":
            assert 0 <= index < len(groups)
            assert coefficients == dict.fromkeys(groups[index], 1) and constant == 1
        else:
            assert term["kind"] == "vertex" and 0 <= index < len(certificate["vertices"])
            indices, local_clauses = certificate["vertices"][index]
            assert all(0 <= i < len(groups) for i in indices)
            incident = [groups[i] for i in indices]
            literals = [lit for group in incident for lit in group]
            variables = {abs(lit) for lit in literals}
            assert len(literals) == len(variables), "repeated indicator in local equation"
            assert set(coefficients) <= set(literals)
            for clause in local_clauses:
                assert frozenset(clause) in source and {abs(lit) for lit in clause} <= variables
            for selection in product(*incident):
                true_vars = {abs(lit) for group, selected in zip(incident, selection)
                             for lit in group if (lit == selected) == (lit > 0)}
                def holds(lit):
                    return (abs(lit) in true_vars) == (lit > 0)
                if all(any(map(holds, clause)) for clause in local_clauses):
                    value = sum(coef for lit, coef in coefficients.items() if holds(lit))
                    assert (value - constant) % modulus == 0
                    admissible += 1
        for lit, coef in coefficients.items():
            weighted = multiplier * coef
            total[abs(lit)] += weighted if lit > 0 else -weighted
            if lit < 0:
                rhs -= weighted
        rhs += multiplier * constant
    assert all(v % modulus == 0 for v in total.values()) and rhs % modulus != 0
    return admissible


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cert_dir", type=Path)
    folder = parser.parse_args().cert_dir
    records = []
    for path in sorted(folder.glob("v110__*.cert.json")):
        cert = json.loads(path.read_bytes())
        assert cert["kind"] == "linear_modq"
        source = path.with_name(path.name.removesuffix(".cert.json") + ".cnf")
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        assert digest == cert["cnf_sha256"]
        records.append(dict(name=path.name, source_sha256=digest,
                            allowed_tuples_checked=check_equations(read_dimacs(source), cert)))
    assert len(records) == 34
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
