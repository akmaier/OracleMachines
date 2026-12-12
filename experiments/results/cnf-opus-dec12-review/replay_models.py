"""Replay W24's 36 totalizer inputs and their first X104 transform; retain model copies for an independent check."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

if sys.argv[1] == "worker":
    from experiments import claude_x88_counter_model as solver
    sys.path.insert(0,"verifier")
    import verify_model as vm
    verify = vm.verify
    def retain(path):
        ok, reason = verify(path)
        if ok:
            path.with_suffix(".saved").write_bytes(path.read_bytes())
        return ok, reason
    vm.verify = retain
    solver.worker(*sys.argv[2:4])
    raise SystemExit

from experiments import claude_w6_cold_union as cold
from experiments import claude_v62_encoded_capacity as generator
from experiments import claude_v88_signed_dispatch as renamer
from experiments import claude_x75_class_invariance as signed
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.cnf_two_center_router import physical_normalize
from collections import Counter
out = Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
rows = [r for l in Path("experiments/results/x104-renamed-models/run.jsonl").read_text().splitlines()
        if (r:=json.loads(l))["panel"]=="w24" and r["seed"] in (None,104104)]
def run(row):
    _, k, n, sat, pres = row["name"].split("_",4)
    k,n = int(k),int(n)
    clauses = [tuple(c) for c in generator.wphp(k,n,bool(int(sat)),"totalizer")]
    if pres!="original":
        assert pres=="renamed",pres
        clauses=renamer.rename(clauses,f'w10:totalizer:{k}:{n}:{bool(int(sat))}')
    if row["seed"] is not None:
        clauses=signed.transform(clauses,row["seed"])
    raw=cold.dimacs(clauses).encode()
    byte_hash=sha256(raw).hexdigest()
    normalized=source_hash(physical_normalize(clauses,Counter()))
    assert (normalized if row["seed"] is None else byte_hash)==row["sha256"]
    name=f"{row['id']}_{row['seed']}";src=out/f"{name}.cnf"
    src.write_bytes(raw)
    proc=subprocess.run([sys.executable,__file__,"worker",str(src),str(out)],capture_output=True,text=True)
    events=[json.loads(l) for l in proc.stdout.splitlines() if l.startswith("{")]
    final=next((e for e in events if 'final' in e),{})
    result=final.get("final","timeout" if proc.returncode in (-24,-9) else "error")
    assert result in ("model","no placement","timeout"),(result,proc.stderr)
    record=dict(name=name,sha256=byte_hash,normalized_sha256=normalized,archive_sha256=row["sha256"],truth=row["truth"],seed=row["seed"],result=result,cpu=final.get("cpu"))
    if result=="model":
        model=json.loads((out/f"{name}__x88.model.saved").read_bytes())
        true=set(model["true"])
        assert model["cnf_sha256"]==byte_hash and all(any((abs(lit) in true)==(lit>0) for lit in clause) for clause in clauses)
        record["clauses_checked"]=len(clauses)
    return record
assert len(rows)==72
with ThreadPoolExecutor(2) as pool, (out/"models.jsonl").open("w") as log:
    for row in pool.map(run,rows):
        print(json.dumps(row),file=log,flush=True)
