"""Invoke the archived verifiers for every F25-05 replacement, using its own locations.

From the repository root run python3 -B - < .../replay.py. No producer runs.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re

from experiments import claude_f25_06_backup_check as check

assert __debug__
for name, digest in check.CHECKERS.items():
    assert sha256(Path(name).read_bytes()).hexdigest() == digest
assert sha256(Path(check.E2.__file__).read_bytes()).hexdigest() == check.MODULE_E25_02

read = check.pinned
plans = check.tsv(read("f25-05-recovery-locations/locations.tsv"))
assert len({(p["id"], p["omitted"]) for p in plans}) == len(plans) == 330
manifest = {m["id"]: m for m in json.loads(read("c25-07-portable-manifest/manifest.json"))["manifest"]}
expected = {(m["id"], part["deposit"]) for m in manifest.values() for part in m["set"]["roles"].values()}
assert expected == {(p["id"], p["omitted"]) for p in plans}
members = {(r["deposit"], r["member"]): r for r in check.tsv(read("e25-01-backup-index/members.tsv"))}
noon = json.loads(read("cnf-opus-dec23-noon-review/replay.json"))["records"]
extra = json.loads(read("cnf-opus-dec24-noon-review/extra.json"))
early = json.loads(read("cnf-opus-dec25-early-review/audit.json"))["checked_alternatives"]
proofs = [json.loads(line) for line in read("cnf-opus-dec16-noon/proof-audit.jsonl").splitlines()]


def resolve(link):
    name, path = link.split(" ", 1)
    if name == "cnf-opus-dec23-noon-review/replay.json":
        return noon[re.fullmatch(r"\$\.records\['([a-f0-9]{64})'\]", path)[1]]
    if name == "cnf-opus-dec24-noon-review/extra.json":
        return extra[int(re.fullmatch(r"\$\[(\d+)\]", path)[1])]
    if name == "cnf-opus-dec25-early-review/audit.json":
        index = int(re.fullmatch(r"\$\.checked_alternatives\[(\d+)\]\.checked", path)[1])
        return early[index]["checked"]
    assert name == "cnf-opus-dec16-noon/proof-audit.jsonl"
    return proofs[int(re.fullmatch(r"line ([1-9]\d*)", path)[1]) - 1]


dep = check.Deposits()
used = set()
out = []
for n, plan in enumerate(plans, 2):
    if plan["outcome"] == "no replacement":
        assert not any(plan[k] for k in ("set", "receipt", "roles"))
        continue
    ident = plan["id"]
    m = manifest[ident]
    payload, hashes = {}, {}
    for location in plan["roles"].split():
        role, value = location.split("=", 1)
        digest, ref = value.split("@", 1)
        file, member = ref.split("!", 1)
        assert role not in hashes and file != plan["omitted"]
        pin = members[file, member]
        b = dep.member(file, member)
        assert len(b) == int(pin["stored_bytes"]) and sha256(b).hexdigest() == pin["stored_sha256"]
        payload[role] = gzip.decompress(b) if b.startswith(b"\x1f\x8b") else b
        hashes[role] = sha256(payload[role]).hexdigest()
        assert hashes[role] == pin["content_sha256"] == digest
        used.add((file, member))

    assert hashes["cnf"] == m["source"] and plan["verdict"] == m["verdict"]
    same = hashes == {k: v["sha256"] for k, v in m["set"]["roles"].items()}
    assert (plan["set"], plan["outcome"]) == (("selected", "another copy") if same
                                             else ("alternate", "another answer"))
    rec = resolve(plan["receipt"])
    if "hashes" in rec:
        assert rec["hashes"] == hashes
        verifier = "verifier/" + rec["verifier"]
    else:
        assert rec["id"] == ident and hashes == {"cnf": rec["sha256"], "rup": rec["proof_sha256"]}
        verifier = m["set"]["verifier"]
    assert verifier in check.CHECKERS
    if "model.json" in payload:
        assert m["verdict"] == "SAT"
        result = check.E2.run("model", payload, verifier=verifier)
    elif "cert.json" in payload:
        assert m["verdict"] == "UNSAT"
        result = check.run_cert(payload, verifier)
    else:
        assert m["verdict"] == "UNSAT"
        result = check.E2.run("proofs", payload, rec, ident, verifier)
    assert result["result"] == "accepted" and result["rc"] == 0, (n, ident, result)
    out.append(dict(line=n, id=ident, verdict=m["verdict"], evidence=plan["set"],
                    verifier=verifier, result=result["result"]))

assert len(out) == 212 and len(used) == 476
print(json.dumps(dict(checked=len(out), originals=len({r["id"] for r in out}), locations=len(used),
                      locations_tsv=check.PINS["f25-05-recovery-locations/locations.tsv"],
                      results=Counter((r["evidence"] + " " + r["verdict"]) for r in out),
                      verifiers=Counter(r["verifier"] for r in out), receipts=out),
                 indent=2, sort_keys=True))
