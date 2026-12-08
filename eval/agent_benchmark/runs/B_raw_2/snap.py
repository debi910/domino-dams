import pandas as pd, numpy as np, shapely, re, difflib
nid = pd.read_csv('data/nid_2026-12-08.csv.gz', skiprows=1, low_memory=False)
nid['assoc'] = nid['Is Associated Structure?'].eq('Yes')
nid = nid.rename(columns={'NID ID': 'nid', 'Dam Name': 'name', 'Latitude': 'lat', 'Longitude': 'lon', 'Hazard Potential Classification': 'haz', 'River or Stream Name': 'river'})
nid = nid[['assoc', 'nid', 'name', 'lat', 'lon', 'State', 'County', 'haz', 'river']].dropna(subset=['lat', 'lon']).reset_index(drop=True)
nid['name'] = nid['name'].str.strip()
STOP = r'\b(river|creek|cr|r|crk|brook|br|stream|drain|lake|branch|run|the|of|to|south|north|east|west|s|n|e|w|middle|little|big|fork|trib|tributary|tr|unnamed)\b'


def parse(s):
    """returns (is_trib, core_name)"""
    if not isinstance(s, str): return False, ''
    s0 = s.lower().strip()
    trib = bool(re.match(r'^(tr|trib|tributary|t)\b', s0)) or 'trib' in s0 or s0.startswith('tr-') or s0.startswith('tr.')
    s1 = re.sub(r'[^a-z ]', ' ', s0)
    s1 = re.sub(STOP, ' ', s1)
    return trib, ' '.join(s1.split())


def sim(a, b):
    if not a or not b: return False
    if a == b or a in b or b in a: return True
    return difflib.SequenceMatcher(None, a, b).ratio() > 0.8


out = []
for v, lat0 in [('03N', 34.0), ('04', 44.0)]:
    net = pd.read_parquet(f'data/{v}_network.parquet')
    fl = pd.read_parquet(f'data/{v}_flowlines.parquet')
    geoms = shapely.from_wkb(fl.geometry.values)
    kx = 111.32*np.cos(np.radians(lat0)); ky = 110.57
    g2 = shapely.transform(geoms, lambda c: np.c_[c[:, 0]*kx, c[:, 1]*ky])
    b = shapely.bounds(geoms); minx, miny, maxx, maxy = np.nanmin(b[:, 0]), np.nanmin(b[:, 1]), np.nanmax(b[:, 2]), np.nanmax(b[:, 3])
    d = nid[(nid.lon.between(minx, maxx)) & (nid.lat.between(miny, maxy))].copy()
    pts = shapely.points(d.lon.values*kx, d.lat.values*ky)
    tree = shapely.STRtree(g2)
    pi, gi = tree.query(pts, predicate='dwithin', distance=1.5)
    dist = shapely.distance(pts[pi], g2[gi])*1000
    comids = fl.comid.values[gi]
    netx = net.set_index('comid')
    gn = netx.reindex(comids)['gnis_name'].values
    rows = []
    for k in range(len(pi)):
        r = d.iloc[pi[k]]
        trib, rn = parse(r.river)
        g = parse(gn[k])[1] if isinstance(gn[k], str) else ''
        match = sim(rn, g)
        if trib:
            # dam is on a tributary of rn: must not sit on the named parent river
            side = match
            score = dist[k] + (400 if match else (0 if not g else 150))
            ok = dist[k] <= 1000
        else:
            side = False
            score = dist[k] - (600 if match else 0)
            ok = dist[k] <= (1500 if match else 1000)
        if ok:
            rows.append((pi[k], gi[k], comids[k], dist[k], match, score, side))
    c = pd.DataFrame(rows, columns=['pi', 'gi', 'comid', 'dist', 'match', 'score', 'side'])
    best = c.sort_values('score').groupby('pi').head(1)
    for _, bb in best.iterrows():
        r = d.iloc[int(bb.pi)]; geom = g2[int(bb.gi)]
        frac = shapely.line_locate_point(geom, pts[int(bb.pi)], normalized=True)
        nr = netx.loc[bb.comid]
        meas = nr.pathlength_km + (1-frac)*nr.length_km
        out.append(dict(nid=r.nid, name=r['name'], assoc=r.assoc, State=r.State, County=r.County, haz=r.haz, river=r.river, vpu=v, comid=int(bb.comid), dist_m=bb.dist, match=bb.match, side=bb.side, frac=frac, meas=meas, gnis=nr.gnis_name, hydroseq=int(nr.hydroseq), ftype=nr.ftype, wb=nr.wb_comid))
o = pd.DataFrame(out)
o = o.sort_values(['assoc', 'dist_m']).drop_duplicates('nid')
o.to_csv('snapped.csv', index=False)
print(len(o)); print(o.groupby('vpu').size()); print(o.dist_m.describe()); print(o.match.mean())
