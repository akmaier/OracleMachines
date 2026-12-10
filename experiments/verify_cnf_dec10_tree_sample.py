"""Rebuild the W111 proof panel and replay six W114 inputs. Supply a fresh certificate directory."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from experiments import claude_v100_emit_parity as emitter
from experiments import claude_w114_mto_routes as panel


def check_tree_proofs(directory):
    rows = []
    for k, p, n, clauses, pigeons, holes in panel.originals():
        variables, local_clauses, registers = holes[0]
        proof = panel.W111.proof(variables, local_clauses, registers, k, p)
        certificates = [dict(lits=variables, c=k, local=local_clauses, counter="tree", proof=proof)]
        certificates.extend(dict(lits=vs, c=k, local=local, counter="tree", ref=0)
                            for vs, local, _ in holes[1:])
        name = f"tree_{k}_{p}_{n}"
        emitter.write(directory, name, clauses, dict(kind="capacity_hall", pigeons=pigeons, holes=certificates))
        digest = sha256((directory/f"{name}.cnf").read_bytes()).hexdigest()
        rows.append(dict(k=k, p=p, n=n, name=name, lines=len(proof), sha256=digest))
    checked = emitter.verify(directory)
    assert len(checked) == len(rows) == 15 and all(v["verified"] for v in checked.values())
    for row in rows:
        row.update(verified=True, verify_cpu=checked[row["name"]]["cpu"])
    return rows


def paired_trials():
    trials = []
    for k, p in panel.CONFIGS:
        n = 8
        clauses = panel.W111.instance(k, n, p)[0]
        for form, cnf in panel.W79.presentations(f"w114:{k}:{p}:{n}", clauses, 1):
            if form == "shuffled":
                continue
            digest = sha256(panel.W6.dimacs(cnf).encode()).hexdigest()
            row = dict(k=k, p=p, n=n, presentation=form, sha256=digest)
            for tag, route in [("w34", panel.W34.route), ("cdcl", panel.V89.route)]:
                trial = panel.W79.trial(cnf, route)
                assert trial["answer"] is not True
                row[tag] = dict(answer=trial["answer"], status=trial["status"], cpu=round(trial["cpu_seconds"], 3))
            trials.append(row)
            print(row, flush=True)
    return trials


def main():
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(panel.W34.MANIFEST.read_text())
    assert all(panel.U.file_hash(f) == h for f, h in manifest["route_files"].items())
    results = dict(certificates=check_tree_proofs(directory), trials=paired_trials())
    (directory.parent/"tree-replay.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
