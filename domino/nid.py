"""Load a National Inventory of Dams snapshot (USACE, CC0) into the columns Domino uses.

Column names are matched by their NID header text; any column that is not found is reported and left null
(never guessed). Values of 0 for storage, height or discharge are treated as missing, and storages
below PLACEHOLDER_AF are flagged as placeholders (the NID carries some 1-acre-foot fillers).
"""
import gzip, io, re
import pandas as pd

WANT = {
    "dam_id": ["NID ID"],
    "name": ["Dam Name"],
    "state_fed_id": ["State or Federal Agency ID", "Other Structure ID"],
    "state": ["State"],
    "county": ["County"],
    "river": ["River or Stream Name", "River"],
    "lat": ["Latitude"],
    "lon": ["Longitude"],
    "hazard": ["Hazard Potential Classification"],
    "condition": ["Condition Assessment"],
    "storage_af": ["NID Storage (Acre-Ft)"],
    "max_storage_af": ["Max Storage (Acre-Ft)"],
    "normal_storage_af": ["Normal Storage (Acre-Ft)"],
    "surface_acres": ["Surface Area (Acres)"],
    "da_sqmi": ["Drainage Area (Sq Miles)"],
    "max_discharge_cfs": ["Max Discharge (Cubic Ft/Second)"],
    "hydraulic_height_ft": ["Hydraulic Height (Ft)"],
    "nid_height_ft": ["NID Height (Ft)"],
    "dam_height_ft": ["Dam Height (Ft)"],
    "primary_type": ["Primary Dam Type"],
    "dam_types": ["Dam Types"],
    "primary_purpose": ["Primary Purpose"],
    "regulated_state": ["State Regulated Dam"],
    "federal_agency": ["Federal Agency Involvement Regulatory"],
    "eap": ["EAP Prepared"],
    "year_completed": ["Year Completed"],
    "associated": ["Is Associated Structure?"],
}
NUMERIC = ["lat", "lon", "storage_af", "max_storage_af", "normal_storage_af", "surface_acres", "da_sqmi",
           "max_discharge_cfs", "hydraulic_height_ft", "nid_height_ft", "dam_height_ft", "year_completed"]
EMBANKMENT = ("Earth", "Rockfill")
PLACEHOLDER_AF = 10.0
ROOM_MIN_FT = 0.5


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def load(path, states=None):
    raw = gzip.open(path, "rb").read() if str(path).endswith(".gz") else open(path, "rb").read()
    text = raw.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    hdr = next(i for i, l in enumerate(lines[:5]) if "NID ID" in l)
    df = pd.read_csv(io.StringIO("\n".join(lines[hdr:])), dtype=str, low_memory=False)
    cols = {_norm(c): c for c in df.columns}
    out, missing = pd.DataFrame(index=df.index), []
    for key, names in WANT.items():
        src = next((cols[_norm(n)] for n in names if _norm(n) in cols), None)
        if src is None:
            missing.append(key); out[key] = None
        else:
            out[key] = df[src]
    for c in NUMERIC:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    for c in ["storage_af", "max_storage_af", "normal_storage_af", "hydraulic_height_ft", "nid_height_ft",
              "dam_height_ft", "max_discharge_cfs", "da_sqmi", "surface_acres"]:
        out.loc[out[c] <= 0, c] = pd.NA
    # head on the breach: hydraulic height when given, else NID height, else dam height (row by row)
    out["height_ft"] = out["hydraulic_height_ft"].fillna(out["nid_height_ft"]).fillna(out["dam_height_ft"])
    out["height_source"] = pd.Series(pd.NA, index=out.index, dtype=object)
    for c in ["dam_height_ft", "nid_height_ft", "hydraulic_height_ft"]:
        out.loc[out[c].notna(), "height_source"] = c.replace("_ft", "")
    # Froehlich (1995) is a regression on embankment breaches; record whether it applies
    types = out["primary_type"].fillna("") + ";" + out["dam_types"].fillna("")
    out["embankment"] = pd.Series(pd.NA, index=out.index, dtype=object)
    out.loc[types.str.strip(";") != "", "embankment"] = "no"
    out.loc[types.str.contains("|".join(EMBANKMENT)), "embankment"] = "yes"
    out.loc[types.str.strip(";") == "", "embankment"] = "unknown"
    # flood room below normal pool: max - normal storage; a room under ROOM_MIN_FT of depth over the
    # reservoir surface (incl. max == normal) is treated as a data artefact -> unknown, not zero
    room = out["max_storage_af"] - out["normal_storage_af"]
    depth = room / out["surface_acres"]
    out["flood_room_af"] = room.where((room > 0) & ~(depth < ROOM_MIN_FT))
    out["flood_room_note"] = pd.Series("ok", index=out.index, dtype=object)
    out.loc[room.isna(), "flood_room_note"] = "missing"
    out.loc[room.notna() & (room <= 0), "flood_room_note"] = "max equals normal"
    out.loc[(room > 0) & (depth < ROOM_MIN_FT), "flood_room_note"] = f"under {ROOM_MIN_FT} ft of depth"
    # releasable volume, sunny-day case: normal pool. A natural lake raised by a low dam cannot drain below
    # its natural outlet: cap the release at surface area x dam height when storage implies a mean depth
    # greater than the dam height.
    base = out["normal_storage_af"].fillna(out["storage_af"])
    cap = out["surface_acres"] * out["height_ft"]
    out["natural_lake_cap"] = (base > cap) & cap.notna()
    out["release_af"] = base.where(~out["natural_lake_cap"], cap)
    out["storage_placeholder"] = out["storage_af"] < PLACEHOLDER_AF
    out["hazard"] = out["hazard"].str.strip().str.title()
    out["name"] = out["name"].str.strip()
    # one node per NID ID: associated structures (dikes, spillways, powerhouses) share the main dam's
    # reservoir and NID ID; keep the main structure so storage is not counted twice
    out["_assoc"] = out["associated"].fillna("No").str.strip().eq("Yes")
    out = out.sort_values(["dam_id", "_assoc"]).drop_duplicates("dam_id", keep="first").drop(columns="_assoc")
    if states:
        out = out[out["state"].str.strip().str.title().isin([s.title() for s in states])]
    if missing:
        print("NID columns not found (left null):", missing)
    return out.reset_index(drop=True)
