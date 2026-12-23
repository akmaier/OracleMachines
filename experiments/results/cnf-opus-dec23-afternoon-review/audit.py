"""Read-only checks on the Dec 23 archive. Run at repository root with assertions on."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import gzip
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path.cwd()))
from experiments import claude_m23_01_acceptance as protocol
from experiments import claude_m23_05_k20_22_provenance as provenance

R = Path("experiments/results")
PIN = "dd15e053df56469747e402a2360678e0790a618b"
assert __debug__


def read(name):
    return json.loads((R / name).read_bytes())


def git(*args):
    return subprocess.check_output(["git", *args])


def selection():
    rows = read("l22-04-selection-reconcile/selection.json")["rows"]
    labels = {r["source"]: r["verdict"] for r in rows}
    strict = read("m23-01-acceptance/acceptance.json")
    indexed = read("i22-05-aggregate-index/index.json")["rows"]
    trials = read("k22-04-dec14-index/index.json")["trials"]
    accepted = {t["original_sha256"] for t in trials
                if t["completed"] and t["result"] == "certified" and t["witness_sha256"]}
    inclusive = accepted.copy()
    mismatch = []
    statuses = Counter()
    for record in indexed:
        source = record["source"]
        for ref in record["refs"]:
            roles = ref["roles"]
            assert roles["cnf"] == source
            if ref["result"] == "not run (no file) (E21-11 fresh)":
                assert set(roles) == {"cnf"} and ref["timeout"]
                statuses["no file"] += 1
                continue
            assert ref["result"] in {
                "accepted (E21-11 fresh)", "recorded success", "rc 0 ACCEPT",
                "positive; SAT subset and bare empty rejected",
                "accepted (oracle-model-1; review verify_archives.py)",
                "accepted (oracle-cert-1; review verify_archives.py)",
                "accepted (oracle-cert-11; review verify_archives.py)",
                "ACCEPT (G22-11 bundle replay)", "None (G22-11 bundle replay)",
                "verify_certificate_v11 rc 0 ACCEPT",
                'verify_certificate_v11 rc 0 ACCEPT; verify_certificate_v4_fast rc 0 {"total": 1, "failed": 0}'}
            statuses["reported success"] += 1
            if "model.json" in roles:
                assert labels[source] == "SAT"
                if "verify_model" not in ref["verifier"]:
                    mismatch.append((source, ref))
                    continue
            else:
                assert labels[source] == "UNSAT"
                assert "cert.json" in roles or "check_saved" in ref["verifier"]
            inclusive.add(source)
            if not ref["timeout"]:
                accepted.add(source)
    for key, group in (("in_completed", accepted), ("in_inclusive", inclusive)):
        assert group == {r["source"] for r in strict["rows"] if r[key]}
    assert len(accepted) == 309 and len(inclusive) == 311
    assert len(mismatch) == 18 and len(set(labels) - inclusive) == 1
    source, = set(labels) - inclusive
    checked = read("cnf-opus-dec23-noon-review/replay.json")["records"][source]
    assert checked["verifier"] == "verify_model.py" and not checked["timeout"]
    missing = Counter(r["call"].split("__")[0] for _, r in mismatch)
    assert len(missing) == 6 and missing["03446"] == 3
    assert all(r["result"] == "accepted (E21-11 fresh)" for _, r in mismatch)
    # Reuse the previously reviewed model checker on every mislabeled reference.
    replay = runpy.run_path(str(R / "cnf-opus-dec23-noon-review/replay.py"))
    models = set()
    for s, ref in mismatch:
        bodies = {role: replay["payload"](locations[-1]) for role, locations in ref["deposits"].items()}
        assert replay["verify"](s, "SAT", bodies, ref["roles"])["verifier"] == "verify_model.py"
        models.add(ref["roles"]["model.json"])
    assert any(r["roles"] == checked["hashes"] and r["call"] == checked["call"]
               and r["run"] == checked["run"] for _, r in mismatch)
    assert accepted | {source} == {r["source"] for r in rows if r["in_completed"]}
    probe = next(r for r in indexed if r["source"].startswith("abd18d3c"))
    assert len(probe["refs"]) == 3
    tests = {}
    for name, value in [("explicit rejection", "REJECT: control"),
                        ("null model digest", None), ("empty model digest", ""),
                        ("unrelated model digest", "f" * 64)]:
        copy = deepcopy(probe)
        for ref in copy["refs"]:
            if name == "explicit rejection":
                ref["result"] = value
            else:
                assert ref["roles"]["model.json"] != value
                ref["roles"]["model.json"] = value
        tests[name] = protocol.rows_strict([copy], [])[0]["in_completed"]
    assert list(tests.values()) == [False, True, True, True]
    return rows, dict(references=statuses, mismatched_models=missing, named_completed=len(accepted),
                      named_inclusive=len(inclusive), checked_model=checked,
                      replayed_model_references=len(mismatch), distinct_model_hashes=len(models),
                      strict_credits_on_disposable_copies=tests)


def clean_controls():
    old = read("m23-02-w1-clean/w1.json")
    pin = old["summary"]["pin"]
    paths = [k for k, v in old["reads"].items() if v["state"] == "tracked at pin"]
    module = "experiments/claude_l22_07_control_scope.py"
    assert not git("ls-tree", "-r", pin, "--", "experiments/results/w1-checker-fix/negative-controls")
    with tempfile.TemporaryDirectory() as work:
        for path in paths + [module]:
            target = Path(work) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git("show", f"{pin}:{path}"))
        cmd = ('import sys,json; sys.path.insert(0,"."); '
               'from experiments.claude_l22_07_control_scope import collect; print(json.dumps(collect()))')
        rows = json.loads(subprocess.check_output([sys.executable, "-I", "-c", cmd], cwd=work))
    assert len(rows) == 271
    bound = [r for r in rows if r["cls"] == "explicit rejection on an intact, correctly bound input"
             and r["evidence"] == "transcript"]
    w1 = [r for r in rows if r["source"] == "W1"]
    assert len(w1) == 15 and all(r["cls"] == "explicit rejection of the witness, source binding not recorded" for r in w1)
    assert [r["source"] for r in bound] == ["E21-03"]
    return dict(pin=pin, tracked_data=len(paths), records=len(rows),
                intact_rejections_with_transcript=len(bound), unbound_W1=len(w1))


def timed_deposit(k21):
    folder = R / "e21-01-timer-deposit"
    name = "k20-21" if k21 else "k20-22-y2018"
    files = read("e21-01-timer-deposit/index.json")["k20_21" if k21 else "k20_22_y2018"]
    rows = (read("k20-21-r1908-fresh/run.json") if k21 else
            read("k20-22-replay-cpu/run.json")["y2018"])["rows"]
    def key(r):
        return (r["name"], r["run"]) if k21 else r["id"]
    mapping = {key(f): f for f in files}
    assert len(rows) == len(files) == len(mapping) == len(set(map(key, rows)))
    seen, fit, over = set(), set(), {}
    with tarfile.open(folder / (name + ".tar.gz")) as tf:
        for row in rows:
            entry = mapping[key(row)]
            parts = entry["files"]
            blobs = {}
            for role, part in parts.items():
                data = tf.extractfile(part["sha256"]).read()
                assert sha256(data).hexdigest() == part["sha256"]
                blobs[role] = data
            witness = "model.json" if row["answer"] else "cert.json"
            digest = sha256(blobs["cnf"]).hexdigest()
            assert digest == entry["original_sha256"] == json.loads(blobs[witness])["cnf_sha256"]
            assert row["result"] == "certified" and row["replay"] == entry["recorded_replay"]
            assert row["checker_cpu"] == entry["recorded_checker_cpu"]
            if k21:
                assert digest.startswith(row["name"])
                assert row["witness_sha256"] == sha256(blobs[witness]).hexdigest()
            else:
                assert not any("sha256" in field for field in row)
            seen.add(digest)
            cpu = Decimal(str(row["cpu"])) + Decimal(str(row["checker_cpu"]))
            assert cpu == Decimal(str(row["total"])) and (cpu <= 10) == row["fits_10s"]
            if cpu <= 10:
                fit.add(digest)
            else:
                over[key(row)] = str(cpu)
    return fit, dict(rows=len(rows), sources=len(seen), fits=len(fit), over=over,
                     execution_witness_hashes=len(rows) if k21 else 0)


def deposit_control():
    data = provenance.load()
    entry, = [e for e in data["idx"] if e["id"] == "02814"]
    del entry["files"]["cert.json"]
    changed, = [r for r in provenance.classify(data) if r["id"] == "02814"]
    assert changed["cls"] == "direct" and not changed["witness_cnf_sha256"] and changed["fit"]
    return dict(id=entry["id"], witness_removed=True, classification=changed["cls"],
                timing_flag=changed["fit"])


def executions():
    identity = read("m23-07-call-identity/identity.json")["rows"]
    assert len({(x["file"], x["at"]) for x in identity}) == len(identity) == 276
    logs, ids, sources = {}, set(), {}
    w6 = (R / "x251-php-table/w6/run.jsonl").read_text().splitlines()
    for entry in map(json.loads, w6):
        assert entry["id"] not in sources
        sources[entry["id"]] = entry["bytes_sha256"]
    by_file = Counter()
    fits, original = 0, 0
    for x in identity:
        if x["file_class"] != "execution log":
            continue
        file, at = x["file"], x["at"]
        if file not in logs:
            text = Path(file).read_text()
            logs[file] = (list(map(json.loads, text.splitlines())) if file.endswith("jsonl")
                          else json.loads(text))
        records = logs[file]
        if at.startswith("line "):
            r = records[int(at.split()[1]) - 1]
        else:
            if at.startswith("$.T19-23"):
                records = records["T19-23"]
            r = records[int(at.split("[")[1][:-1])]
        assert r["id"] == x["w6_id"] and r["result"] == x["result"]
        worker, checker = r.get("worker_cpu", r.get("cpu")), r.get("checker_cpu")
        assert (worker, checker) == (x["worker"], x["checker"])
        fits_budget = (r["result"] == "certified" and checker is not None
                       and Decimal(str(worker)) + Decimal(str(checker)) <= 10)
        assert fits_budget == x["fit"]
        by_file[file] += 1
        if fits_budget:
            fits += 1
            original += int(x["original"])
            ids.add(r["id"])
    assert (sum(by_file.values()), fits, original, len(ids)) == (142, 71, 41, 12)
    copies = [r for r in identity if r["identity"] == "later copy"]
    assert len(copies) == 112 and sum(r["fit"] for r in copies) == 1
    assert Counter(len(set(c["copy_of"])) for c in copies) == {1: 102, 2: 10}
    targets = {x["file"] + " " + x["at"]: x for x in identity if x["file_class"] == "execution log"}
    for copy in copies:
        for claim in copy["claims"]:
            assert claim["candidates"] == 1
            row = targets[claim["copy_of"]]
            assert claim["id"] == row["w6_id"] and claim["worker"] == row["worker"]
            assert claim["arm"] == row["exec_fields"]["arm"]
    return {sources[i] for i in ids}, dict(files=len(logs), rows=len(identity),
        executions=sum(by_file.values()), fitting_executions=fits, original_fits=original,
        fitting_sources=sorted(ids), later_copies=len(copies), fitting_copies=1,
        references_in_copies=sum(len(x['claims']) for x in copies))


def unresolved():
    # Match the saved records to their input bytes' identifiers, without reading host scratch.
    trace = read("m23-09-success-trace/trace.json")["records"]
    counts = Counter()
    for r in trace:
        with Path(r["file"]).open() as f:
            if r["at"].startswith("line "):
                line = int(r["at"].split()[1])
                row = next(json.loads(text) for i, text in enumerate(f, 1) if i == line)
            else:
                assert r["at"] == "$.rows[13]"
                row = json.load(f)["rows"][13]
        assert r["sha256"] in row.values()
        counts[r["w6_id"]] += 1
    assert counts == {"02186": 1, "02535": 19, "03116": 2, "03201": 2, "03231": 2}
    files = read("m23-08-name-only-proofs/proofs.json")["files"]
    digests = set()
    for item in files:
        raw = Path(item["file"]).read_bytes()
        assert sha256(raw).hexdigest() == item["gz_sha256"]
        proof = gzip.decompress(raw)
        assert sha256(proof).hexdigest() == item["proof_sha256"]
        assert len(proof.splitlines()) == item["logged_lines"]
        digests.add(item["ledger"]["sha256"])
    assert len(digests) == 6
    overlap = {r["w6_id"] for r in trace if r["sha256"] in digests}
    assert overlap == {"02186", "03201", "03231"}
    return dict(reports_by_id=counts, archived_proof_files=len(files),
                shared_ledger_ids=sorted(overlap), proof_replay="not established")


def paths():
    index = read("m23-12-index/index.json")["index"]
    tracked = set(git("ls-tree", "-r", "-t", "--name-only", PIN).decode().splitlines())
    declared = {p for x in index for p in x["paths_resolve"]}
    assert not declared - tracked
    ignored = {p for p in read("m23-02-w1-clean/w1.json")["reads"] if "/negative-controls/" in p}
    assert len(ignored) == 30 and not ignored & tracked
    return dict(revision=PIN, indexed_paths_present=len(declared), untracked_W1_dependencies=len(ignored))


def main():
    rows, evidence = selection()
    a, first = timed_deposit(False)
    b, second = timed_deposit(True)
    manifest = {r["sha256"] for r in read("r19-08-skyscrapers9/manifest.json")}
    for digest in b:
        for scope in (manifest, {r["source"] for r in rows}):
            assert {s for s in scope if s.startswith(digest[:16])} == {digest}
    c, third = executions()
    assert len(a | b | c) == len(a) + len(b) + len(c) == 215
    assert a | b | c == {r["source"] for r in rows if r["timing"] == "fit"}
    counts = Counter(r["verdict"] for r in rows if r["source"] in a | b | c)
    assert counts == {"SAT": 123, "UNSAT": 92}
    print(json.dumps(dict(selection=evidence, unresolved=unresolved(), clean=clean_controls(), index=paths(),
                          k20_22=first, k20_21=second, x251=third, mixed_times=counts,
                          missing_witness_control=deposit_control()),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
