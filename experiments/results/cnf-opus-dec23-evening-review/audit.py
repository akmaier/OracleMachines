"""Audit existing timing rows and check their retained files. No solving or retiming."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

assert __debug__
sys.path.insert(0, str(Path.cwd()))
from experiments.claude_m23_07_call_identity import resolve

R = Path("experiments/results")


def read(path):
    return json.loads((R / path).read_bytes())


def tally(group, labels):
    return dict(total=len(group), verdicts=Counter(labels[x] for x in group))


def timing_rows(indexed):
    labels = read("l22-04-selection-reconcile/selection.json")["rows"]
    fit_sources = {r["source"] for r in labels if r["timing"] == "fit"}
    labels = {r["source"]: r["verdict"] for r in labels}
    refs = {(r["run"], r["call"]): (x["source"], r) for x in indexed for r in x["refs"]}
    assert len(refs) == sum(len(x["refs"]) for x in indexed) == 661
    assert len(indexed) == len({s["source"] for s in indexed}) == 307
    no_file, = [k for k, (_, r) in refs.items() if set(r["roles"]) == {"cnf"}]
    assert no_file == ("Y20-18", "02780") and refs[no_file][1]["timeout"]
    w6 = {r["id"]: r["bytes_sha256"] for r in
          map(json.loads, (R / "x251-php-table/w6/run.jsonl").read_text().splitlines())}
    manifest = read("r19-08-skyscrapers9/manifest.json")
    prefixes = {r["name"]: r["sha256"] for r in manifest}
    assert len(prefixes) == len(manifest)
    records = read("n23-09-timing-records/records.json")["records"]
    assert len({r["at"] for r in records}) == len(records) == 283
    times, phases, hashed, saved = set(), set(), set(), set()
    counts, missing, checks = Counter(), Counter(), []
    replay = runpy.run_path(str(R / "cnf-opus-dec23-noon-review/replay.py"))
    for entry in records:
        name, pos = entry["at"].split(" ", 1)
        raw = resolve(str(R / name), pos)
        run = name[:6].upper()
        if run == "K20-21":
            source = prefixes[raw["name"]]
            call = f"{raw['name']}_{raw['run']}"
        else:
            source = w6[raw["id"]]
            if run == "K20-22":
                call = raw["id"]
            elif "pair" in raw:
                call = f"{raw['id']}_p{raw['pair']}_{raw['arm']}"
            else:
                if run == "T19-15":
                    assert pos.startswith("$.T19-23[")
                    run = "T19-23"
                call = f"{raw['id']}__{raw['arm']}"
        assert source == entry["source"]
        worker, checker = raw.get("worker_cpu", raw.get("cpu")), raw["checker_cpu"]
        assert all(type(v) in (float, int) and v >= 0 for v in (worker, checker))
        assert (str(worker), str(checker)) == (entry["worker"], entry["checker_cpu"])
        total = Decimal(str(worker)) + Decimal(str(checker))
        assert raw["result"] == "certified"
        role = "model.json" if labels[source] == "SAT" else "cert.json"
        assert raw["replay"] == entry["replay"] == role.split(".")[0] + ":ok"
        assert entry["fit"] == (total <= 10)
        if total > 10:
            assert (run, call, str(total)) == ("K20-22", "01257", "10.135")
            continue
        times.add(source)
        counts["fit"] += 1
        if not {"total", "total_cpu"}.intersection(raw):
            counts["sum_only_in_audit"] += 1
        else:
            assert Decimal(str(raw.get("total", raw.get("total_cpu")))) == total
        has_phases = all(type(raw.get(k)) in (float, int) for k in
                         ("solve_cpu", "emission_cpu", "inprocess_verify_cpu"))
        assert has_phases == (entry["phase_status"] == "all recorded")
        if has_phases:
            phases.add(source)
            counts["phase_fields"] += 1
        if (run, call) not in refs:
            assert entry["witness"] == "none located" and not raw.get("witness_sha256")
            missing[run] += 1
            continue
        src, ref = refs[run, call]
        assert src == source == ref["roles"]["cnf"] and not ref["timeout"]
        if "witness_sha256" in raw:
            assert raw["witness_sha256"] == ref["roles"][role]
            hashed.add(source)
            counts["witness_hash_in_log"] += 1
        saved.add(source)
        checks.append((source, run, call, ref))
    assert missing == {"T19-23": 25, "K20-20": 5}
    assert fit_sources == times == saved and len(times) == 215
    assert len(phases) == len(hashed) == 4 and phases.isdisjoint(hashed)
    assert len({(run, call) for _, run, call, _ in checks}) == len(checks) == 252
    assert counts == {"fit": 282, "sum_only_in_audit": 34, "phase_fields": 12, "witness_hash_in_log": 12}
    checked, unique, links = Counter(), set(), []
    for source, run, call, ref in checks:
        bodies = {k: replay["payload"](locs[-1]) for k, locs in ref["deposits"].items()}
        result = replay["verify"](source, labels[source], bodies, ref["roles"])
        checked[result["label"]] += 1
        unique.add(tuple(sorted(result["hashes"].items())))
        links.append(dict(run=run, call=call, **result))
    assert len(unique) == 220 and checked == {"SAT": 147, "UNSAT": 105}
    return dict(rows=counts, no_file=no_file, no_reference=missing, checked=checked,
                distinct_bundles=len(unique), all_inputs=tally(times, labels),
                phase_inputs=tally(phases, labels), witness_hash_inputs=tally(hashed, labels),
                both=tally(phases & hashed, labels), neither=tally(times - (phases | hashed), labels),
                phase_digests=sorted(phases), witness_hash_digests=sorted(hashed)), links


def sidecar_checks(indexed):
    # Keep the real paper's input files untouched. Change a digest and its
    # location together on a disposable copy so that the new file rehashes.
    from experiments import claude_n23_01_digest_validation as valid
    from experiments import claude_n23_05_k20_22_claims as claims

    def getref(sid):
        ref, = (r for s in indexed for r in s["refs"] if r["run"] == "K20-22" and r["call"] == sid)
        return deepcopy(ref)

    def verify(files):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder / "00675.cnf").write_bytes(files["cnf"])
            (folder / "00675.cert.json").write_bytes(files["cert.json"])
            assert json.loads(files["cert.json"])["proof"] == "00675.rup"
            (folder / "00675.rup").write_bytes(files["rup"])
            p = subprocess.run([sys.executable, "-I", str(Path("verifier/verify_certificate_v11.py").resolve()),
                                "00675.cert.json"], cwd=folder, text=True, capture_output=True, timeout=30)
        assert not p.stderr and p.returncode in (0, 1)
        return p.stdout.strip()

    target, other = getref("00675"), getref("01846")
    source = target["roles"]["cnf"]
    original = deepcopy(target)
    data = claims.load()
    entries = {e["id"]: e for e in data["idx"]}
    results = {}
    for case in ("original", "substituted"):
        if case == "substituted":
            for k in ("roles", "deposits"):
                target[k]["rup"] = other[k]["rup"]
            entries["00675"]["files"]["rup"] = entries["01846"]["files"]["rup"]
        assert target["roles"]["cert.json"] == original["roles"]["cert.json"]
        verdict, files = valid.validate_ref(target, source, valid.Store())
        row, = (x for x in claims.claims(data) if x["id"] == "00675")
        credit = valid.gated([dict(source=source, refs=[target])], [], valid.Store())[0][0]
        results[case] = dict(rup=target["roles"]["rup"], file_status=verdict,
                             credited=credit["in_completed"], fit=row["fit"], checked=verify(files))
    return results


if __name__ == "__main__":
    indexed = read("i22-05-aggregate-index/index.json")["rows"]
    control = sidecar_checks(indexed)
    assert all(r["credited"] and r["fit"] for r in control.values())
    assert control["original"]["checked"] == "ACCEPT"
    assert control["substituted"]["checked"].startswith("REJECT")
    summary, links = timing_rows(indexed)
    print(json.dumps(dict(summary=summary, control=control, verified=links), indent=2, sort_keys=True))
