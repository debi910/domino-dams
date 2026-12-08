import pandas as pd, numpy as np, re, shapely, difflib
from shapely import wkb, STRtree
nid = pd.read_csv('data/nid_2026-12-08.csv.gz', skiprows=1, low_memory=False,
    usecols=["NID ID","Dam Name","Latitude","Longitude","State","County","Hazard Potential Classification","River or Stream Name","Other Names","State or Federal Agency ID"])
nid.columns=['name','other','nid','sfid','lat','lon','state','county','river','hazard']
nid=nid.dropna(subset=['lat','lon'])
def norm(s):
    if not isinstance(s,str): return ''
    s=s.lower()
    if re.match(r'^\s*(tr|trib|tributary)\b',s) or 'trib' in s or s.startswith('tr-') or s.startswith('tr '): return 'TRIB'
    s=re.sub(r'[^a-z ]',' ',s)
    s=re.sub(r'\b(river|creek|cr|crk|r|br|branch|run|brook|stream|drain|ck|of|the|lake|swamp|fork|n|s|e|w|north|south|east|west|middle|little|big)\b',' ',s)
    return ' '.join(s.split())
out=[]
for v,lat0 in [('03N',34.),('04',44.)]:
    net=pd.read_parquet(f'data/{v}_network.parquet')
    fl=pd.read_parquet(f'data/{v}_flowlines.parquet')
    fl=fl.merge(net[['comid','gnis_name','length_km','pathlength_km','totda_sqkm']],on='comid')
    geoms=shapely.from_wkb(fl.geometry.values)
    kx=111.32*np.cos(np.radians(lat0)); ky=110.57
    geoms=shapely.transform(geoms, lambda c: c*np.array([kx,ky]))
    b=shapely.total_bounds(geoms)
    tree=STRtree(geoms)
    d=nid[(nid.lon*kx>=b[0]-1)&(nid.lon*kx<=b[2]+1)&(nid.lat*ky>=b[1]-1)&(nid.lat*ky<=b[3]+1)].copy()
    pts=shapely.points(np.c_[d.lon.values*kx,d.lat.values*ky])
    gn=fl.gnis_name.map(norm).values
    for i,(p,row) in enumerate(zip(pts,d.itertuples())):
        idx=tree.query(p,predicate='dwithin',distance=1.0)
        if len(idx)==0: continue
        dist=shapely.distance(geoms[idx],p)
        rn=norm(row.river)
        nm=np.array([rn not in ('','TRIB') and gn[j]!='' and (gn[j]==rn or rn in gn[j] or gn[j] in rn) for j in idx])
        o=np.argsort(dist)
        best=idx[o[0]]; bd=dist[o[0]]; how='near'
        if rn=='TRIB':
            par=norm(re.sub(r"(?i)^.*?(tributary|trib\.?|tr)\b[ -]*(to|of)?","",row.river))
            bad=np.array([par!="" and gn[j]!="" and (gn[j]==par or par in gn[j] or gn[j] in par or difflib.SequenceMatcher(None,par,gn[j]).ratio()>0.8) for j in idx])
            ok=[k for k in o if not bad[k] and dist[k]<=0.5]
            if not ok: continue
            best=idx[ok[0]]; bd=dist[ok[0]]; how='trib'
        if nm.any():
            k=np.argmin(np.where(nm,dist,9e9)); 
            if dist[k]<=1.0: best=idx[k]; bd=dist[k]; how='name'
        elif bd>0.5: continue
        g=geoms[best]; frac=shapely.line_locate_point(g,p,normalized=True)
        L=fl.length_km.values[best]
        meas=fl.pathlength_km.values[best]+(1-frac)*L
        out.append(dict(nid=row.nid,name=row.name,state=row.state,county=row.county,hazard=row.hazard,river=row.river,vpu=v,comid=int(fl.comid.values[best]),frac=frac,dist_km=bd,how=how,meas=meas,L=L,gnis=fl.gnis_name.values[best],da=fl.totda_sqkm.values[best]))
r=pd.DataFrame(out); r=r.sort_values(['da','dist_km'],ascending=[False,True]).drop_duplicates('nid'); r.to_parquet('work/snap.parquet'); print(len(r)); print(r.how.value_counts()); print(r.groupby('vpu').size())
