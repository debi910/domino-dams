"""Check the frozen Domino lists against any later NID snapshot.
    python eval/frozen/check_against_nid.py <later_nid.csv[.gz]>
Verifies the frozen file's sha256 first, then reports, per list (red_list, blind_spot, cant_say), how many dams
now have an Emergency Action Plan on file, changed hazard class, changed condition rating, or left the inventory.
Download a later snapshot from https://nid.sec.usace.army.mil (National > CSV).
"""
import csv, hashlib, sys, pathlib
import pandas as pd

HERE = pathlib.Path(__file__).parent
FROZEN, SHA = HERE / "domino_lists_2026-12-11.csv", "278d4f5153cc2d8be44dda684cf736e417cd713161818ed3f69a1eadc6bef86a"
assert hashlib.sha256(FROZEN.read_bytes()).hexdigest() == SHA, "frozen file was changed"
rows = list(csv.DictReader(open(FROZEN)))
n = pd.read_csv(sys.argv[1], skiprows=1, low_memory=False,
                usecols=["NID ID", "Hazard Potential Classification", "EAP Prepared", "Condition Assessment"])
n = n.drop_duplicates("NID ID").set_index("NID ID")
for lst in ("red_list", "blind_spot", "cant_say"):
    rs = [r for r in rows if r["list"] == lst]
    gone = [r for r in rs if r["dam"] not in n.index]
    now = [(r, n.loc[r["dam"]]) for r in rs if r["dam"] in n.index]
    plan = sum(x["EAP Prepared"] == "Yes" for _, x in now)
    haz = sum(x["Hazard Potential Classification"] != r["hazard"] for r, x in now)
    norm = lambda v: "" if v is None or (isinstance(v, float) and v != v) or str(v) in ("None", "nan") else str(v)
    cond = sum(lst != "cant_say" and norm(x["Condition Assessment"]) != norm(r["condition"]) for r, x in now)
    print(f"{lst}: {len(rs)} dams · now have a plan on file {plan} · hazard class changed {haz} · "
          f"condition changed {cond if lst != 'cant_say' else 'n/a'} · no longer in NID {len(gone)}")
