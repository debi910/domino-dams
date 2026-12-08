import sys, pandas as pd, numpy as np, shapely
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20); pd.set_option('display.max_colwidth', 40)
from net import *
ids = sys.argv[1].split(',')
print(info(ids).drop(columns='nid'))
nid = pd.read_csv("data/nid_2026-12-08.csv.gz", skiprows=1, low_memory=False); nid = nid[nid["Is Associated Structure?"].ne("Yes")].drop_duplicates("NID ID").set_index("NID ID")
for v, lat0 in [('03N', 34.0), ('04', 44.0)]:
    sel = [i for i in ids if i in S.index and S.loc[i, 'vpu'] == v]
    if not sel or len(sys.argv) < 3: continue
    net = pd.read_parquet(f'data/{v}_network.parquet').set_index('comid')
    fl = pd.read_parquet(f'data/{v}_flowlines.parquet')
    kx = 111.32*np.cos(np.radians(lat0)); ky = 110.57
    g2 = shapely.transform(shapely.from_wkb(fl.geometry.values), lambda c: np.c_[c[:, 0]*kx, c[:, 1]*ky])
    tree = shapely.STRtree(g2)
    for i in sel:
        r = nid.loc[i]
        p = shapely.Point(r.Longitude*kx, r.Latitude*ky)
        gi = tree.query(p, predicate='dwithin', distance=float(sys.argv[2]))
        print('==', i, r['Dam Name'], r['River or Stream Name'], r.Latitude, r.Longitude)
        rows = []
        for g in gi:
            c = fl.comid.values[g]; n = net.loc[c]
            rows.append((c, round(shapely.distance(p, g2[g])*1000), n.gnis_name, n.ftype, n.totda_sqkm, n.wb_comid, n.hydroseq, n.dn_comid))
        print(pd.DataFrame(rows, columns=['comid', 'm', 'gnis', 'ftype', 'da', 'wb', 'hs', 'dn']).sort_values('m').to_string())
