#!/bin/sh
# Run from repository root. Write only to a new temporary directory.
set -eu
root=experiments/results
here=$root/cnf-opus-dec24-noon-review
out=$(mktemp -d)
echo "Review files in $out"
python3 -B - "$out" <<'PY'
import contextlib
import importlib
import json
from pathlib import Path
import runpy
import sys

assert __debug__
w = Path(sys.argv[1])
empty = w / "empty"
empty.mkdir()
scripts = sorted(Path("experiments").glob("claude_r24_0*.py"))
assert len(scripts) == 8
for p in scripts:
    m = importlib.import_module("experiments." + p.stem)
    m.OUT = w / "runs" / m.OUT.name
    with (w / (p.stem + ".log")).open("w") as log, contextlib.redirect_stdout(log):
        if p.stem.startswith(("claude_r24_01_", "claude_r24_08_")):
            m.main(str(empty))
        else:
            m.main()
    assert not list(empty.iterdir())
    print(p.stem, flush=True)

d = Path("experiments/results/cnf-opus-dec16-noon")
check = runpy.run_path(str(d / "check_saved.py"))["check"]
checks = [check(json.loads(line)) for line in (d / "proof-audit.jsonl").read_text().splitlines()]
checks.sort(key=lambda r: r["id"])
assert len(checks) == 12
(w / "proofs.json").write_text(json.dumps(checks, indent=2) + "\n")
PY
python3 -B "$root/cnf-opus-dec23-noon-review/replay.py" > "$out/replay258.json"
for d in dec24-early dec24-morning; do
    python3 -B "$root/cnf-opus-$d-review/audit.py" > "$out/$d.json"
done
python3 -B "$here/check_reviews.py" > "$out/extra.json"
python3 -B "$here/audit.py" "$out" > "$out/audit.json"
cmp "$out/extra.json" "$here/extra.json"
cmp "$out/audit.json" "$here/audit.json"
echo "Archived checks and per-call matches reproduced"
