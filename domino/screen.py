"""The domino screen (sunny-day case): could a breach of the upstream dam overwhelm the dam below it?

FEMA P-333 asks for incremental consequences under normal ("sunny-day") and flood conditions. This screen
covers the sunny-day case only: the upstream dam breaches at normal pool, the dam below starts at normal pool.
(In a flood, the dam below is usually already at max pool, so its own spillway and the storm decide.)

  1. Volume check: release (NID normal storage; natural lakes capped at surface area x dam height) vs the flood
     room left in the reservoir below (max - normal storage; a room under 0.5 ft of depth, incl. max == normal,
     is treated as missing, not zero).
  2. Spillway check (only for embankment dams upstream, where Froehlich applies, and only where the dam below
     has a spillway capacity on record): Froehlich (1995) breach peak, Qp = 0.607 * Vw**0.295 * Hw**1.24
     (SI: m3/s, m3, m), J. Water Resour. Plann. Manage. 121(1):90-97,
     https://www.usgs.gov/publications/peak-outflow-breached-embankment-dam , reduced with river distance as
     Qx = Qp * exp(-k * x_km). k is an ASSUMPTION (uniform 0.005-0.05 per km), not fitted to any event.
     Comparing an inflow peak with spillway capacity ignores routing through the reservoir below, so this check
     is conservative.
Uncertainty: Monte Carlo over storage (+/-25%), height (+/-10%) and k. These spreads are assumptions too, so
p_overwhelm is a screening score, not a calibrated probability. Each link draws from its own seed (hash of the
two dam ids), so results do not depend on link order.
Missing inputs stay missing: a check that needs a missing value is reported as 'unknown' or 'not_applicable'.
"""
import hashlib
import numpy as np
import pandas as pd

AF_TO_M3 = 1233.48
FT_TO_M = 0.3048
CFS_TO_CMS = 0.0283168
ATTEN_K = (0.005, 0.05)   # per km; assumption, see docstring
N_DRAWS = 400
STORAGE_REL_SD = 0.25
HEIGHT_REL_SD = 0.10


def link_rng(up_id, dn_id, seed=7):
    h = hashlib.sha256(f"{seed}:{up_id}->{dn_id}".encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def froehlich_qp_cms(vw_m3, hw_m):
    return 0.607 * np.power(vw_m3, 0.295) * np.power(hw_m, 1.24)


def screen_link(up: dict, dn: dict, river_km: float, rng=None, k_range=ATTEN_K, n=N_DRAWS) -> dict:
    rng = rng if rng is not None else link_rng(up.get("dam_id"), dn.get("dam_id"))
    vol_af, h_ft = up.get("release_af"), up.get("height_ft")
    out = {"vol_check": "unknown", "peak_check": "unknown", "p_overwhelm": np.nan, "p_volume_v2": np.nan,
           "qp_up_cms": np.nan, "q_arrive_cms": np.nan, "q_spill_dn_cms": np.nan,
           "release_m3": np.nan, "surcharge_dn_m3": np.nan}
    if not _ok(vol_af):
        return out
    v = vol_af * AF_TO_M3
    out["release_m3"] = v
    vs = v * np.clip(rng.normal(1, STORAGE_REL_SD, n), 0.2, None)
    ks = rng.uniform(*k_range, n)
    qx = None
    if up.get("embankment") == "no":
        out["peak_check"] = "not_applicable"
    elif _ok(h_ft) and _ok(dn.get("max_discharge_cfs")):
        out["qp_up_cms"] = float(froehlich_qp_cms(v, h_ft * FT_TO_M))
        hs = h_ft * FT_TO_M * np.clip(rng.normal(1, HEIGHT_REL_SD, n), 0.3, None)
        qx = froehlich_qp_cms(vs, hs) * np.exp(-ks * river_km)
        out["q_arrive_cms"] = float(np.median(qx))
        qs = dn["max_discharge_cfs"] * CFS_TO_CMS
        out["q_spill_dn_cms"] = qs
        out["peak_check"] = "exceeds" if np.median(qx) > qs else "within"
    peak_hit = (qx > out["q_spill_dn_cms"]) if qx is not None else None
    vol_hit = None
    if _ok(dn.get("flood_room_af")):
        sur = dn["flood_room_af"] * AF_TO_M3
        out["surcharge_dn_m3"] = sur
        vol_hit = vs > sur
        out["vol_check"] = "exceeds" if np.median(vs) > sur else "within"
        out["p_volume_v2"] = float(np.mean(vs * np.exp(-ks * river_km) > sur))
    if peak_hit is not None and vol_hit is not None:
        out["p_overwhelm"] = float(np.mean(peak_hit & vol_hit))
    elif vol_hit is not None:
        out["p_overwhelm"] = float(np.mean(vol_hit))
    elif peak_hit is not None:
        out["p_overwhelm"] = float(np.mean(peak_hit))
    return out


def _ok(x):
    return x is not None and pd.notna(x) and float(x) > 0
