"""Independent U31-07 audit. Run python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.strict."""
import json
from collections import Counter
from importlib import import_module
from pathlib import Path

from experiments.claude_u31_07_width4 import T, complete, CONTEXTS

dawn = import_module("experiments.results.cnf-opus-dec31-dawn-review.columns")
BASE = Path(__file__).parent.parent


def check():
    data = json.loads((BASE/'u31-07-width4/width4.json').read_text())
    stats = Counter()
    seen = set()
    cuts = {"1":set(), "-1":set()}
    for line in data["rows"]:
        beta, g = line["beta"], list(map(tuple, line["context"]))
        key = (beta, CONTEXTS.index(g))
        assert key not in seen
        seen.add(key)
        vector = []
        cs = range(int(beta<0),4)
        for c in cs:
            rows = T(c,beta)+complete(g)
            def convert(t):
                if "leaf" in t:
                    assert sorted(map(abs,t["leaf"]))==t["mask"]
                    return 1+rows.index(tuple(t["leaf"]))
                return [convert(t["left"]),convert(t["right"]),"".join(map(str,t["mask"]))]
            w = line["witnesses"].get(str(c))
            tree = convert(w) if w else None
            if tree:
                assert dawn.strict_ok(rows,tree) is not None
                if tree[2]:
                    stats["root_mask_dropped"] += 1
                    tree[2] = ""  # The complete root can always hide every position.
            value = dawn.audit(rows,tree,True,stats)
            assert value==line["strict"][str(c)]
            vector.append(value)
        split = [j for i,j in enumerate(cs) if i and vector[i-1]!=vector[i]]
        assert split==line["cuts_before"]
        cuts[str(beta)].update(split)
    assert seen=={(s,i) for s in (-1,1) for i,g in enumerate(CONTEXTS)
                  if all(any(l==s or l>1 for l in row) for row in g)}
    assert data["cuts_found"]=={k:sorted(v) for k,v in cuts.items()}
    return dict(rows=len(seen),cuts=data["cuts_found"],checks=stats)


if __name__=="__main__":
    print(json.dumps(check(),sort_keys=True,indent=2))
