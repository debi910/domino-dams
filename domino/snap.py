"""Snap dams onto the NHDPlus river network, checking drainage area.

Nearest-line snapping puts many dams on the wrong line (a tributary, or the reach just below a confluence),
which silently breaks dam-to-dam paths. We instead score every flowline within SEARCH_M of the dam by
  |log(network drainage / NID drainage)| + distance / DIST_SCALE_M
and keep the best. The result records how the snap was made, so weak snaps stay visible:
  da_match     NID drainage area given and network drainage within a factor of DA_TOL
  da_mismatch  NID drainage area given but no candidate within DA_TOL (nearest used, flagged)
  nearest_only NID has no drainage area; nearest flowline used
  none         no flowline within SEARCH_M
Tributary rule (added Dec 8 after the agent benchmark found Bush Gardens Dam, "Tr-Saluda River", on the
Saluda main stem): when the NID river field says the dam is on a tributary of X ("Tr-X", "Trib to X"),
flowlines named X (spelling-tolerant, generic words like "river" ignored) are not candidates. If nothing else is within SEARCH_M the dam is left unplaced (none),
and snap_note records it.
"""
import re
from difflib import SequenceMatcher
import numpy as np
import pandas as pd
import geopandas as gpd

SEARCH_M = 1500.0
DIST_SCALE_M = 1000.0
DA_TOL = 2.0
SQMI_TO_SQKM = 2.589988
_TRIB = re.compile(r"^\s*(tributary|trib|tr)\b[\s.\-]*((to|of)\b[\s.\-]*)?(?P<x>.+)$", re.I)
_ABBR = {"cr": "creek", "ck": "creek", "crk": "creek", "br": "branch", "r": "river", "riv": "river", "fk": "fork",
         "n": "north", "s": "south", "e": "east", "w": "west", "trib": "", "st": "saint", "mtn": "mountain", "lk": "lake"}


def norm_name(x) -> str:
    """Lower-case, drop punctuation, expand common NID abbreviations (Cr -> creek, Br -> branch)."""
    w = re.sub(r"[^a-z0-9 ]", " ", str(x).lower()).split()
    return " ".join(t for t in (_ABBR.get(t, t) for t in w) if t)


_GENERIC = {"river", "creek", "branch", "brook", "run", "stream", "fork", "the"}


def core(x: str) -> str:
    """Name without generic words, for spelling-tolerant matching (NID has 'Titabawasee' for Tittabawassee)."""
    return " ".join(t for t in x.split() if t not in _GENERIC)


def same_river(x: str, gnis_norm: str) -> bool:
    a, b = core(x), core(gnis_norm)
    ga, gb = set(x.split()) & _GENERIC, set(gnis_norm.split()) & _GENERIC
    if ga and gb and not ga & gb:  # "Bear Creek" is not "Bear Branch"
        return False
    return bool(a) and bool(b) and (a == b or SequenceMatcher(None, a, b).ratio() >= 0.85)


def tributary_of(river) -> str:
    """Normalised name X if the NID river field reads like 'Tr-X' / 'Trib to X', else ''."""
    if river is None or (isinstance(river, float) and np.isnan(river)):
        return ""
    m = _TRIB.match(str(river))
    if not m or len(m.group("x").strip()) < 3:
        return ""
    return norm_name(m.group("x"))


def snap(dams: pd.DataFrame, flowlines: gpd.GeoDataFrame, network: pd.DataFrame) -> pd.DataFrame:
    """dams: columns dam_id, lat, lon, da_sqmi (nullable), river (optional). Returns dam_id, comid, snap_m, snap_quality, net_da_sqkm, pos_frac, snap_note."""
    fl = flowlines.to_crs(5070).merge(network[["comid", "totda_sqkm", "gnis_name"]], on="comid", how="left")
    fl["gnis_norm"] = fl["gnis_name"].map(lambda g: norm_name(g) if isinstance(g, str) else "")
    rivers = dams["river"] if "river" in dams.columns else pd.Series([None] * len(dams), index=dams.index)
    pts = gpd.GeoSeries(gpd.points_from_xy(dams["lon"], dams["lat"]), crs=4326).to_crs(5070)
    tree = fl.sindex
    out = []
    for i, (dam_id, da, river) in enumerate(zip(dams["dam_id"], dams["da_sqmi"], rivers)):
        p = pts.iloc[i]
        if p is None or p.is_empty or not np.isfinite(p.x):
            out.append((dam_id, pd.NA, np.nan, "none", np.nan, np.nan, "")); continue
        idx = tree.query(p.buffer(SEARCH_M), predicate="intersects")
        if len(idx) == 0:
            out.append((dam_id, pd.NA, np.nan, "none", np.nan, np.nan, "")); continue
        c = fl.iloc[idx]
        note = ""
        x = tributary_of(river)
        if x:
            on_x = np.array([same_river(x, g) for g in c["gnis_norm"]])
            if on_x.any():
                note = "tributary: main stem excluded"
                c = c[~on_x]
                if len(c) == 0:
                    out.append((dam_id, pd.NA, np.nan, "none", np.nan, np.nan, "tributary: only main stem nearby")); continue
        d = c.distance(p).to_numpy()
        net_da = c["totda_sqkm"].to_numpy(dtype=float)
        if pd.notna(da) and da > 0:
            ratio = np.abs(np.log(np.clip(net_da, 1e-6, None) / (da * SQMI_TO_SQKM)))
            score = ratio + d / DIST_SCALE_M
            j = int(np.nanargmin(score))
            quality = "da_match" if ratio[j] <= np.log(DA_TOL) else None
            if quality is None:
                j = int(np.argmin(d)); quality = "da_mismatch"
        else:
            j = int(np.argmin(d)); quality = "nearest_only"
        line = c.geometry.iloc[j]
        frac = float(line.project(p, normalized=True)) if line.length > 0 else 0.0  # NHDPlus lines run downstream
        out.append((dam_id, int(c["comid"].iloc[j]), float(d[j]), quality, float(net_da[j]), frac, note))
    res = pd.DataFrame(out, columns=["dam_id", "comid", "snap_m", "snap_quality", "net_da_sqkm", "pos_frac", "snap_note"])
    res["comid"] = res["comid"].astype("Int64")
    return res
