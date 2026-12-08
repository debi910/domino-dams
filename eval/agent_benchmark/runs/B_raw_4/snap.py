import pandas as pd, numpy as np, shapely, re, pickle
from shapely import STRtree
nid=pd.read_csv('data/nid_2026-12-08.csv.gz',skiprows=1,low_memory=False)
nid['Latitude']=pd.to_numeric(nid.Latitude,errors='coerce'); nid['Longitude']=pd.to_numeric(nid.Longitude,errors='coerce')
print(nid.State.value_counts())
def norm(s):
    if not isinstance(s,str): return ''
    s=s.lower(); s=re.sub(r'[^a-z ]',' ',s)
    for a,b in [(' r ',' river '),(' cr ',' creek '),(' ck ',' creek ')]: s=(' '+s+' ').replace(a,b).strip()
    return ' '.join(s.split())
out=[]
for v,st in [('03N','South Carolina'),('04','Michigan')]:
    net=pd.read_parquet(f'data/{v}_network.parquet')
    fl=pd.read_parquet(f'data/{v}_flowlines.parquet')
    fl=fl.merge(net[['comid','length_km','totda_sqkm','gnis_name','ftype']],on='comid')
    geoms=shapely.from_wkb(fl.geometry.values)
    geoms=np.array([shapely.line_merge(g) if g.geom_type=='MultiLineString' else g for g in geoms])
    geoms=shapely.force_2d(geoms)
    tree=STRtree(geoms)
    b=shapely.total_bounds(geoms)
    d=nid[(nid.Longitude>=b[0])&(nid.Longitude<=b[2])&(nid.Latitude>=b[1])&(nid.Latitude<=b[3])]
    d=d[(d.State==st)|(d['Dam Name'].notna())]
    # if MI, only include dams in bbox of 04 flowlines handled by distance threshold
    for _,r in d.iterrows():
        lat,lon=r.Latitude,r.Longitude
        if pd.isna(lat): continue
        p=shapely.Point(lon,lat)
        idx=tree.query(p.buffer(0.02))
        if len(idx)==0: continue
        cl=np.cos(np.radians(lat))
        best=None
        rn=norm(r['River or Stream Name']); da=r['Drainage Area (Sq Miles)']
        cands=[]
        for i in idx:
            g=geoms[i]
            pr=g.project(p); q=g.interpolate(pr)
            dk=np.hypot((q.x-lon)*cl*111.32,(q.y-lat)*110.57)
            if dk>1.5: continue
            gn=norm(fl.gnis_name.iat[i])
            pen=0
            if rn and gn:
                if rn==gn or (gn in rn and not rn.startswith('tr')): pen-=0.25
                else: pen+=0.15
            elif rn and not gn: pen+=0.05
            if pd.notna(da) and da>0 and fl.totda_sqkm.iat[i]>0:
                pen+=1.0*min(abs(np.log(da*2.59/fl.totda_sqkm.iat[i])),3)
            frac=pr/g.length if g.length>0 else 0.5
            cands.append((dk+pen,dk,int(fl.comid.iat[i]),frac,gn))
        if not cands: continue
        cands.sort()
        s,dk,c,f,gn=cands[0]
        out.append(dict(nid=r['NID ID'],assoc=r['Is Associated Structure?'],rstate=r.State,name=r['Dam Name'],state=st,county=r.County,haz=r['Hazard Potential Classification'],river=r['River or Stream Name'],da=da,vpu=v,comid=c,frac=f,snapkm=dk,gnis=gn,score=s,lat=lat,lon=lon,cands=';'.join(f'{c2}:{s2:.2f}:{d2:.2f}:{f2:.2f}:{g2}' for s2,d2,c2,f2,g2 in cands[:5])))
    # direction check
    nn=net.set_index('comid')
    cid=dict(zip(fl.comid,range(len(fl))))
    bad=0;tot=0
    for c,dn in zip(net.comid[:3000],net.dn_comid[:3000]):
        if pd.isna(dn) or dn==0 or dn not in cid or c not in cid: continue
        a=geoms[cid[c]]; b=geoms[cid[dn]]
        e=shapely.get_point(a,-1); s0=shapely.get_point(b,0)
        tot+=1; bad+= e.distance(s0)>1e-4
    print(v,'direction mismatches',bad,tot)
df=pd.DataFrame(out); df=df.sort_values('score').drop_duplicates(['nid','name']); df.to_csv('snapped.csv',index=False); print(len(df))
