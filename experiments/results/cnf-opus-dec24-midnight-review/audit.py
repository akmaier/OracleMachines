"""Reconcile O23 review totals against archived records. Run from the repository root."""
from collections import Counter, defaultdict
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile

if not __debug__:
    raise RuntimeError("Enable assertions for the review")

R = Path("experiments/results")
manifest = json.loads((R / "o23-08-portable-manifest/manifest.json").read_bytes())["rows"]
reports = {}
for key, row in manifest.items():
    data = Path(row["output"]).read_bytes()
    assert row["output_identical"] and row["command_succeeded"]
    assert sha256(data).hexdigest() == row["export_output_sha256"] == row["output_sha256"]
    reports[key] = json.loads(data)
assert len(reports) == 7

index = json.loads((R / "i22-05-aggregate-index/index.json").read_bytes())["rows"]
labels = {r["source"]: r["label"] for r in index}
trials = json.loads((R / "k22-04-dec14-index/index.json").read_bytes())["trials"]
extra = {t["original_sha256"]: t["label"] for t in trials if t["completed"]}
assert len(labels) == 307 and len(extra) == 6 and len(labels.keys() & extra.keys()) == 1
assert all(labels.get(k, v) == v for k, v in extra.items())
labels.update(extra)
assert Counter(labels.values()) == {"SAT": 169, "UNSAT": 143}

def bundle(roles):
    return tuple(sorted(roles.items()))

refs = Counter()
without = Counter()
other_sources = set()
for row in index:
    for ref in row["refs"]:
        roles = ref["roles"]
        assert row["source"] == roles["cnf"]
        if "rup" in roles:
            refs[bundle(roles)] += 1
        else:
            without[next((k for k in roles if k != "cnf"), "input_only")] += 1
            if len(roles) > 1:
                other_sources.add(row["source"])
proofs = reports["O23-01"]["bundles"]
assert len(proofs) == len(refs) == 100
assert Counter({bundle(p["digests"]): len(p["refs"]) for p in proofs}) == refs
pairs = {(p["source"], p["digests"]["rup"]) for p in proofs}
sources = {s for s, _ in pairs}
assert all(labels[s] == "UNSAT" for s in sources)
for p in proofs:
    a, b, c = (p[k] for k in ("original", "substituted", "missing"))
    assert p["source"] == p["digests"]["cnf"] != b["donor_source"]
    assert (b["donor_source"], b["donor_rup"]) in pairs and b["donor_rup"] != p["digests"]["rup"]
    assert a["n23_01_credit"] and a["checked"] == "ACCEPT"
    assert b["n23_01_credit"] and b["checked"].startswith("REJECT: lemma not RUP")
    assert not c["n23_01_credit"] and c["checked"].startswith("checker error (exit 1): FileNotFoundError")
controls = reports["O23-03"]["copies"]
bad = [c for c in controls if c["malformation"] != "unmodified"]
assert len(bad) == 44 and all(c["diagnostics"] for c in bad)
unchanged = [c for c in controls if c["malformation"] == "unmodified"]
assert len(unchanged) == 4 and all(c["n23_01_credit"] is True for c in unchanged)
assert all(c["n23_01_credit"] is not True for c in bad)
denied = sum(c["n23_01_credit"] is False for c in bad)
errors = sum(str(c["n23_01_credit"]).startswith("exception") for c in bad)
assert (denied, errors) == (32, 12)

# Rehash each distinct location once, including the certificate and proof separately.
ledger = json.loads((R / "cnf-opus-dec23-evening-review/audit.json").read_bytes())["verified"]
entries = reports["O23-02"]["entries"]
by_log = {e["log"]: e for e in entries}
assert len(by_log) == len(entries) == 252
assert Counter((x["run"], x["call"], bundle(x["hashes"])) for x in ledger) == Counter(
    (x["run"], x["call"], bundle(x["bundle"])) for x in entries)
locations = defaultdict(dict)
n_locations = 0
for e in entries:
    assert set(e["locations"]) == set(e["bundle"])
    for role, files in e["locations"].items():
        assert files
        for f in files:
            path, _, member = f["location"].partition("!")
            target = e["bundle"][role]
            assert locations[path].setdefault(member, target) == target
            n_locations += 1
certs = {}
cert_hashes = {e["bundle"]["cert.json"] for e in entries if "cert.json" in e["bundle"]}
for path, members in locations.items():
    if "" in members:
        with gzip.open(path) as stream:
            assert len(members) == 1 and sha256(stream.read()).hexdigest() == members[""]
        continue
    with tarfile.open(path) as archive:
        found = set()
        for member in archive:
            if member.name not in members:
                continue
            assert member.isfile() and member.name not in found
            found.add(member.name)
            digest = members[member.name]
            body = archive.extractfile(member).read()
            assert sha256(body).hexdigest() == digest
            if digest in cert_hashes:
                certs[digest] = json.loads(body)
        assert found == members.keys()
multiplicity = Counter(bundle(x["bundle"]) for x in entries)
assert len(multiplicity) == 220 and n_locations == 1023
assert sum(n > 1 for n in multiplicity.values()) == 14

# Read the selected positions in the eight raw logs, including repeated call names.
def read_position(at):
    path, where = at.split(" ", 1)
    if path.endswith(".jsonl"):
        line = int(where.split()[1])
        return json.loads((R / path).read_bytes().splitlines()[line - 1], parse_float=Decimal)
    data = json.loads((R / path).read_bytes(), parse_float=Decimal)
    route, offset = where[:-1].split("[")
    for key in route.split(".")[1:]:
        data = data[key]
    return data[int(offset)]

times = reports["O23-07"]["rows"]
assert len({r["at"] for r in times}) == len(times) == 283
fit, over, hashes, phases = {}, {}, Counter(), {}
residuals = []
stored = 0
for r in times:
    pos, src = r["at"], r["source"]
    raw = read_position(pos)
    cpu = raw.get("worker_cpu", raw.get("cpu"))
    assert cpu == Decimal(r["worker"]) and raw["checker_cpu"] == Decimal(r["checker"])
    assert labels[src] == r["verdict"]
    assert raw["replay"] == ("model:ok" if labels[src] == "SAT" else "cert:ok")
    total = cpu + raw["checker_cpu"]
    assert Decimal(r["sum"]) == total
    if "fits_10s" in raw:
        stored += 1
        assert raw["fits_10s"] == (total <= 10)
        assert raw.get("total", raw.get("total_cpu")) == total
    assert abs(total - 10) > Decimal("0.001")
    if total > 10:
        over[pos] = total
        continue
    fit[pos] = total
    if raw.get("solve_cpu") is not None:
        subtotal = raw["solve_cpu"] + raw["emission_cpu"] + raw["inprocess_verify_cpu"]
        residuals.append(cpu - subtotal)
        phases[src] = labels[src]
    if pos in by_log:
        e = by_log[pos]
        roles = e["bundle"]
        assert src == e["source"] == roles["cnf"] and (r["call"], r["run"]) == (e["call"], e["run"])
        if "rup" in roles:
            cert = certs[roles["cert.json"]]
            assert cert["cnf_sha256"] == src and isinstance(cert["proof"], str)
            assert roles["rup"] not in json.dumps(cert)
    if raw.get("witness_sha256"):
        assert pos in by_log and src not in phases
        role = "model.json" if labels[src] == "SAT" else "cert.json"
        assert raw["witness_sha256"] == by_log[pos]["bundle"][role]
        assert ("rup" in by_log[pos]["bundle"]) == (role == "cert.json")
        hashes[src] += 1
missing = reports["O23-04"]["rows"]
assert by_log.keys() <= fit.keys()
assert fit.keys() - by_log.keys() == {r["at"] for r in missing}
assert all(not r["filed_under_own_run"] and not r["witness_digest_in_row"] for r in missing)
assert len(missing) == 30 and len({r["source"] for r in missing}) == 5
timed = {e["source"]: labels[e["source"]] for e in entries}
assert {r["source"] for r in missing} <= timed.keys()
assert Counter(timed.values()) == {"SAT": 123, "UNSAT": 92}
for fields in reports["O23-05"]["logs"].values():
    observed = {c["copy"]: c["n23_09"]["fit"] for c in fields["controls"]}
    assert observed == {"checker_cpu removed": False, "replay label removed": True}
exposure = reports["O23-05"]["logs"]
serial = {r["source"]: r["verdict"] for r in times if r["at"] in fit
          and not exposure[r["at"].split()[0]]["checker_reading_exposed_to_siblings"]}
assert Counter(serial.values()) == {"SAT": 9, "UNSAT": 7}
assert len(fit) == 282 and len(over) == 1 and stored == 249
assert len(phases) == len(hashes) == 4 and phases.keys().isdisjoint(hashes)
assert set(hashes.values()) == {3} and len(residuals) == 12
assert sorted(residuals) == sorted(Decimal(r["residual"]) for r in reports["O23-06"]["rows"] if r["qualifying"])
print(json.dumps(dict(
    reviewed="521fc2f22", answers=Counter(labels.values()), timed=Counter(timed.values()),
    serial_in_selection=Counter(serial.values()),
    indexed_references_without_rup=without, indexed_references_with_rup=sum(refs.values()),
    proof_bundles=Counter(p["checker"] for p in proofs), distinct_proof_files=len({h for _, h in pairs}),
    proof_sources=len(sources), only_rup_sources=len(sources - other_sources),
    controls=dict(original_accepted=len(proofs), substituted_rejected=len(proofs), missing_file_errors=len(proofs)),
    malformed=dict(credit_false=denied, exceptions=errors, credited_unchanged_controls=len(unchanged)),
    ledger_entries=len(entries), location_references=n_locations, distinct_locations=sum(map(len, locations.values())),
    distinct_bundles=len(multiplicity), repeated_calls_including_first=sum(n for n in multiplicity.values() if n > 1),
    logged_digest_inputs=Counter(labels[s] for s in hashes), logged_digest_calls=Counter(labels[s] for s in hashes.elements()),
    phase_inputs=Counter(phases.values()), partial_phase_residual_range=list(map(str, (min(residuals), max(residuals)))),
    selected_rows=len(times), stored_totals=stored, fits=len(fit), unindexed=len(missing),
    maximum_fit=str(max(fit.values())), minimum_over=str(min(over.values()))), sort_keys=True, indent=2))
