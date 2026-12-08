import pandas as pd, numpy as np, sys
from collections import defaultdict
r = pd.read_parquet('work/snap.parquet')
NET = {}
for v in ['03N', '04']:
    n = pd.read_parquet(f'data/{v}_network.parquet')
    hs2c = dict(zip(n.hydroseq.astype('int64'), n.comid.astype('int64')))
    c2dn = {}
    up = defaultdict(list)
    for c, h, dh in zip(n.comid.astype('int64'), n.hydroseq.astype('int64'), n.dn_hydroseq.fillna(0).astype('int64')):
        dc = hs2c.get(dh)
        c2dn[c] = dc
        if dc is not None:
            up[dc].append(c)
    L = dict(zip(n.comid.astype('int64'), n.length_km))
    ft = dict(zip(n.comid.astype('int64'), n.ftype))
    NET[v] = (c2dn, up, L, ft)
bycomid = defaultdict(list)
for row in r.itertuples():
    bycomid[(row.vpu, int(row.comid))].append(row)
R = r.set_index('nid')
EPS = 1e-9

def downstream(nid, maxkm=None, n=None):
    d = R.loc[nid]; v = d.vpu; c2dn, up, L, ft = NET[v]
    c = int(d.comid); res = []; seen = set()
    off = -d.frac * L[c]   # distance from dam to top of comid c (negative for start)
    while c is not None and c not in seen:
        seen.add(c)
        if ft.get(c) == 'Coastline': break
        cands = []
        for x in bycomid[(v, c)]:
            dist = off + x.frac * L[c]
            if x.nid != nid and dist > EPS:
                cands.append((dist, x))
        for dist, x in sorted(cands, key=lambda t: t[0]):
            res.append((x.nid, round(dist, 3), x.name.strip(), x.hazard))
            if n and len(res) >= n: return res
        off += L[c]
        if maxkm is not None and off > maxkm: break
        c = c2dn.get(c)
    if maxkm is not None: res = [x for x in res if x[1] <= maxkm]
    return res

def upstream(nid, maxkm=None):
    d = R.loc[nid]; v = d.vpu; c2dn, up, L, ft = NET[v]
    c0 = int(d.comid); res = []
    # stack of (comid, distance from dam to bottom of comid)
    stack = [(c0, -(1 - d.frac) * L[c0])]; seen = set()
    while stack:
        c, off = stack.pop()
        if c in seen: continue
        seen.add(c)
        if maxkm is not None and off > maxkm: continue
        for x in bycomid[(v, c)]:
            dist = off + (1 - x.frac) * L[c]
            if x.nid != nid and dist > EPS and (maxkm is None or dist <= maxkm):
                res.append((x.nid, round(dist, 3), x.name.strip(), x.hazard))
        for u in up.get(c, []):
            stack.append((u, off + L[c]))
    return sorted(res, key=lambda t: t[1])
