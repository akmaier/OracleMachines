"""Check the G27 projection claim on archived witnesses, without producing proofs or models.

Run from the root with python3 -B -m experiments.results.cnf-opus-dec28-midnight-review.projection
"""
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from experiments.claude_g27_03_multiple import INDEX, Store, read_dimacs
from verifier.verify_certificate import check_rup

assert __debug__
root = Path("experiments/results")


def indexed(path):
    with (root / path).open() as f:
        rows = list(csv.DictReader(f))
    result = {r["source"]: r for r in rows}
    assert len(result) == len(rows)
    return result


def profile(clauses, true):
    # The simultaneous action on the CNF and model preserves the truth of each literal.
    counts = Counter((len(c), sum((abs(l) in true) == (l > 0) for l in c)) for c in clauses)
    assert all(t > 0 for _, t in counts)
    return counts


def report():
    survey = indexed("g27-03-multiple/survey.csv")
    full = indexed("u24-08-archive-table/archive_table.csv")
    extra = sorted(r["id"] for h, r in full.items() if h not in survey)
    assert len(full) == 312 and len(survey) == 307 and survey.keys() <= full.keys()
    assert all(r["verdict"] == (survey[h]["label"] if h in survey else "SAT") for h, r in full.items())
    kinds = Counter()
    for r in survey.values():
        if r["label"] == "SAT":
            assert int(r["models"]) > 0
            kinds["SAT model"] += 1
        elif int(r["rup_proofs"]):
            kinds["ordinary RUP present"] += 1
        elif "extended_rup" in r["kinds"]:
            kinds["extended RUP only"] += 1
        else:
            assert r["kinds"]
            kinds["other UNSAT only"] += 1
    assert kinds == {"SAT model": 164, "ordinary RUP present": 79,
                     "extended RUP only": 17, "other UNSAT only": 47}

    candidates = json.loads((root / "g27-03-multiple/candidates.json").read_text())["candidates"]
    assert len({c["source"] for c in candidates}) == len(candidates) == 21
    witnesses = [w for c in candidates for w in c["witnesses"]]
    assert len(witnesses) == 45 and all(w["verified"] is True for w in witnesses)
    paired = {c["source"]: c for c in candidates if c["class_"] == "models"}
    assert paired.keys() == {h for h, r in survey.items() if int(r["models"]) > 1}
    store = Store()
    differences = {}
    for entry in json.loads(INDEX.read_text())["rows"]:
        h = entry["source"]
        if h not in paired:
            continue
        cnf = next(store.get(ref, "cnf") for ref in entry["refs"] if "cnf" in ref["roles"])
        assert sha256(cnf).hexdigest() == h
        clauses = [frozenset(c) for c in read_dimacs(cnf)]
        unique = set(clauses)
        values = {}
        for ref in entry["refs"]:
            digest = ref["roles"].get("model.json")
            if not digest or digest in values:
                continue
            data = store.get(ref, "model.json")
            assert sha256(data).hexdigest() == digest
            model = json.loads(data)
            assert model["cnf_sha256"] == h
            values[digest] = set(model["true"])
        assert values.keys() == {v["digest"] for v in paired[h]["witnesses"]}
        a, b = sorted(values)
        distance = len(values[a] ^ values[b])
        assert distance == paired[h]["comparison"]["differing_variables"] > 0
        # Treating duplicate clauses as one is also invariant under signed renamings.
        x, y = (profile(unique, values[k]) for k in (a, b))
        assert x != y and profile(clauses, values[a]) != profile(clauses, values[b])
        key = min(k for k in x.keys() | y.keys() if x[k] != y[k])
        differences[h] = dict(id=full[h]["id"], models=[a, b], variables_differing=distance,
                              distinct_clauses=len(unique), clause_width=key[0],
                              true_literals=key[1], counts=[x[key], y[key]])
    assert len(differences) == len(paired) == 6

    # A sign flip carries one premise to the other. It must carry the context too.
    def accepts(units, proof):
        return check_rup([(k,) for k in units], proof)[0]

    observations = dict(same_context=[accepts([x, -1], [[]]) for x in (1, -1)],
                        transported_context=[accepts([x, -x], [[]]) for x in (1, -1)],
                        no_suffix=[accepts([1, -1], p) for p in ([], [[]])])
    assert observations == dict(same_context=[True, False], transported_context=[True, True],
                                no_suffix=[False, True])
    # Symmetric clauses allow exchanging the two models. A different count suffices
    # to separate models, but equality alone certifies no symmetry.
    assert profile([(1, 2)], {1}) == profile([(1, 2)], {2})
    assert profile([(1, 2)], {1}) != profile([(1, 2)], {1, 2})
    # Two equal counts need not give an automorphism. The unique degree-two
    # variable in this two-edge star has different truth values.
    star = [(1, 2), (1, 3)]
    assert profile(star, {1}) == profile(star, {2, 3})
    assert Counter(l for c in star for l in c) == {1: 2, 2: 1, 3: 1}
    # Each sibling ordering describes the same contradictory unit premises.
    for n in (1, 2, 4, 8, 16):
        units = list(range(1, n + 1))
        assert accepts(units + [-i for i in units], [[]])
        assert accepts([k for i in units for k in (i, -i)], [[]])

    # The counts concern full assignments to the pinned nine-bit interface.
    counts = json.loads((root / "g27-02-counts/counts.json").read_text())
    extensions = []
    for group in counts["part_b"]["A_C_invariants"]:
        width, (conflicts, forced) = group[-1]
        assert width == 9 and forced == 0
        extensions.append(2**width - conflicts)
    assert extensions == [1, 2]
    return dict(observations=observations, pinned_interface_sizes=extensions,
                originals=kinds, additional_sat_ids=extra,
                model_pairs=differences, multiple=Counter(c["class_"] for c in candidates))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
