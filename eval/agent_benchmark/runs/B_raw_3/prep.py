import pandas as pd, numpy as np, shapely, re, sys
from shapely import STRtree
nid=pd.read_csv('data/nid_2026-12-08.csv.gz',skiprows=1,low_memory=False)
nid=nid[['NID ID','Dam Name','Latitude','Longitude','State','County','Hazard Potential Classification','River or Stream Name','Drainage Area (Sq Miles)','Other Names','State or Federal Agency ID']].copy()
nid.columns=['nid','name','lat','lon','state','county','hazard','river','da_mi','other','sid']
out=[]
for v in ['03N','04']:
    net=pd.read_parquet(f'data/{v}_network.parquet')
    fl=pd.read_parquet(f'data/{v}_flowlines.parquet')
    fl=fl.merge(net[['comid']],on='comid')
    geoms=shapely.from_wkb(fl['geometry'].values)
    geoms=shapely.force_2d(geoms)
    lat0=np.radians(40 if v=='04' else 34)
    def proj(c): 
        c=c.copy(); c[:,0]*=111.32*np.cos(lat0); c[:,1]*=110.57; return c
    pg=shapely.transform(geoms,proj)
    b=shapely.total_bounds(geoms)
    d=nid[(nid.lon>=b[0])&(nid.lon<=b[2])&(nid.lat>=b[1])&(nid.lat<=b[3])].dropna(subset=['lat','lon']).copy()
    pts=shapely.points(np.c_[d.lon.values*111.32*np.cos(lat0),d.lat.values*110.57])
    tree=STRtree(pg)
    pi,gi=tree.query(pts,predicate='dwithin',distance=1.0)
    netd=net.set_index('comid')
    cand=pd.DataFrame({'pi':pi,'gi':gi})
    cand['comid']=fl['comid'].values[gi]
    cand['dist_km']=shapely.distance(pts[pi],pg[gi])
    cand['frac']=shapely.line_locate_point(pg[gi],pts[pi],normalized=True)
    cand['nid']=d['nid'].values[pi]
    cand=cand.merge(net[['comid','gnis_name','totda_sqkm','length_km','pathlength_km','hydroseq','dn_hydroseq','ftype','wb_comid','stream_order']],on='comid')
    cand=cand.merge(d[['nid','river','da_mi','name']],on='nid')
    out.append(cand.assign(vpu=v))
    d.assign(vpu=v).to_parquet(f'dams_{v}.parquet')
pd.concat(out).to_parquet('cands.parquet')
print(pd.concat(out).nid.nunique())
