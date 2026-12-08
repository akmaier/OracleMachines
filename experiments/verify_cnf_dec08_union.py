"""Replay a frozen Opus union and check truth on each raw DIMACS source.

Example: python3 -m experiments.verify_cnf_dec08_union F106 --workers 4 > replay.jsonl
Requires the Z3 executable (use --z3 if it is outside PATH).
"""
import argparse
from collections import Counter
import json
from multiprocessing import get_context
import subprocess

from experiments import claude_f106_union, claude_f114_union
from experiments.cnf_two_center_router import physical_normalize
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

FREEZES = {"F106": claude_f106_union, "F114": claude_f114_union}


def source_key(row):
    return row["panel"], row["name"], row["sha256"]


def check_item(args):
    freeze, executable, source, archived = args
    raw = source["raw"]
    digest = source_hash(physical_normalize(raw, Counter()))
    assert digest == archived["sha256"]
    variables = max((abs(literal) for clause in raw for literal in clause), default=0)
    dimacs = [f"p cnf {variables} {len(raw)}"]
    dimacs.extend(" ".join(map(str, (*clause, 0))) for clause in raw)
    oracle = subprocess.run(
        [executable, "-dimacs", "-in"], input="\n".join(dimacs) + "\n",
        capture_output=True, text=True, timeout=45, check=True,
    )
    lines = oracle.stdout.splitlines()
    assert lines[0] in {"s SATISFIABLE", "s UNSATISFIABLE"}
    sat = lines[0] == "s SATISFIABLE"
    assert sat == archived["truth"]
    if sat:
        model = {int(lit) for line in lines if line.startswith("v ") for lit in line[2:].split()}
        assert all(any(lit in model for lit in clause) for clause in raw)
    result = trial(raw, sat, FREEZES[freeze].route, cutoff=True)
    return dict(panel=source["panel"], name=source["name"], sha256=digest, sat=sat,
                status=result["status"], within=result["within_budget"], cpu=result["cpu_seconds"],
                archived=archived["new_status"], fallback=archived["fallback"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("freeze", choices=FREEZES)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--z3", default="z3")
    args = parser.parse_args()
    module = FREEZES[args.freeze]
    manifest = json.loads(module.MANIFEST.read_text())
    for name, digest in manifest["route_files"].items():
        assert module.U.file_hash(name) == digest, name
    raw = module.inputs()
    archived = [json.loads(line) for line in (module.OUT / "run.jsonl").read_text().splitlines()
                if line.startswith('{"panel"')]
    assert len(raw) == 1489
    assert list(map(source_key, raw)) == list(map(source_key, manifest["inputs"])) == list(map(source_key, archived))
    cases = ((args.freeze, args.z3, source, row) for source, row in zip(raw, archived))
    with get_context("spawn").Pool(args.workers) as pool:
        for record in pool.imap_unordered(check_item, cases):
            print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
