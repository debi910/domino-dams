import pandas as pd, numpy as np
from collections import defaultdict
S = pd.read_csv('snapped.csv')
S = S.set_index('nid', drop=False)
NET = {}
for v in ['03N', '04']:
    n = pd.read_parquet(f'data/{v}_network.parquet')
    hs2c = dict(zip(n.hydroseq.astype('int64'), n.comid.astype('int64')))
    c2dn = {}
    stop = set(n.comid[(n.ftype == "Coastline") | (n.pathlength_km < 0)].astype("int64"))
    for c, d in zip(n.comid.astype('int64'), n.dn_hydroseq.fillna(0).astype('int64')):
        c2dn[c] = None if c in stop else hs2c.get(d)
        if c2dn[c] in stop: c2dn[c] = None
    NET[v] = c2dn
ON = defaultdict(list)
for r in S.itertuples():
    if r.side: continue
    ON[(r.vpu, r.comid)].append((r.meas, r.nid))


def down_path(nid, maxkm=1e9):
    """list of (nid, km) downstream in order"""
    r = S.loc[nid]
    v, c, m0 = r.vpu, int(r.comid), r.meas
    res = []
    seen = set()
    first = True
    while c is not None and c not in seen:
        seen.add(c)
        for m, d in sorted(ON.get((v, c), []), reverse=True):
            if d == nid:
                continue
            if first and m > m0:
                continue
            if first and m == m0:
                pass
            km = m0 - m
            if km > maxkm:
                return res
            res.append((d, round(km, 3)))
        first = False
        c = NET[v].get(c)
    return res


def next_down(nid):
    p = down_path(nid)
    return p[0] if p else None


UP = None


def upstream(nid, maxkm=1e9):
    global UP
    if UP is None:
        UP = defaultdict(list)
        for d in S.nid:
            for x, km in down_path(d):
                UP[x].append((d, km))
    return [(d, km) for d, km in UP[nid] if km <= maxkm]


def info(ids):
    return S.loc[[i for i in ids if i in S.index], ['nid', 'name', 'river', 'haz', 'County', 'comid', 'gnis', 'dist_m', 'match', 'side', 'ftype', 'meas']]
