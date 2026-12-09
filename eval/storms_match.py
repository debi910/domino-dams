"""Match storm failure lists (data/truth/storms) to the NID snapshot, by the rule in eval/PREREG_storms.md.

    /tmp/venv/bin/python eval/storms_match.py
Writes data/truth/storms/matched.csv and prints match counts per event.
"""
import sys, pathlib, re
from difflib import SequenceMatcher
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
from domino import nid as nid_mod

ST = {"NC": "North Carolina", "NJ": "New Jersey", "PA": "Pennsylvania", "MD": "Maryland", "WI": "Wisconsin"}
DROP = {"dam", "lake", "pond", "reservoir", "no", "the", "lk", "res"}
# NID ids read from the ASDSO incident record where the list gives one (expanded row in damsafety.org/incidents)
GIVEN = {("matthew2016_nc", "SMITH LAKE DAM"): "NC01142"}
EVENTS = [  # event id, file, state column mapping
    ("matthew2016_nc", "asdso_matthew2016_nc.csv"),
    ("nj2004_burlington", "usgs_nj2004_burlington.csv"),
    ("pa_md2006", "asdso_pa_md2006.csv"),
    ("nj2011_irene", "asdso_nj2011_irene.csv"),
    ("wi2018_june", "asdso_wi2018.csv"),
    ("wi2018_august", "asdso_wi2018.csv"),
]


def norm(s):
    s = re.sub(r"[^a-z0-9 ]", " ", str(s).lower())
    return " ".join(w for w in s.split() if w not in DROP)


def main():
    nid = nid_mod.load(ROOT / "data/nid/nid_2026-12-08.csv.gz")
    nid["n"] = nid.name.map(norm)
    rows = []; used = set()
    for ev, f in EVENTS:
        t = pd.read_csv(ROOT / "data/truth/storms" / f)
        if "storm" in t:
            t = t[t.storm == ev.split("_")[1]]
        t = t.drop_duplicates(subset=[c for c in ["name", "state", "asdso_node"] if c in t])
        for _, r in t.iterrows():
            cand = nid[nid.state == ST[r.state]]
            if "county" in t and pd.notna(r.get("county")):
                cand = cand[cand.county.fillna("").str.upper().str.contains(str(r.county).upper())]
            n = norm(r["name"])
            if (ev, r["name"]) in GIVEN and GIVEN[(ev, r["name"])] not in used:
                gid = GIVEN[(ev, r["name"])]; used.add(gid)
                rows.append({"event": ev, "list_name": r["name"], "state": r.state, "status": "matched", "dam_id": gid,
                             "nid_name": nid.loc[nid.dam_id == gid, "name"].iloc[0], "candidates": 1, "how": "id given (ASDSO incident NC01142-2967)"})
                continue
            exact = cand[cand.n == n]
            if len(exact) == 0 and n:
                sc = cand.n.map(lambda x: SequenceMatcher(None, n, x).ratio())
                exact = cand[sc >= 0.85]
            how = "name"
            if len(exact) > 1 and "hazard" in t and pd.notna(r.get("hazard")):
                # deviation from the pre-registration (reported): the ASDSO table gives no county, so an
                # ambiguous name is broken by the hazard class the list gives; still ambiguous = excluded
                hz = exact[exact.hazard.fillna("").str[0].str.upper() == str(r.hazard)[0]]
                if len(hz) == 1:
                    exact, how = hz, "name+hazard"
            status = "matched" if len(exact) == 1 else ("ambiguous" if len(exact) > 1 else "not_in_nid")
            rows.append({"event": ev, "list_name": r["name"], "state": r.state, "status": status,
                         "dam_id": exact.dam_id.iloc[0] if len(exact) == 1 else None,
                         "nid_name": exact.name.iloc[0] if len(exact) == 1 else "; ".join(exact.name.head(3)),
                         "candidates": len(exact), "how": how if len(exact) == 1 else ""})
    m = pd.DataFrame(rows)
    m.to_csv(ROOT / "data/truth/storms/matched.csv", index=False)
    print(m.groupby(["event", "status"]).size().unstack(fill_value=0))
    print(m[m.status != "matched"][["event", "list_name", "status", "nid_name"]].to_string())


if __name__ == "__main__":
    main()
