"""The domino screen: could a breach of the upstream dam overwhelm the dam below it?

Two physical checks, each from the dam inventory alone:
  1. Volume check: is the water an upstream breach can release larger than the flood (surcharge) storage
     left in the downstream reservoir?  surcharge = max storage - normal storage (NID).
  2. Peak check: does the upstream breach peak, attenuated over the river distance, exceed the downstream
     dam's spillway capacity (NID max discharge)?
Breach peak: Froehlich (1995), Qp = 0.607 * Vw**0.295 * Hw**1.24 (SI: m3/s, m3, m),
  J. Water Resour. Plann. Manage. 121(1):90-97, https://www.usgs.gov/publications/peak-outflow-breached-embankment-dam
Attenuation: Qx = Qp * exp(-k * x_km), k sampled from a range (see ATTEN_K); k is the one tuned parameter,
  set on the tuning events only and frozen before the held-out event is scored.
Uncertainty: Monte Carlo over storage (+/-), height and k. The output is the share of draws in which the
  downstream dam is overwhelmed (p_overwhelm), not a single yes/no.
Inputs that are missing stay missing: a check that needs a missing value is reported as 'unknown'.
"""
import numpy as np
import pandas as pd

AF_TO_M3 = 1233.48
FT_TO_M = 0.3048
CFS_TO_CMS = 0.0283168
ATTEN_K = (0.005, 0.05)   # per km; tuned range, see eval/
N_DRAWS = 400
STORAGE_REL_SD = 0.25
HEIGHT_REL_SD = 0.10


def froehlich_qp_cms(vw_m3, hw_m):
    return 0.607 * np.power(vw_m3, 0.295) * np.power(hw_m, 1.24)


def screen_link(up: dict, dn: dict, river_km: float, rng, k_range=ATTEN_K, n=N_DRAWS) -> dict:
    vol_af, h_ft = up.get("storage_af"), up.get("height_ft")
    out = {"vol_check": "unknown", "peak_check": "unknown", "p_overwhelm": np.nan,
           "qp_up_cms": np.nan, "q_arrive_cms": np.nan, "q_spill_dn_cms": np.nan,
           "release_m3": np.nan, "surcharge_dn_m3": np.nan, "p_volume_v2": np.nan}
    if not _ok(vol_af):
        return out
    v = vol_af * AF_TO_M3
    out["release_m3"] = v
    vs = v * np.clip(rng.normal(1, STORAGE_REL_SD, n), 0.2, None)
    qx = None
    if _ok(h_ft):  # the peak check needs the upstream dam's height; without it only the volume check runs
        out["qp_up_cms"] = float(froehlich_qp_cms(v, h_ft * FT_TO_M))
        hs = h_ft * FT_TO_M * np.clip(rng.normal(1, HEIGHT_REL_SD, n), 0.3, None)
        ks = rng.uniform(*k_range, n)
        qx = froehlich_qp_cms(vs, hs) * np.exp(-ks * river_km)
        out["q_arrive_cms"] = float(np.median(qx))
    peak_hit = None
    if qx is not None and _ok(dn.get("max_discharge_cfs")):
        qs = dn["max_discharge_cfs"] * CFS_TO_CMS
        out["q_spill_dn_cms"] = qs
        peak_hit = qx > qs
        out["peak_check"] = "exceeds" if np.median(qx) > qs else "within"
    vol_hit = None
    if _ok(dn.get("max_storage_af")) and _ok(dn.get("normal_storage_af")):
        sur = max(dn["max_storage_af"] - dn["normal_storage_af"], 0.0) * AF_TO_M3
        out["surcharge_dn_m3"] = sur
        vol_hit = vs > sur
        out["vol_check"] = "exceeds" if np.median(vs) > sur else "within"
        # v2 (set 2026-12-08 after the SC 2015 dev result, before scoring held-out events):
        # part of the released volume spreads into the valley before it reaches the next dam, so
        # the volume arriving is attenuated with river distance at the same uncertain rate k.
        kv = rng.uniform(*k_range, n)
        out["p_volume_v2"] = float(np.mean(vs * np.exp(-kv * river_km) > sur))
    if peak_hit is not None and vol_hit is not None:
        out["p_overwhelm"] = float(np.mean(peak_hit & vol_hit))
    elif peak_hit is not None:
        out["p_overwhelm"] = float(np.mean(peak_hit))
    elif vol_hit is not None:
        out["p_overwhelm"] = float(np.mean(vol_hit))
    return out


def _ok(x):
    return x is not None and pd.notna(x) and float(x) > 0
